# Execution Controller and C++ Module — VM Deployment Notes

**Owner:** Group 2 (for Group 10 deployment coordination and Faculty IT)

Architecture rationale lives in [DESIGN.md](DESIGN.md) §7. Keep VM hostnames, IPs, credentials, and `.env` secrets out of git.

## 1. Host Prerequisites

- **OS:** POSIX Linux VM (Ubuntu/Debian recommended) with an unprivileged service user (e.g., `mplab`).
- **Rust toolchain (user-level, no root needed):** install via `rustup` as the `mplab` user, or build a static binary elsewhere (`cargo build --release --locked --target x86_64-unknown-linux-musl`) and copy `controller/target/x86_64-unknown-linux-musl/release/mplab-controller` to `/srv/mplab/controller/target/release/mplab-controller` (matching `ExecStart` in Section 3).
- **Docker:** standard (rootful) Docker is recommended for the current C++ module (`languages/cpp/executor.py` runs containers with `--user "$(id -u):$(id -g)"`). Under rootless Docker, non-zero container UIDs map to subordinate host UIDs that cannot read `mplab`'s `0700` `mkdtemp` folder; if Faculty IT requires rootless Docker, change the C++ executor to `--user 0:0` (where container root maps to `mplab`).
- **Python 3 + C++ image:** Python 3 on `PATH` and:
  ```bash
  docker pull gcc:13
  ```
- **Other language modules:** pull/install every host dependency documented in each connected `languages/<language>/README.md` (e.g., `docker pull eclipse-temurin:21-jdk` for Java).

## 2. Checkout and Build

```bash
git clone https://github.com/lollookka/MPLab.git /srv/mplab
cd /srv/mplab/controller
cargo build --release --locked
cd /srv/mplab
ls -l languages/*/execute   # every connected launcher must have +x (0755)
```

## 3. systemd Service

Create `/etc/systemd/system/mplab-controller.service`:

```ini
[Unit]
Description=MPLab Execution Controller
After=network.target docker.service

[Service]
Type=simple
User=mplab
WorkingDirectory=/srv/mplab
Environment=MPLAB_PORT=8000
Environment=MPLAB_MAX_CONCURRENT=4
Environment=MPLAB_ROOT=/srv/mplab
ExecStart=/srv/mplab/controller/target/release/mplab-controller
Restart=on-failure
RestartSec=2
KillMode=control-group

[Install]
WantedBy=multi-user.target
```

Keep `KillMode=control-group` so stopping the service stops any running module process groups. If running rootless Docker (only compatible once the C++ module uses `--user 0:0`), enable lingering (`sudo loginctl enable-linger mplab`), drop `docker.service` from `After=`, and add `Environment=DOCKER_HOST=unix:///run/user/<uid>/docker.sock`. Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mplab-controller
```

## 4. nginx Reverse Proxy

Serve `frontend/` statically at `/`, send `/api/questions` to Group 4's lecturer service (port 8002) and every other `/api/` path to the loopback controller:

```nginx
server {
    listen 80;
    server_name _;

    root /srv/mplab/frontend;
    index index.html;

    client_max_body_size 1m;

    # Grading data holds every hidden test case. Group 5 reads it directly on
    # 127.0.0.1:8002, so nobody outside may. A regex location wins over the
    # prefix locations below.
    location ~* ^/api/questions/.*/grading {
        return 404;
    }

    # Group 4: lecturer question management
    location /api/questions {
        proxy_pass http://127.0.0.1:8002;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # Group 2: execution controller
    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 70s;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

Reload nginx (`sudo nginx -t && sudo systemctl reload nginx`). `proxy_read_timeout 70s` exceeds the controller's 30 s slot wait + 30 s module backstop.

- **Group 4's service must be running**, or `/api/questions` returns 502. See [services/lecturer/README.md](../services/lecturer/README.md) §8.9 for how to start it.
- **Group 6's submission service** needs its own `/api/submissions` location here once its HTTP server and port exist. Until then those requests reach the controller and get 404.
- **Not safe for students yet:** Group 4's API has no access control. Through nginx, anyone can read hidden test cases with `?include_hidden=true` or change questions. Agree on lecturer access before opening the site to students.

## 5. Stray Container Sweep

If a module times out or is killed, clean up any `mplab-*` containers older than 60 seconds every minute via cron or a systemd timer (run as `mplab` with `DOCKER_HOST` set if using rootless Docker, not as `root`):

```bash
cutoff=$(date -u +%s)
for id in $(docker ps -aq --filter "name=^mplab-"); do
  created=$(date -u -d "$(docker inspect -f '{{.Created}}' "$id")" +%s)
  [ $((cutoff - created)) -gt 60 ] && docker rm -f "$id"
done
```

## 6. Updates and Rollback

- **Language module updates:** `cd /srv/mplab && git pull --ff-only` (live immediately on the next request; pull/rebuild module Docker images if changed).
- **Controller updates:**
  ```bash
  cd /srv/mplab && git pull --ff-only
  cd /srv/mplab/controller && cargo build --release --locked
  sudo systemctl restart mplab-controller
  ```
- **Rollback:** `git checkout main && git reset --hard <previous-commit>` (staying on `main` so the next `git pull --ff-only` works; rebuild the controller if `controller/` changed) and `sudo systemctl restart mplab-controller`.

## 7. Smoke Tests and Logs

```bash
curl -s http://127.0.0.1:8000/api/languages
curl -s http://127.0.0.1:8000/api/execute \
  -H 'Content-Type: application/json' \
  -d '{"language":"cpp","source_code":"#include <iostream>\nint main(){std::cout<<10+20;}","stdin":""}'
python3 /srv/mplab/controller/tests/integration_check.py --url http://127.0.0.1:8000
```

From another machine, check the nginx routes (replace `<vm-host>`):

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://<vm-host>/api/languages            # 200, controller
curl -s -o /dev/null -w '%{http_code}\n' http://<vm-host>/api/questions            # 200, Group 4
curl -s -o /dev/null -w '%{http_code}\n' http://<vm-host>/api/questions/1/grading  # 404, blocked
```

Inspect structured JSON request logs (`time_ms`, `language`, `status`, `http`, `wall_ms`, `source_bytes`, optional `reason`/`module_stderr`):

```bash
journalctl -u mplab-controller -n 50 --no-pager
```

## 8. Security Checklist

- [ ] Controller binds to `127.0.0.1` only (`MPLAB_PORT`), reachable externally only through nginx.
- [ ] `/api/questions/{id}/grading` returns 404 from outside the VM (Section 7).
- [ ] Lecturer access control is in place before students use the site (Section 4).
- [ ] Controller runs directly on the VM host, **not** inside a container (modules bind-mount host temp directories into Docker sandboxes).
- [ ] Connected language modules use isolated sandboxes (`--network none`, `--read-only`, `--memory=256m`, `--cpus=1`).
- [ ] No passwords, API keys, private hostnames, or VM credentials committed to git.
