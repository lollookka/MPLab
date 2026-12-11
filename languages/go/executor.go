// Go execution module for MPLab (Group 6).
//
// Contract (controller/README.md, DESIGN.md §5.4): one JSON request arrives on
// stdin, one API_SPEC §2 JSON response goes to stdout, then exit code 0.
// Our own debug messages go to stderr (the controller logs them).
//
// NOTE: this version compiles and runs directly on the host. Before merging,
// both steps must move into the Docker sandbox (256 MB, no network,
// container names starting with "mplab-"), like Group 7's Ruby module.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"time"
)

// API_SPEC §1 and §2.
type Request struct {
	Language   string `json:"language"`
	SourceCode string `json:"source_code"`
	Stdin      string `json:"stdin"`
}

type Response struct {
	Status          string `json:"status"`
	Stdout          string `json:"stdout"`
	Stderr          string `json:"stderr"`
	ExitCode        *int   `json:"exit_code"`         // null when the program never ran or timed out
	ExecutionTimeMs *int64 `json:"execution_time_ms"` // null when the program never ran
}

// API_SPEC §4 limits.
const (
	compileTimeout = 10 * time.Second
	runTimeout     = 5 * time.Second
	maxOutputBytes = 64 * 1024
)

func main() {
	var req Request
	resp := Response{}
	if err := json.NewDecoder(os.Stdin).Decode(&req); err != nil {
		resp = internalError("could not read request: " + err.Error())
	} else {
		resp = Execute(req)
	}
	out, _ := json.Marshal(resp)
	os.Stdout.Write(append(out, '\n'))
	// Always exit 0: the status field carries the result.
}

func Execute(req Request) Response {
	if req.Language != "go" {
		return Response{Status: "unsupported_language", Stderr: "this module only runs Go"}
	}

	// 1. Unique temp folder, so many copies can run at once. Removed afterwards.
	dir, err := os.MkdirTemp("", "mplab-go-*")
	if err != nil {
		return internalError(err.Error())
	}
	defer os.RemoveAll(dir)
	src, bin := filepath.Join(dir, "main.go"), filepath.Join(dir, "prog")
	if err := os.WriteFile(src, []byte(req.SourceCode), 0o600); err != nil {
		return internalError(err.Error())
	}

	// 2. Compile (limit 10 s). Over the limit counts as compile_error (API_SPEC §4).
	cctx, cancel := context.WithTimeout(context.Background(), compileTimeout)
	defer cancel()
	build := exec.CommandContext(cctx, "go", "build", "-o", bin, src)
	build.Dir = dir
	var buildOut bytes.Buffer
	build.Stdout, build.Stderr = &buildOut, &buildOut
	if err := build.Run(); err != nil {
		msg := buildOut.String()
		if cctx.Err() == context.DeadlineExceeded {
			msg = "compilation took longer than 10 seconds"
		}
		var ee *exec.ExitError
		if !errors.As(err, &ee) && cctx.Err() == nil {
			return internalError("could not start the Go compiler: " + err.Error())
		}
		return Response{Status: "compile_error", Stderr: msg}
	}

	// 3. Run (limit 5 s) with the given stdin; cut output at 64 KB.
	rctx, cancel2 := context.WithTimeout(context.Background(), runTimeout)
	defer cancel2()
	run := exec.CommandContext(rctx, bin)
	run.Dir = dir
	run.Stdin = bytes.NewBufferString(req.Stdin)
	stdout, stderr := &limitedBuffer{max: maxOutputBytes}, &limitedBuffer{max: maxOutputBytes}
	run.Stdout, run.Stderr = stdout, stderr
	start := time.Now()
	err = run.Run()
	elapsed := time.Since(start).Milliseconds()

	// 4. Map the result to API_SPEC §3.
	resp := Response{Stdout: stdout.String(), Stderr: stderr.String()}
	switch {
	case rctx.Err() == context.DeadlineExceeded:
		limit := runTimeout.Milliseconds()
		resp.Status, resp.ExecutionTimeMs = "timeout", &limit // exit_code stays null
	case err != nil:
		code := exitCode(err)
		resp.Status, resp.ExitCode, resp.ExecutionTimeMs = "runtime_error", &code, &elapsed
	default:
		zero := 0
		resp.Status, resp.ExitCode, resp.ExecutionTimeMs = "success", &zero, &elapsed
	}
	return resp
}

// exitCode returns the program's exit code, or 128 + signal number if it was
// killed by a signal (the convention proposed in DESIGN.md §9).
func exitCode(err error) int {
	var ee *exec.ExitError
	if errors.As(err, &ee) {
		if ws, ok := ee.Sys().(syscall.WaitStatus); ok && ws.Signaled() {
			return 128 + int(ws.Signal())
		}
		return ee.ExitCode()
	}
	return 1
}

func internalError(msg string) Response {
	fmt.Fprintln(os.Stderr, "go module:", msg) // logged by the controller
	return Response{Status: "internal_error", Stderr: msg}
}

// limitedBuffer keeps at most max bytes and silently drops the rest.
type limitedBuffer struct {
	buf bytes.Buffer
	max int
}

func (b *limitedBuffer) Write(p []byte) (int, error) {
	if room := b.max - b.buf.Len(); room > 0 {
		if len(p) > room {
			p = p[:room]
		}
		b.buf.Write(p)
	}
	return len(p), nil
}

func (b *limitedBuffer) String() string { return b.buf.String() }
