//go:build windows

package localsandbox

import (
	"github.com/hehe/mindhub/internal/localsandbox/core"
	"github.com/hehe/mindhub/internal/localsandbox/winhost"
)

func NewBackend() (core.Backend, error) { return winhost.New() }
