package oo

import (
	"net/http"

	"github.com/gin-gonic/gin"

	"github.com/hehe/mindhub/internal/logger"
)

// ---- authenticated handler ---------------------------------------------------

// IssueOOConfig handles POST /api/v1/sessions/:session_id/oo/config.
// Wildcard must be :session_id (POST tree); :id conflicts with existing routes.
func IssueOOConfig(service *ConfigService) gin.HandlerFunc {
	return func(c *gin.Context) {
		ctx := c.Request.Context()
		sessionID := c.Param("session_id")
		if sessionID == "" {
			sessionID = c.Param("id")
		}
		if sessionID == "" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "missing session id"})
			return
		}

		var req ConfigRequest
		if err := c.ShouldBindJSON(&req); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "invalid request body: " + err.Error()})
			return
		}

		config, err := service.IssueConfig(ctx, sessionID, &req, c.Request.Host)
		if err != nil {
			logger.Errorf(ctx, "[OO] failed to issue config for session %s: %v", sessionID, err)
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}

		c.JSON(http.StatusOK, config)
	}
}

// ---- public handler ----------------------------------------------------------

// HandleOOCallback handles POST /api/v1/oo/callback?token=xxx.
// This is a public endpoint: OnlyOffice calls it without WeKnora auth.
// The grant token in the query string provides access to the original file.
func HandleOOCallback(service *ConfigService) gin.HandlerFunc {
	return func(c *gin.Context) {
		ctx := c.Request.Context()
		token := c.Query("token")
		if token == "" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "missing token"})
			return
		}

		var body callbackBody
		if err := c.ShouldBindJSON(&body); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "invalid callback body"})
			return
		}

		logger.Infof(ctx, "[OO] callback received: status=%d key=%s", body.Status, body.Key)

		// OnlyOffice expects a specific JSON response on success.
		// Status codes other than 2/6 are informational and we just ack them.
		if body.Status != CallbackStatusMustSave &&
			body.Status != CallbackStatusForceSave {
			c.JSON(http.StatusOK, gin.H{"error": 0})
			return
		}

		if body.URL == "" {
			logger.Errorf(ctx, "[OO] callback missing url: status=%d key=%s", body.Status, body.Key)
			c.JSON(http.StatusOK, gin.H{"error": 1})
			return
		}

		if err := service.HandleSave(ctx, token, &body); err != nil {
			logger.Errorf(ctx, "[OO] callback save failed: %v", err)
			// Return error=1 to tell OnlyOffice to retry later.
			c.JSON(http.StatusOK, gin.H{"error": 1})
			return
		}

		logger.Infof(ctx, "[OO] callback save succeeded: key=%s", body.Key)
		c.JSON(http.StatusOK, gin.H{"error": 0})
	}
}