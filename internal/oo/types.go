// Package oo handles OnlyOffice integration — editor config generation, file
// download grants, and save callbacks. It depends only on WeKnora interfaces,
// not on concrete implementations, so module and host evolve independently.
package oo

import (
	"time"

	"github.com/hehe/mindhub/internal/types/interfaces"
)

// Dependencies is the contract between the oo module and the rest of WeKnora.
// Every field is an existing interface — no new code needed in the host.
type Dependencies struct {
	FileService            interfaces.FileService
	ResourceCatalog        interfaces.ResourceCatalog
	SessionService         interfaces.SessionService
	TenantService          interfaces.TenantService
	StorageBackendResolver interfaces.StorageBackendResolver
	TemporaryDocuments     interfaces.TemporaryDocumentService // optional; needed for attachment_id
	OnlyOfficeInternalURL  string                              // e.g. "http://onlyoffice" (Docker network, for callback download)
	WeKnoraInternalURL     string                              // e.g. "http://app:8080" (Docker network, OO server reaches WeKnora)
	CallbackSecret         string                              // HMAC key for callback auth
	GrantTTL               time.Duration
}

// Defaults fills zero-valued fields with safe defaults.
func (d *Dependencies) Defaults() {
	if d.OnlyOfficeInternalURL == "" {
		d.OnlyOfficeInternalURL = "http://onlyoffice"
	}
	if d.WeKnoraInternalURL == "" {
		d.WeKnoraInternalURL = "http://app:8080"
	}
	if d.CallbackSecret == "" {
		d.CallbackSecret = "onlyoffice-callback-change-me"
	}
	if d.GrantTTL <= 0 {
		d.GrantTTL = 30 * time.Minute
	}
}

// absDocumentURL builds the absolute URL OnlyOffice docserver uses to download
// the document. Must be reachable from within the OnlyOffice container.
func absDocumentURL(base, token string) string {
	return base + "/r/" + token
}

// absCallbackURL builds the absolute callback URL for a grant token.
func absCallbackURL(base, token string) string {
	return base + "/api/v1/oo/callback?token=" + token
}

// ConfigRequest is the POST body for /api/v1/sessions/:id/oo/config.
type ConfigRequest struct {
	FilePath string `json:"file_path"` // e.g. "local://10000/knowledge/xxx.docx" or resource://...
	// AttachmentID opens a session-scoped temporary upload. When set, the
	// server resolves ResourceRef; the client never receives the storage path.
	AttachmentID string `json:"attachment_id,omitempty"`
	FileName     string `json:"file_name"`
	FileExt      string `json:"file_ext"` // "docx", "xlsx", "pptx"
	Mode         string `json:"mode"`     // "edit" or "view"
	UserID       string `json:"user_id"`
	UserName     string `json:"user_name"`
	Lang         string `json:"lang"` // e.g. "zh-CN"
}

// ConfigResponse wraps the OnlyOffice JavaScript API config object.
type ConfigResponse struct {
	Document     DocConfig     `json:"document"`
	DocumentType string        `json:"documentType"`
	EditorConfig EditorConfig  `json:"editorConfig"`
	Width        string        `json:"width"`
	Height       string        `json:"height"`
	Type         string        `json:"type"`
}

// DocConfig is the document section of the OnlyOffice config.
type DocConfig struct {
	Title       string      `json:"title"`
	URL         string      `json:"url"`
	FileType    string      `json:"fileType"`
	Key         string      `json:"key"`
	Permissions Permissions `json:"permissions"`
}

// EditorConfig is the editor section of the OnlyOffice config.
type EditorConfig struct {
	Mode          string        `json:"mode"`
	Lang          string        `json:"lang"`
	User          UserInfo      `json:"user"`
	CallbackURL   string        `json:"callbackUrl,omitempty"`
	Customization Customization `json:"customization"`
}

// UserInfo identifies the editor.
type UserInfo struct {
	ID   string `json:"id"`
	Name string `json:"name"`
}

// Permissions controls what the user can do.
type Permissions struct {
	Edit                 bool `json:"edit"`
	Comment              bool `json:"comment"`
	Review               bool `json:"review"`
	Print                bool `json:"print"`
	Download             bool `json:"download"`
	Copy                 bool `json:"copy"`
	FillForms            bool `json:"fillForms"`
	ModifyFilter         bool `json:"modifyFilter"`
	ModifyContentControl bool `json:"modifyContentControl"`
	Chat                 bool `json:"chat"`
}

// Customization controls editor appearance and save behavior.
type Customization struct {
	// CompactHeader hides the document title bar. Keep false so the ribbon has room.
	CompactHeader bool `json:"compactHeader"`
	// CompactToolbar collapses the ribbon to a single icon row (hides Styles).
	// Must be false for the Home-tab style gallery to be visible.
	CompactToolbar bool `json:"compactToolbar"`
	ToolbarNoTabs  bool `json:"toolbarNoTabs"`
	Toolbar        bool `json:"toolbar"`
	// Autosave keeps changes in the Document Server cache while editing.
	Autosave bool `json:"autosave"`
	// Forcesave enables the Save button / force-save callbacks (status=6)
	// so edits can be persisted without closing the document.
	Forcesave bool `json:"forcesave"`
	// Spellcheck turns the wavy red underlines on/off at load. Community
	// Document Server usually ships without a Chinese dictionary, so every
	// CJK run would otherwise look "wrong". Keep false for zh-first UX.
	Spellcheck bool    `json:"spellcheck"`
	Goback     *GoBack `json:"goback,omitempty"`
}

// GoBack configures the return button.
type GoBack struct {
	URL string `json:"url"`
}

// callbackBody is what OnlyOffice POSTs on save.
type callbackBody struct {
	Key      string `json:"key"`
	Status   int    `json:"status"`
	URL      string `json:"url"`
	FileType string `json:"filetype"`
	History  any    `json:"history"`
	Users    any    `json:"users"`
}

// fileTypeToDocumentType maps file extensions to OnlyOffice documentType.
func fileTypeToDocumentType(ext string) string {
	switch ext {
	case "xlsx", "xls", "csv":
		return "cell"
	case "pptx", "ppt":
		return "slide"
	case "pdf":
		return "pdf"
	default:
		return "word"
	}
}

// DocumentURL builds the public download URL for a grant token.
func DocumentURL(token string) string {
	return "/r/" + token
}

// CallbackPath builds the callback path for a grant token.
func CallbackPath(token string) string {
	return "/api/v1/oo/callback?token=" + token
}

// CallbackStatus codes from OnlyOffice.
const (
	CallbackStatusEditing  = 1 // document is being edited
	CallbackStatusMustSave = 2 // document must be saved
	CallbackStatusCorrupted = 3 // document saving error
	CallbackStatusClosed   = 4 // document closed without changes
	CallbackStatusForceSave = 6 // force save
	CallbackStatusForceSaveCorrupted = 7 // force save error
)

// contextKey is used to stash typed data in the Gin context.
type contextKey string

const (
	ctxKeyDeps  contextKey = "oo:deps"
	ctxKeyGrant contextKey = "oo:grant"
)