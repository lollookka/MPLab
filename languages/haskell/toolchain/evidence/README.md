# Actual Task B verification evidence

**Contributor:** DONG MINGKANG (22121729), Group 9 Member 1
**Run date:** 5 December 2026
**Environment:** local Colima Linux VM on an Apple Silicon macOS host; Debian 11 ARM64 container
**Result:** 23 checks passed; launcher exit code 0.

| Check | Observed result |
|---|---|
| Compiler and interactive version | GHC 9.6.7 and GHCi 9.6.7 |
| Bundled library | base-4.18.3.0 |
| Unprivileged execution | UID 65534 |
| Compile and run Hello.hs | Exit 0; `Hello from Group 9 Haskell!` |
| Compile and run Stdin.hs | Input `Mingkang`; exit 0; `Hello, Mingkang!` |
| GHCi expression | `sum [1..5] :: Int` returns `15` |
| GHCi type query | `map :: (a -> b) -> [a] -> [b]` |
| runghc source execution | Exit 0; same Hello output |
| Missing quote | Compilation exit 1; lexical error; no executable |
| Incompatible types | Compilation exit 1; type mismatch; no executable |
| Runtime division by zero | Compilation exit 0; execution exit 1; `divide by zero` on stderr |

- `task-b-results.txt` is the complete captured launcher output, including actual diagnostics and exit codes.
- `image.txt` records the resolved base-image digest and architecture.
- `image-build.txt` records the successful image build.

The shell log displays command arguments for readability, not as a shell-escaped replay script. Use `../verify.sh` as the exact executable procedure.

These files prove local isolated toolchain behavior only. They do not prove faculty approval, faculty VM deployment, compliance of a future public sandbox, or successful execution through MPLab. Rerun the checks in the designated approved environment and retain that separate evidence before claiming those milestones.
