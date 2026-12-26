// Contract-test script for MPLab's Go execution module (Group 6).
//
// Validates API_SPEC.md §2, §3, §4, and §7 against languages/go/execute
// (falling back to `go run languages/go/executor.go` when the compiled binary
// or Docker sandbox is not present yet).
//
// Usage (from repo root):
//   go run languages/go/tests/contract_check.go
//   go run languages/go/tests/contract_check.go --skip-slow
//   go run languages/go/tests/contract_check.go --cmd "languages/go/execute"
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

const (
	outputLimitBytes = 64 * 1024        // API_SPEC §4
	contractTimeout  = 30 * time.Second // API_SPEC §7.5
)

var requiredFields = []string{
	"status",
	"stdout",
	"stderr",
	"exit_code",
	"execution_time_ms",
}

type request struct {
	Language   string `json:"language"`
	SourceCode string `json:"source_code"`
	Stdin      string `json:"stdin"`
}

type parsedResponse struct {
	Status          string
	Stdout          string
	Stderr          string
	ExitCode        *int64
	ExecutionTimeMs *float64
}

type testCase struct {
	name string
	slow bool
	fn   func(cmdArgs []string, root string) (string, error)
}

func main() {
	customCmd := flag.String("cmd", "", "Override command to invoke the executor")
	skipSlow := flag.Bool("skip-slow", false, "Skip the 5-second timeout check")
	flag.Parse()

	root, err := findRepoRoot()
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}

	cmdArgs := resolveCommand(root, *customCmd)
	fmt.Printf("Running Go contract checks using: %s\n\n", strings.Join(cmdArgs, " "))

	checks := []testCase{
		{name: "1. success", fn: checkSuccess},
		{name: "2. stdin", fn: checkStdin},
		{name: "3. compile_error", fn: checkCompileError},
		{name: "4. runtime_error", fn: checkRuntimeError},
		{name: "5. timeout", slow: true, fn: checkTimeout},
		{name: "6. unsupported_language", fn: checkUnsupportedLanguage},
		{name: "7. 64 KB output cap", fn: checkOutputCap},
		{name: "8. malformed JSON (bonus)", fn: checkMalformedJSON},
	}

	passed, skipped, failed := 0, 0, 0
	for _, tc := range checks {
		if *skipSlow && tc.slow {
			fmt.Printf("[SKIP] %s\n", tc.name)
			skipped++
			continue
		}
		detail, err := tc.fn(cmdArgs, root)
		if err != nil {
			fmt.Printf("[FAIL] %s - %v\n", tc.name, err)
			failed++
			continue
		}
		fmt.Printf("[PASS] %s - %s\n", tc.name, detail)
		passed++
	}

	fmt.Printf("\nSummary: %d passed, %d skipped, %d failed\n", passed, skipped, failed)
	if failed > 0 {
		os.Exit(1)
	}
}

func findRepoRoot() (string, error) {
	// Prefer the directory 3 levels above languages/go/tests/contract_check.go.
	if _, file, _, ok := runtime.Caller(0); ok {
		candidate, err := filepath.Abs(filepath.Join(filepath.Dir(file), "..", "..", ".."))
		if err == nil {
			if _, statErr := os.Stat(filepath.Join(candidate, "API_SPEC.md")); statErr == nil {
				return candidate, nil
			}
		}
	}
	dir, err := os.Getwd()
	if err != nil {
		return "", err
	}
	for {
		if _, statErr := os.Stat(filepath.Join(dir, "API_SPEC.md")); statErr == nil {
			return dir, nil
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			return "", errors.New("could not locate repository root (API_SPEC.md)")
		}
		dir = parent
	}
}

func resolveCommand(root, customCmd string) []string {
	if strings.TrimSpace(customCmd) != "" {
		return strings.Fields(customCmd)
	}

	goDir := filepath.Join(root, "languages", "go")
	executePath := filepath.Join(goDir, "execute")
	binaryPath := filepath.Join(goDir, "executor")

	// Use languages/go/execute on POSIX when executable and its target is available.
	if runtime.GOOS != "windows" {
		if info, err := os.Stat(executePath); err == nil && !info.IsDir() && info.Mode()&0o111 != 0 {
			data, readErr := os.ReadFile(executePath)
			script := string(data)
			needsLocalBin := readErr == nil && strings.Contains(script, `dirname "$0")/executor`) && !strings.Contains(script, "docker")
			if !needsLocalBin {
				return []string{executePath}
			}
			if _, binErr := os.Stat(binaryPath); binErr == nil {
				return []string{executePath}
			}
		}
	}

	return []string{"go", "run", filepath.Join(goDir, "executor.go")}
}

