FROM golang:1.23-alpine

# Create a non-root user for the sandbox
RUN adduser -D -h /home/sandbox sandbox

WORKDIR /app

# Keep Go offline and point caches to a directory owned by sandbox
ENV GOCACHE=/home/sandbox/.cache/go-build \
    GOPATH=/home/sandbox/go \
    CGO_ENABLED=0 \
    GOTOOLCHAIN=local

# Pre-warm the Go build cache with common standard library packages
RUN mkdir -p /tmp/warmup /home/sandbox/.cache/go-build && \
    printf 'package main\nimport ("bufio";"fmt";"math";"os";"sort";"strconv";"strings")\nfunc main(){fmt.Println(bufio.ErrInvalidUnreadByte,math.Pi,os.Args,sort.IntsAreSorted,strconv.Itoa,strings.TrimSpace)}\n' > /tmp/warmup/main.go && \
    go build -o /tmp/warmup/app /tmp/warmup/main.go && \
    rm -rf /tmp/warmup && \
    chown -R sandbox:sandbox /home/sandbox

# Copy M3's files and build the executor binary
COPY executor.go execute /app/
RUN sed -i 's/\r$//' /app/execute && \
    go build -o /app/executor /app/executor.go && \
    chmod +x /app/execute

USER sandbox

ENTRYPOINT ["/app/execute"]