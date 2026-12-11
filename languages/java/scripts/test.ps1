# Build, then run the unit + spec conformance tests.
$ErrorActionPreference = "Stop"
& "$PSScriptRoot/build.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (-not $env:MPLAB_SANDBOX) { $env:MPLAB_SANDBOX = "local" }
$root = Split-Path -Parent $PSScriptRoot
java -cp "$root/build/classes;$root/build/test-classes" mplab.javarunner.ModuleTests
exit $LASTEXITCODE
