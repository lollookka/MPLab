# Execution Controller and Language Selection

**Owner:** Group 2

The single door for running code in MPLab. It serves `POST /api/execute` ([API_SPEC.md](../API_SPEC.md)) and `GET /api/languages`, and hands each request to the module in `languages/<language>/`. Why it is built this way: [DESIGN.md](DESIGN.md). VM deployment runbook: [DEPLOYMENT.md](DEPLOYMENT.md).

## Build and run

Needs Rust (install for your user only, no admin rights: <https://rustup.rs>). POSIX only: Linux, macOS or WSL.

```bash
cd controller
cargo test                       # no Docker needed, uses fake modules
cargo build --release --locked
cd .. && controller/target/release/mplab-controller   # run from the repo root
```

Run live controller + module integration checks (auto-starts the controller if `--url` is omitted):

```bash
python3 controller/tests/integration_check.py
```

It listens on `127.0.0.1` only and logs one JSON line per request to stderr.

| Variable | Default | Meaning |
|---|---|---|
| `MPLAB_PORT` | `8000` | Port on 127.0.0.1 |
| `MPLAB_MAX_CONCURRENT` | number of CPUs | How many modules run at once. Extra requests wait up to 30 s, then get 503 |
| `MPLAB_ROOT` | current directory | The repo root, the folder that holds `languages/` |

## Endpoints

```bash
curl -s localhost:8000/api/execute -d '{"language":"ruby","source_code":"puts 10 + 20"}'
# {"status":"success","stdout":"30\n","stderr":"","exit_code":0,"execution_time_ms":41}

curl -s localhost:8000/api/languages
# [{"value":"c","name":"C","available":false}, ... ten entries in API_SPEC §4 order]
```

- A `language` outside API_SPEC §4 (including wrong case, like `"Python"`) gets `unsupported_language`, and no module is started.
- A listed language whose module isn't connected, or whose module fails or takes over 30 s, gets `internal_error` with the reason in `stderr`.
- HTTP 200 whenever the request was well formed. 400 for a malformed request, 413 for a body over 1 MB, 503 when busy (safe to retry). Every error body still has the five spec fields.
- Set your HTTP client timeout to at least 65 s.
- CORS is open (`Access-Control-Allow-Origin: *`) for frontend development on another port.

## Local frontend integration

Run `controller/target/release/mplab-controller` from the repo root on port `8000`, serve `frontend/` with any static server, and open it with `?api=http://127.0.0.1:8000/api` (CORS is open for local development; see [frontend/README.md](../frontend/README.md)).

## Connecting a language module

Add an executable file `languages/<language>/execute` following the authoritative module contract in [API_SPEC.md](../API_SPEC.md#7-module-contract). Nothing in `controller/` changes; your module is live once merged and pulled on the host.

Check your module before opening a PR:

```bash
printf '%s' '{"language":"ruby","source_code":"puts 1","stdin":""}' | languages/ruby/execute
curl -s localhost:8000/api/languages   # your language should show "available": true
```
