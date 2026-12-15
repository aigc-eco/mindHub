package oo

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"strings"
	"time"

	"github.com/hehe/mindhub/internal/logger"
	"github.com/hehe/mindhub/internal/storageurl"
	"github.com/hehe/mindhub/internal/types"
	"github.com/hehe/mindhub/internal/types/interfaces"
)

// ConfigService builds OnlyOffice editor configuration.
type ConfigService struct {
	FileService            interfaces.FileService
	ResourceCatalog        interfaces.ResourceCatalog
	SessionService         interfaces.SessionService
	TenantService          interfaces.TenantService
	StorageBackendResolver interfaces.StorageBackendResolver
	TemporaryDocuments     interfaces.TemporaryDocumentService
	OnlyOfficeInternalURL  string
	WeKnoraInternalURL     string
	CallbackSecret         string
	GrantTTL               time.Duration
}

// NewConfigService creates a ConfigService with defaults applied.
func NewConfigService(deps Dependencies) *ConfigService {
	deps.Defaults()
	return &ConfigService{
		FileService:            deps.FileService,
		ResourceCatalog:        deps.ResourceCatalog,
		SessionService:         deps.SessionService,
		TenantService:          deps.TenantService,
		StorageBackendResolver: deps.StorageBackendResolver,
		TemporaryDocuments:     deps.TemporaryDocuments,
		OnlyOfficeInternalURL:  strings.TrimRight(deps.OnlyOfficeInternalURL, "/"),
		WeKnoraInternalURL:     strings.TrimRight(deps.WeKnoraInternalURL, "/"),
		CallbackSecret:         deps.CallbackSecret,
		GrantTTL:               deps.GrantTTL,
	}
}

// IssueConfig validates the session, creates an access grant for the file, and
// returns the OnlyOffice JavaScript API config object.
func (s *ConfigService) IssueConfig(
	ctx context.Context,
	sessionID string,
	req *ConfigRequest,
	host string,
) (*ConfigResponse, error) {
	// Defaults
	if req.Mode == "" {
		req.Mode = "edit"
	}
	if req.Lang == "" {
		req.Lang = "zh-CN"
	}

	// Validate session exists and is accessible to the caller.
	session, err := s.SessionService.GetSession(ctx, sessionID)
	if err != nil || session == nil {
		return nil, fmt.Errorf("oo: session %s not found: %w", sessionID, err)
	}

	// Create a short-lived access grant for the file.
	// Prefer resource://handle; register physical paths on the fly.
	fileRef := strings.TrimSpace(req.FilePath)
	if attachmentID := strings.TrimSpace(req.AttachmentID); attachmentID != "" {
		if s.TemporaryDocuments == nil {
			return nil, fmt.Errorf("oo: temporary document service unavailable")
		}
		doc, docErr := s.TemporaryDocuments.Get(ctx, session.TenantID, sessionID, attachmentID)
		if docErr != nil || doc == nil {
			return nil, fmt.Errorf("oo: attachment %s not found: %w", attachmentID, docErr)
		}
		if strings.TrimSpace(doc.ResourceRef) == "" {
			return nil, fmt.Errorf("oo: attachment %s has no storage path", attachmentID)
		}
		fileRef = doc.ResourceRef
		if req.FileName == "" {
			req.FileName = doc.FileName
		}
		if req.FileExt == "" {
			if ext := strings.TrimPrefix(strings.ToLower(doc.FileType), "."); ext != "" {
				req.FileExt = ext
			} else if parts := strings.Split(doc.FileName, "."); len(parts) > 1 {
				req.FileExt = strings.ToLower(parts[len(parts)-1])
			}
		}
	}
	if fileRef == "" {
		return nil, fmt.Errorf("oo: file_path or attachment_id is required")
	}
	if req.FileExt == "" {
		req.FileExt = "docx"
	}
	token, err := s.ResourceCatalog.CreateAccessGrant(ctx, fileRef, s.GrantTTL)
	if err != nil {
		// Physical path that hasn't been registered yet — register it first.
		if strings.Contains(err.Error(), "invalid resource reference") {
			tenantID := session.TenantID
			handle, regErr := s.ResourceCatalog.Register(ctx, tenantID, fileRef, interfaces.ResourceRegistration{
				Kind:         "file",
				MimeType:     mimeTypeForExt(req.FileExt),
				OriginalName: req.FileName,
				Temporary:    false,
			})
			if regErr != nil {
				return nil, fmt.Errorf("oo: failed to register resource at %q: %w", fileRef, regErr)
			}
			token, err = s.ResourceCatalog.CreateAccessGrant(ctx, handle, s.GrantTTL)
			if err != nil {
				return nil, fmt.Errorf("oo: failed to create access grant after registration: %w", err)
			}
		} else {
			return nil, fmt.Errorf("oo: failed to create access grant: %w", err)
		}
	}

	// Document key must stay stable for the same bytes so Document Server can
	// reuse its conversion cache. A per-open timestamp forced a full re-convert
	// on every preview (often multi-second). Key changes only when content changes.
	resource, err := s.ResourceCatalog.ResolveAccessGrant(ctx, token)
	if err != nil || resource == nil {
		return nil, fmt.Errorf("oo: resolve grant after create: %w", err)
	}
	docKey := s.buildDocumentKey(ctx, resource)

	config := &ConfigResponse{
		Document: DocConfig{
			Title:    req.FileName,
			URL:      absDocumentURL(s.WeKnoraInternalURL, token),
			FileType: req.FileExt,
			Key:      docKey,
			Permissions: Permissions{
				Edit:                 req.Mode != "view",
				Comment:              true,
				Review:               true,
				Print:                true,
				Download:             true,
				Copy:                 true,
				FillForms:            true,
				ModifyFilter:         true,
				ModifyContentControl: true,
				Chat:                 true,
			},
		},
		DocumentType: fileTypeToDocumentType(req.FileExt),
		EditorConfig: EditorConfig{
			Mode: req.Mode,
			Lang: req.Lang,
			User: UserInfo{
				ID:   req.UserID,
				Name: req.UserName,
			},
			CallbackURL: absCallbackURL(s.WeKnoraInternalURL, token),
			Customization: Customization{
				CompactHeader:  false,
				CompactToolbar: false, // false = full ribbon with Styles gallery
				ToolbarNoTabs:  false,
				Toolbar:        true,
				Autosave:       true,
				Forcesave:      true,
				Spellcheck:     false, // no CJK dictionary in typical DS image
			},
		},
		Width:  "100%",
		Height: "100%",
		// desktop is the full editor (ribbon + status bar). embedded is a
		// compact viewer: presentations render as a letterboxed slide with no toolbar.
		Type: "desktop",
	}

	return config, nil
}

