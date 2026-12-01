# Build, then run the unit + HTTP integration tests.
$ErrorActionPreference = "Stop"
& "$PSScriptRoot/build.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$root = Split-Path -Parent $PSScriptRoot
java -cp "$root/build/classes;$root/build/test-classes" mplab.javarunner.ModuleTests
exit $LASTEXITCODE