func invokeModule(cmdArgs []string, root string, rawStdin string) (parsedResponse, error) {
	ctx, cancel := context.WithTimeout(context.Background(), contractTimeout)
	defer cancel()

	cmd := exec.CommandContext(ctx, cmdArgs[0], cmdArgs[1:]...)
	cmd.Dir = root // API_SPEC §7.2: working directory is the repository root
	cmd.Stdin = strings.NewReader(rawStdin)

	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr

	err := cmd.Run()
	if errors.Is(ctx.Err(), context.DeadlineExceeded) {
		return parsedResponse{}, fmt.Errorf("module exceeded %s contract limit", contractTimeout)
	}
	if err != nil {
		var ee *exec.ExitError
		if errors.As(err, &ee) {
			return parsedResponse{}, fmt.Errorf("module exited with %d (expected 0); stderr=%q", ee.ExitCode(), strings.TrimSpace(stderr.String()))
		}
		return parsedResponse{}, fmt.Errorf("could not start %v: %w", cmdArgs, err)
	}

	out := strings.TrimSpace(stdout.String())
	if out == "" {
		return parsedResponse{}, fmt.Errorf("empty stdout; stderr=%q", strings.TrimSpace(stderr.String()))
	}

	return validateSpecResponse(out)
}

func invokeJSON(cmdArgs []string, root string, req request) (parsedResponse, error) {
	payload, err := json.Marshal(req)
	if err != nil {
		return parsedResponse{}, err
	}
	return invokeModule(cmdArgs, root, string(payload))
}

func validateSpecResponse(rawOut string) (parsedResponse, error) {
	dec := json.NewDecoder(strings.NewReader(rawOut))
	dec.UseNumber()

	var fields map[string]any
	if err := dec.Decode(&fields); err != nil {
		return parsedResponse{}, fmt.Errorf("stdout is not valid JSON: %v; raw=%q", err, rawOut)
	}
	if fields == nil {
		return parsedResponse{}, fmt.Errorf("expected JSON object, got null")
	}
	var extra any
	if err := dec.Decode(&extra); err != io.EOF {
		return parsedResponse{}, fmt.Errorf("stdout must contain exactly one JSON object; raw=%q", rawOut)
	}

	var missing []string
	for _, key := range requiredFields {
		if _, ok := fields[key]; !ok {
			missing = append(missing, key)
		}
	}
	if len(missing) > 0 {
		return parsedResponse{}, fmt.Errorf("missing required fields: %v", missing)
	}

	status, ok := fields["status"].(string)
	if !ok {
		return parsedResponse{}, fmt.Errorf("status must be a string, got %T", fields["status"])
	}
	stdout, ok := fields["stdout"].(string)
	if !ok {
		return parsedResponse{}, fmt.Errorf("stdout must be a string, got %T", fields["stdout"])
	}
	stderr, ok := fields["stderr"].(string)
	if !ok {
		return parsedResponse{}, fmt.Errorf("stderr must be a string, got %T", fields["stderr"])
	}

	resp := parsedResponse{Status: status, Stdout: stdout, Stderr: stderr}

	if rawExit := fields["exit_code"]; rawExit != nil {
		code, ok := parseIntField(rawExit)
		if !ok {
			return parsedResponse{}, fmt.Errorf("exit_code must be an integer or null, got %v", rawExit)
		}
		resp.ExitCode = &code
	}
	if rawMs := fields["execution_time_ms"]; rawMs != nil {
		ms, ok := parseNumberField(rawMs)
		if !ok {
			return parsedResponse{}, fmt.Errorf("execution_time_ms must be a number or null, got %v", rawMs)
		}
		resp.ExecutionTimeMs = &ms
	}

	switch status {
	case "success":
		if resp.ExitCode == nil || *resp.ExitCode != 0 || resp.ExecutionTimeMs == nil || *resp.ExecutionTimeMs < 0 {
			return parsedResponse{}, fmt.Errorf("success requires exit_code=0 and execution_time_ms>=0")
		}
	case "runtime_error":
		if resp.ExitCode == nil || *resp.ExitCode == 0 || resp.ExecutionTimeMs == nil || *resp.ExecutionTimeMs < 0 {
			return parsedResponse{}, fmt.Errorf("runtime_error requires non-zero int exit_code and execution_time_ms>=0")
		}
	case "timeout":
		if resp.ExitCode != nil || resp.ExecutionTimeMs == nil || *resp.ExecutionTimeMs <= 0 {
			return parsedResponse{}, fmt.Errorf("timeout requires exit_code=null and positive execution_time_ms")
		}
	case "compile_error", "unsupported_language", "internal_error":
		if resp.ExitCode != nil || resp.ExecutionTimeMs != nil {
			return parsedResponse{}, fmt.Errorf("%s requires exit_code=null and execution_time_ms=null", status)
		}
	default:
		return parsedResponse{}, fmt.Errorf("unknown status %q", status)
	}

	return resp, nil
}