// HandleSave processes an OnlyOffice save callback: validates the grant token,
// downloads the edited file from OnlyOffice, and writes it back to storage.
func (s *ConfigService) HandleSave(ctx context.Context, token string, body *callbackBody) error {
	// 1. Resolve the access grant to find the original file.
	resource, err := s.ResourceCatalog.ResolveAccessGrant(ctx, token)
	if err != nil || resource == nil {
		return fmt.Errorf("oo: invalid grant token: %w", err)
	}

	// Only process save-required status codes.
	if body.Status != CallbackStatusMustSave &&
		body.Status != CallbackStatusForceSave {
		return nil // no save needed
	}

	if body.URL == "" {
		return fmt.Errorf("oo: callback body missing url")
	}

	// 2. Rewrite the OnlyOffice callback URL to the Docker-internal address.
	internalURL, err := rewriteOnlyOfficeURL(body.URL, s.OnlyOfficeInternalURL)
	if err != nil {
		return fmt.Errorf("oo: failed to rewrite OnlyOffice URL %q: %w", body.URL, err)
	}

	// 3. Download the edited file from OnlyOffice.
	editedBytes, err := downloadFile(ctx, internalURL)
	if err != nil {
		return fmt.Errorf("oo: failed to download edited file from %s: %w", internalURL, err)
	}

	// 4. Resolve the tenant-specific file service.
	fileSvc := s.fileServiceFor(ctx, resource)

	// 5. Overwrite the same physical path in place. SaveBytes always mints a
	// NEW path; deleting the old one then writing a new object left the
	// catalog grant pointing at a missing file (OO "下载失败" / HTTP 404).
	putter, ok := fileSvc.(interfaces.BytePutter)
	if !ok {
		return fmt.Errorf("oo: storage backend does not support in-place overwrite")
	}
	if err := putter.PutBytes(ctx, resource.PhysicalPath, editedBytes); err != nil {
		return fmt.Errorf("oo: failed to save edited file: %w", err)
	}

	return nil
}

// ---- helpers -----------------------------------------------------------------

