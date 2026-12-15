package oo

import (
	"context"
	"io"
	"mime/multipart"
	"strings"
	"testing"
	"time"

	"github.com/hehe/mindhub/internal/types"
	"github.com/stretchr/testify/require"
)

type stubFileService struct {
	payload string
}

func (s *stubFileService) CheckConnectivity(context.Context) error { return nil }
func (s *stubFileService) SaveFile(context.Context, *multipart.FileHeader, uint64, string) (string, error) {
	return "", nil
}
func (s *stubFileService) SaveBytes(context.Context, []byte, uint64, string, bool) (string, error) {
	return "", nil
}
func (s *stubFileService) GetFileURL(context.Context, string) (string, error) { return "", nil }
func (s *stubFileService) DeleteFile(context.Context, string) error           { return nil }
func (s *stubFileService) CopyFile(context.Context, string, uint64, string) (string, error) {
	return "", nil
}
func (s *stubFileService) GetFile(_ context.Context, _ string) (io.ReadCloser, error) {
	return io.NopCloser(strings.NewReader(s.payload)), nil
}

func TestBuildDocumentKeyStableForSameBytes(t *testing.T) {
	svc := &ConfigService{FileService: &stubFileService{payload: "hello-docx"}}
	res := &types.StoredResource{
		Handle:       "handleABC",
		PhysicalPath: "local://1/a.docx",
		UpdatedAt:    time.Unix(1_700_000_000, 0),
	}
	k1 := svc.buildDocumentKey(context.Background(), res)
	k2 := svc.buildDocumentKey(context.Background(), res)
	require.Equal(t, k1, k2)
	require.Regexp(t, `^[0-9a-zA-Z._=-]+$`, k1)
	require.LessOrEqual(t, len(k1), 128)
}

func TestBuildDocumentKeyChangesWhenContentChanges(t *testing.T) {
	files := &stubFileService{payload: "v1"}
	svc := &ConfigService{FileService: files}
	res := &types.StoredResource{Handle: "h", PhysicalPath: "local://1/a.docx"}
	k1 := svc.buildDocumentKey(context.Background(), res)
	files.payload = "v2"
	k2 := svc.buildDocumentKey(context.Background(), res)
	require.NotEqual(t, k1, k2)
}
