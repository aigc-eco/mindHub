package oo

import (
	"context"

	"github.com/gin-gonic/gin"

	"github.com/hehe/mindhub/internal/logger"
)

// service is a package-level singleton so both the public (before-auth) and
// authenticated (inside v1) registration functions share the same instance.
var service *ConfigService

// RegisterPublicRoutes registers endpoints that must run BEFORE the global
// auth middleware. Call this BEFORE router.go line ~212 (r.Use(Auth(...))).
func RegisterPublicRoutes(r *gin.Engine, deps Dependencies) {
	if r == nil {
		return
	}
	deps.Defaults()
	service = NewConfigService(deps)

	r.POST("/api/v1/oo/callback", HandleOOCallback(service))
	logger.Infof(context.Background(), "[OO] registered public callback: POST /api/v1/oo/callback")
}

// RegisterRoutes registers endpoints that require authentication.
// Call this inside the v1 group (after router.go line ~235).
func RegisterRoutes(v1 *gin.RouterGroup) {
	if v1 == nil || service == nil {
		return
	}
	v1.POST("/sessions/:session_id/oo/config", IssueOOConfig(service))
	logger.Infof(context.Background(), "[OO] registered authenticated endpoint: POST /api/v1/sessions/:session_id/oo/config")
}