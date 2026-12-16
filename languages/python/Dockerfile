FROM docker.io/library/python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
COPY --chmod=0444 sandbox_worker.py /opt/mplab-python-worker.py
ENTRYPOINT ["/usr/bin/timeout", "--signal=KILL", "15s", "/usr/local/bin/python", "-ISBu", "-X", "utf8", "/opt/mplab-python-worker.py"]