func parseIntField(raw any) (int64, bool) {
	num, ok := raw.(json.Number)
	if !ok {
		return 0, false
	}
	if strings.ContainsAny(num.String(), ".eE") {
		return 0, false
	}
	val, err := num.Int64()
	return val, err == nil
}

func parseNumberField(raw any) (float64, bool) {
	num, ok := raw.(json.Number)
	if !ok {
		return 0, false
	}
	val, err := num.Float64()
	return val, err == nil
}

func checkSuccess(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "go",
		SourceCode: `package main` + "\n" + `import "fmt"` + "\n" + `func main(){fmt.Print("ok")}`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "success" {
		return "", fmt.Errorf("expected status=success, got %q (stderr=%q)", resp.Status, resp.Stderr)
	}
	if resp.Stdout != "ok" || resp.Stderr != "" {
		return "", fmt.Errorf("expected stdout='ok' and empty stderr, got stdout=%q stderr=%q", resp.Stdout, resp.Stderr)
	}
	return fmt.Sprintf("%.0f ms", *resp.ExecutionTimeMs), nil
}

func checkStdin(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language: "go",
		SourceCode: `package main
import ("fmt"; "io"; "os"; "strings")
func main(){b, _ := io.ReadAll(os.Stdin); fmt.Print(strings.TrimSpace(string(b)))}`,
		Stdin: "ping\n",
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "success" || resp.Stdout != "ping" {
		return "", fmt.Errorf("expected status=success stdout='ping', got status=%q stdout=%q", resp.Status, resp.Stdout)
	}
	return fmt.Sprintf("%.0f ms", *resp.ExecutionTimeMs), nil
}

func checkCompileError(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "go",
		SourceCode: `package main` + "\n" + `func main(){`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "compile_error" {
		return "", fmt.Errorf("expected status=compile_error, got %q", resp.Status)
	}
	if strings.TrimSpace(resp.Stderr) == "" {
		return "", errors.New("expected compiler error message in stderr")
	}
	return "stderr populated, exit_code=null, execution_time_ms=null", nil
}

func checkRuntimeError(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "go",
		SourceCode: `package main` + "\n" + `func main(){panic("boom")}`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "runtime_error" {
		return "", fmt.Errorf("expected status=runtime_error, got %q", resp.Status)
	}
	if !strings.Contains(resp.Stderr, "boom") {
		return "", fmt.Errorf("expected 'boom' in stderr, got %q", resp.Stderr)
	}
	return fmt.Sprintf("exit_code=%d, %.0f ms", *resp.ExitCode, *resp.ExecutionTimeMs), nil
}

func checkTimeout(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "go",
		SourceCode: `package main` + "\n" + `func main(){for{}}`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "timeout" {
		return "", fmt.Errorf("expected status=timeout, got %q", resp.Status)
	}
	return fmt.Sprintf("exit_code=null, execution_time_ms=%.0f ms", *resp.ExecutionTimeMs), nil
}

func checkUnsupportedLanguage(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "rust",
		SourceCode: `package main` + "\n" + `func main(){}`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "unsupported_language" {
		return "", fmt.Errorf("expected status=unsupported_language, got %q", resp.Status)
	}
	return "exit_code=null, execution_time_ms=null", nil
}

func checkOutputCap(cmdArgs []string, root string) (string, error) {
	resp, err := invokeJSON(cmdArgs, root, request{
		Language:   "go",
		SourceCode: `package main` + "\n" + `import ("fmt"; "strings")` + "\n" + `func main(){fmt.Print(strings.Repeat("a", 72000))}`,
	})
	if err != nil {
		return "", err
	}
	if resp.Status != "success" {
		return "", fmt.Errorf("expected status=success, got %q (stderr=%q)", resp.Status, resp.Stderr)
	}
	outBytes := len(resp.Stdout)
	if outBytes == 0 || outBytes > outputLimitBytes {
		return "", fmt.Errorf("stdout size %d bytes out of range (1..%d)", outBytes, outputLimitBytes)
	}
	return fmt.Sprintf("%d / %d bytes, %.0f ms", outBytes, outputLimitBytes, *resp.ExecutionTimeMs), nil
}

func checkMalformedJSON(cmdArgs []string, root string) (string, error) {
	resp, err := invokeModule(cmdArgs, root, "{not valid json")
	if err != nil {
		return "", err
	}
	if resp.Status != "internal_error" {
		return "", fmt.Errorf("expected status=internal_error, got %q", resp.Status)
	}
	if strings.TrimSpace(resp.Stderr) == "" {
		return "", errors.New("expected error message in stderr")
	}
	return "exited 0 with status=internal_error", nil
}