// buildDocumentKey returns a cache key OnlyOffice accepts ([0-9a-zA-Z._=-], ≤128).
// Same file bytes → same key → conversion cache hit on reopen.
func (s *ConfigService) buildDocumentKey(ctx context.Context, resource *types.StoredResource) string {
	// Prefer hashing the current bytes: PutBytes overwrites storage without
	// refreshing ContentHash, so a catalog hash can lag behind a forcesave.
	version := fileContentFingerprint(ctx, s.fileServiceFor(ctx, resource), resource.PhysicalPath)
	if version == "" {
		version = strings.TrimSpace(resource.ContentHash)
	}
	if version == "" {
		// Last resort: size + updated_at still beats a wall-clock open stamp.
		version = fmt.Sprintf("%d_%d", resource.Size, resource.UpdatedAt.UnixNano())
	}
	sum := sha256.Sum256([]byte(resource.Handle + "|" + resource.PhysicalPath + "|" + version))
	return hex.EncodeToString(sum[:16])
}

// fileContentFingerprint hashes file bytes so a forcesave changes the document key.
func fileContentFingerprint(ctx context.Context, fileSvc interfaces.FileService, path string) string {
	if fileSvc == nil || path == "" {
		return ""
	}
	reader, err := fileSvc.GetFile(ctx, path)
	if err != nil || reader == nil {
		logger.Warnf(ctx, "oo: fingerprint read %q failed: %v", path, err)
		return ""
	}
	defer reader.Close()
	h := sha256.New()
	n, err := io.Copy(h, reader)
	if err != nil {
		logger.Warnf(ctx, "oo: fingerprint hash %q failed: %v", path, err)
		return ""
	}
	return fmt.Sprintf("%x_%d", h.Sum(nil)[:10], n)
}

func (s *ConfigService) fileServiceFor(ctx context.Context, resource *types.StoredResource) interfaces.FileService {
	fileSvc := s.FileService
	if resource == nil || s.StorageBackendResolver == nil || s.TenantService == nil {
		return fileSvc
	}
	tenant, err := s.TenantService.GetTenantByID(ctx, resource.TenantID)
	if err != nil || tenant == nil {
		return fileSvc
	}
	_, provider := parseStorageTarget(resource.PhysicalPath)
	resolved, _, err := s.StorageBackendResolver.ResolveFileService(
		ctx, tenant, resource.StorageBackendID, provider, localStorageBaseDir(),
	)
	if err == nil && resolved != nil {
		return resolved
	}
	return fileSvc
}

// mimeTypeForExt maps a file extension to a MIME type.
func mimeTypeForExt(ext string) string {
	switch strings.TrimPrefix(strings.ToLower(ext), ".") {
	case "docx":
		return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
	case "xlsx":
		return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
	case "pptx":
		return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
	case "pdf":
		return "application/pdf"
	case "txt":
		return "text/plain"
	case "csv":
		return "text/csv"
	default:
		return "application/octet-stream"
	}
}

// rewriteOnlyOfficeURL replaces the public doc server host with the internal
// Docker-network host so WeKnora can reach OnlyOffice's cache.
//
// Examples:
//   http://localhost:8088/cache/.../output.docx  → http://onlyoffice/cache/.../output.docx
//   http://example.com/onlyoffice/cache/...      → http://onlyoffice/cache/...
func rewriteOnlyOfficeURL(originalURL, internalBase string) (string, error) {
	if internalBase == "" {
		return originalURL, nil
	}
	idx := strings.Index(originalURL, "://")
	if idx < 0 {
		return "", fmt.Errorf("unexpected url format: %s", originalURL)
	}
	pathStart := strings.Index(originalURL[idx+3:], "/")
	if pathStart < 0 {
		return internalBase + "/", nil
	}
	path := originalURL[idx+3+pathStart:]
	// Same-origin nginx proxy mounts DS under /onlyoffice/; strip that prefix
	// before talking to the container root.
	if strings.HasPrefix(path, "/onlyoffice/") {
		path = strings.TrimPrefix(path, "/onlyoffice")
	} else if path == "/onlyoffice" {
		path = "/"
	}
	return internalBase + path, nil
}

// downloadFile fetches bytes from a URL.
func downloadFile(ctx context.Context, url string) ([]byte, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return nil, err
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("download returned %d", resp.StatusCode)
	}
	return io.ReadAll(resp.Body)
}

// parseStorageTarget splits a path like "local://10000/kb/doc.docx" into
// (provider, path).
func parseStorageTarget(physicalPath string) (provider, path string) {
	idx := strings.Index(physicalPath, "://")
	if idx < 0 {
		return "", physicalPath
	}
	return physicalPath[:idx], physicalPath[idx+3:]
}

// localStorageBaseDir returns the same base directory the router package uses.
func localStorageBaseDir() string {
	return storageurl.LocalStorageBaseDir()
}