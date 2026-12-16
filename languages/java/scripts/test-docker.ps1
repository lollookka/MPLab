# Same test suite, but every student program runs in a Docker container (MPLAB_SANDBOX=docker),
# like it will on the faculty VM.
# Needs Docker Desktop running. The first run downloads eclipse-temurin:21-jdk (about 200 MB).
$ErrorActionPreference = "Continue"

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker isn't running. Start Docker Desktop and try again."
    exit 1
}
docker image inspect eclipse-temurin:21-jdk *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Pulling eclipse-temurin:21-jdk (first time only)..."
    docker pull eclipse-temurin:21-jdk
}

$env:MPLAB_SANDBOX = "docker"
& "$PSScriptRoot/test.ps1"
exit $LASTEXITCODE
