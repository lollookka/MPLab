#!/bin/sh
# Only the supplied, trusted Task B fixtures are executed here.
set -eu
export LC_ALL=C
sandbox_dir=$(mktemp -d /tmp/haskell-task-b.XXXXXX)
trap 'rm -rf "$sandbox_dir"' EXIT HUP INT TERM
cp /src/fixtures/*.hs "$sandbox_dir/"
cd "$sandbox_dir"
passed=0
check() {
  label=$1
  shift
  if "$@"; then
    passed=$((passed + 1))
    printf 'PASS: %s\n' "$label"
  else
    printf 'FAIL: %s\n' "$label" >&2
    exit 1
  fi
}
run_case() {
  label=$1
  shift
  printf '\nTEST: %s\nCOMMAND:' "$label"
  for argument do printf ' %s' "$argument"; done
  printf '\n'
  rc=0
  "$@" > command.stdout 2> command.stderr || rc=$?
  printf 'exit_code=%s\nstdout:\n' "$rc"
  cat command.stdout
  printf 'stderr:\n'
  cat command.stderr
}
printf 'Task B actual toolchain verification\n'
date -u '+UTC timestamp: %Y-%m-%dT%H:%M:%SZ'
uname -sm
cat /etc/os-release
printf 'uid='; id -u
printf '\nVersions and bundled base library\n'
ghc --version
ghci --version
ghc-pkg latest base
check 'GHC version is 9.6.7' test "$(ghc --numeric-version)" = '9.6.7'
run_case 'Compile Hello' timeout 10 ghc -XHaskell2010 -O0 -Wall -fforce-recomp Hello.hs -o hello
check 'Hello compilation succeeds' test "$rc" -eq 0
run_case 'Execute Hello' timeout 5 ./hello
check 'Hello exits successfully' test "$rc" -eq 0
printf 'Hello from Group 9 Haskell!\n' > expected.txt
check 'Hello stdout matches' cmp -s expected.txt command.stdout
check 'Hello stderr empty' test ! -s command.stderr
printf 'Mingkang\n' > input.txt
run_case 'Compile stdin program' timeout 10 ghc -XHaskell2010 -O0 -Wall -fforce-recomp Stdin.hs -o stdin-demo
check 'Stdin compilation succeeds' test "$rc" -eq 0
run_case 'Execute with stdin Mingkang' timeout 5 ./stdin-demo < input.txt
check 'Stdin run succeeds' test "$rc" -eq 0
printf 'Hello, Mingkang!\n' > expected.txt
check 'Stdin stdout matches' cmp -s expected.txt command.stdout
run_case 'GHCi expression' timeout 10 ghci -ignore-dot-ghci -v0 -e 'sum [1..5] :: Int'
check 'GHCi exits successfully' test "$rc" -eq 0
printf '15\n' > expected.txt
check 'GHCi evaluates expression' cmp -s expected.txt command.stdout
run_case 'GHCi inferred type' timeout 10 ghci -ignore-dot-ghci -v0 -e ':type map'
check 'GHCi type query succeeds' test "$rc" -eq 0
check 'GHCi reports polymorphic map type' grep -F 'map :: (a -> b) -> [a] -> [b]' command.stdout
run_case 'runghc source execution' timeout 10 runghc -ignore-dot-ghci Hello.hs
check 'runghc succeeds' test "$rc" -eq 0
printf 'Hello from Group 9 Haskell!\n' > expected.txt
check 'runghc output matches' cmp -s expected.txt command.stdout
run_case 'Syntax error rejected' timeout 10 ghc -XHaskell2010 -O0 -fforce-recomp SyntaxError.hs -o syntax-error
check 'Syntax error rejected by compiler' test "$rc" -eq 1
check 'Syntax diagnostic references source' grep -F 'SyntaxError.hs:' command.stderr
check 'No executable created for syntax error' test ! -e syntax-error
run_case 'Type error rejected' timeout 10 ghc -XHaskell2010 -O0 -fforce-recomp TypeError.hs -o type-error
check 'Type error rejected by compiler' test "$rc" -eq 1
check 'Type diagnostic references source' grep -F 'TypeError.hs:' command.stderr
check 'No executable created for type error' test ! -e type-error
run_case 'Compile runtime-error fixture' timeout 10 ghc -XHaskell2010 -O0 -Wall -fforce-recomp RuntimeError.hs -o runtime-error
check 'Runtime-error fixture compiles' test "$rc" -eq 0
printf '0\n' > input.txt
run_case 'Runtime divide by zero with stdin 0' timeout 5 ./runtime-error < input.txt
check 'Runtime error exits nonzero' test "$rc" -eq 1
check 'Runtime diagnostic captured on stderr' grep -F 'divide by zero' command.stderr
printf '\nRESULT: %s checks passed\n' "$passed"
printf 'Scope: local isolated toolchain verification; no faculty VM or MPLab API claim.\n'
