param(
    [ValidateSet("all", "unit-test", "smoke", "benchmark", "clean")]
    [string]$Action = "all"
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Push-Location $RootDir

try {
    $BuildDir = Join-Path $RootDir "build"
    $CC = "gcc"
    $CFlags = @("-O2", "-Wall", "-Wextra", "-std=c11", "-fopenmp", "-Iinclude")
    $LDFlags = @("-fopenmp", "-lm")

    function Invoke-BuildAll {
        New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null
        Write-Host "[BUILD] Building parallel_password.exe..." -ForegroundColor Cyan
        & $CC @CFlags src/main.c src/generator.c src/sequential.c src/parallel.c src/benchmark.c src/hash.c -o "$BuildDir\parallel_password.exe" @LDFlags
        if ($LASTEXITCODE -ne 0) { throw "Failed to build parallel_password.exe" }

        Write-Host "[BUILD] Building unit tests..." -ForegroundColor Cyan
        & $CC @CFlags src/generator.c tests/test_generator.c -o "$BuildDir\test_generator.exe" @LDFlags
        if ($LASTEXITCODE -ne 0) { throw "Failed to build test_generator.exe" }

        & $CC @CFlags src/generator.c src/sequential.c src/hash.c tests/test_sequential.c -o "$BuildDir\test_sequential.exe" @LDFlags
        if ($LASTEXITCODE -ne 0) { throw "Failed to build test_sequential.exe" }

        & $CC @CFlags src/generator.c src/hash.c src/parallel.c tests/test_parallel.c -o "$BuildDir\test_parallel.exe" @LDFlags
        if ($LASTEXITCODE -ne 0) { throw "Failed to build test_parallel.exe" }

        Write-Host "[OK] All targets built cleanly into build/." -ForegroundColor Green
    }

    function Invoke-UnitTests {
        if (-not (Test-Path "$BuildDir\test_parallel.exe")) { Invoke-BuildAll }

        Write-Host "`n[TEST] Running test_generator.exe..." -ForegroundColor Cyan
        & "$BuildDir\test_generator.exe"
        if ($LASTEXITCODE -ne 0) { throw "test_generator.exe failed" }

        Write-Host "`n[TEST] Running test_sequential.exe..." -ForegroundColor Cyan
        & "$BuildDir\test_sequential.exe"
        if ($LASTEXITCODE -ne 0) { throw "test_sequential.exe failed" }

        Write-Host "`n[TEST] Running test_parallel.exe..." -ForegroundColor Cyan
        & "$BuildDir\test_parallel.exe"
        if ($LASTEXITCODE -ne 0) { throw "test_parallel.exe failed" }

        Write-Host "`n[OK] All unit test suites passed." -ForegroundColor Green
    }

    function Invoke-SmokeTests {
        if (-not (Test-Path "$BuildDir\parallel_password.exe")) { Invoke-BuildAll }

        Write-Host "`n[SMOKE] Testing run mode (seq / static / dynamic)..." -ForegroundColor Cyan
        & "$BuildDir\parallel_password.exe" run seq 0123 0012 1 1
        if ($LASTEXITCODE -ne 0) { throw "smoke run seq failed" }
        & "$BuildDir\parallel_password.exe" run static 0123 0012 4 1
        if ($LASTEXITCODE -ne 0) { throw "smoke run static failed" }
        & "$BuildDir\parallel_password.exe" run dynamic 0123 0012 4 16
        if ($LASTEXITCODE -ne 0) { throw "smoke run dynamic failed" }

        Write-Host "`n[SMOKE] Testing run-hash mode against data/sample_hashes.txt..." -ForegroundColor Cyan
        $sampleFile = Join-Path $RootDir "data\sample_hashes.txt"
        $lines = Get-Content $sampleFile | Where-Object { $_ -and -not $_.StartsWith("#") }
        foreach ($line in $lines) {
            $parts = $line -split "\s+"
            if ($parts.Count -lt 5) { continue }
            $charset = $parts[0]
            $length = $parts[1]
            $md5 = $parts[2]
            $expectedFound = $parts[3]
            $expectedIdx = $parts[4]
            $out = & "$BuildDir\parallel_password.exe" run-hash static $charset $md5 $length 4 16
            if ($LASTEXITCODE -ne 0) { throw "run-hash failed for $md5" }
            $line0 = ($out | Select-Object -First 1)
            Write-Host "  $line0"
            if ($line0 -notmatch "found=$expectedFound found_index=$expectedIdx") {
                throw "Mismatch for hash ${md5}: expected found=$expectedFound found_index=$expectedIdx, got: $line0"
            }
        }
        Write-Host "[OK] All smoke tests matched data/sample_hashes.txt." -ForegroundColor Green
    }

    switch ($Action) {
        "all"       { Invoke-BuildAll }
        "unit-test" { Invoke-UnitTests }
        "smoke"     { Invoke-SmokeTests }
        "benchmark" {
            if (-not (Test-Path "$BuildDir\parallel_password.exe")) { Invoke-BuildAll }
            & "$BuildDir\parallel_password.exe" benchmark results/benchmark.csv
            if ($LASTEXITCODE -ne 0) { throw "benchmark failed" }
        }
        "clean" {
            if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
            Remove-Item -Force -ErrorAction SilentlyContinue "src/*.o", "parallel_password.exe", "test_generator.exe", "test_sequential.exe", "test_parallel.exe"
            Write-Host "[OK] Cleaned build artifacts." -ForegroundColor Green
        }
    }
}
finally {
    Pop-Location
}
