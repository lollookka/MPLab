# Local development server only (do NOT run on the faculty VM).
#   .\scripts\run-server.ps1 -Port 9000
param([int]$Port = 8080)
$ErrorActionPreference = "Stop"
if (-not $env:MPLAB_SANDBOX) { $env:MPLAB_SANDBOX = "local" }
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$root/build/classes")) { & "$PSScriptRoot/build.ps1" }
java -cp "$root/build/classes" mplab.javarunner.ApiServer --host 127.0.0.1 --port $Port --static "$root/../../frontend" --examples "$root/examples"
