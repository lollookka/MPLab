# Start the Java module API + shared web interface on http://127.0.0.1:8080
#   .\scripts\run-server.ps1 -Port 9000
param([int]$Port = 8080)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$root/build/classes")) { & "$PSScriptRoot/build.ps1" }
java -cp "$root/build/classes" mplab.javarunner.ApiServer --port $Port --static "$root/../../frontend" --examples "$root/examples"
