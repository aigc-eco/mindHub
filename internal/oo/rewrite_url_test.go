package oo

import "testing"

func TestRewriteOnlyOfficeURL(t *testing.T) {
	const internal = "http://onlyoffice"
	cases := []struct {
		in   string
		want string
	}{
		{"http://localhost:8088/cache/files/out.docx", "http://onlyoffice/cache/files/out.docx"},
		{"http://example.com/onlyoffice/cache/files/out.docx", "http://onlyoffice/cache/files/out.docx"},
		{"https://docs.example.com/cache/files/out.docx?a=1", "http://onlyoffice/cache/files/out.docx?a=1"},
		{"http://onlyoffice/cache/x", "http://onlyoffice/cache/x"},
	}
	for _, tc := range cases {
		got, err := rewriteOnlyOfficeURL(tc.in, internal)
		if err != nil {
			t.Fatalf("rewrite(%q): %v", tc.in, err)
		}
		if got != tc.want {
			t.Fatalf("rewrite(%q) = %q, want %q", tc.in, got, tc.want)
		}
	}
}
