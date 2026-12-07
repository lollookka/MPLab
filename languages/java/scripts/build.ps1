# Compile the MPLab Java module (no Maven/Gradle needed - only a JDK 17+).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if (Test-Path build) { Remove-Item -Recurse -Force build }
New-Item -ItemType Directory -Force build/classes, build/test-classes | Out-Null
$main = Get-ChildItem -Recurse src/main/java -Filter *.java | ForEach-Object { $_.FullName }
$test = Get-ChildItem -Recurse src/test/java -Filter *.java | ForEach-Object { $_.FullName }
javac --release 17 -encoding UTF-8 -d build/classes $main
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
javac --release 17 -encoding UTF-8 -cp build/classes -d build/test-classes $test
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Build OK -> languages/java/build/"
