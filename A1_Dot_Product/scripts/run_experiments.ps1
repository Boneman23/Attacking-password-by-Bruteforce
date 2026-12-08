param(
    [switch]$SkipBuild,
    [int]$Runs = 7,
    [int]$Warmup = 1
)

$ErrorActionPreference = "Stop"

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BuildDir    = Join-Path $ProjectRoot "build"
$ResultsDir  = Join-Path $ProjectRoot "results"
$DataDir     = Join-Path $ProjectRoot "data"

if (-not (Test-Path $ResultsDir)) {
    New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
}

$BenchExe = Join-Path $BuildDir "dot_bench.exe"
if ((-not $SkipBuild) -and (-not (Test-Path $BenchExe))) {
    & (Join-Path $ScriptDir "build.ps1") all
}

if (-not (Test-Path $BenchExe)) {
    Write-Error "dot_bench.exe not found in $BuildDir. Run scripts/build.ps1 all first."
    exit 1
}

Write-Host "=== [1/4] Collecting Hardware & Compiler Environment Metadata ==="
python (Join-Path $ScriptDir "collect_env.py") --bench-exe $BenchExe --out (Join-Path $ResultsDir "environment.json")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$ScalingCsv = Join-Path $ResultsDir "raw_scaling.csv"
Write-Host "=== [2/4] Running Multi-Scale & Multi-Kernel Scaling Suite (Runs=$Runs, Warmup=$Warmup) ==="
& $BenchExe --mode scaling `
    --sizes "100000,1000000,10000000,100000000" `
    --threads "1,2,4,6,8,12,16,22" `
    --kernels "all" `
    --warmup $Warmup `
    --runs $Runs `
    --tag "O3_native" `
    --csv $ScalingCsv
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$PhasesCsv = Join-Path $ResultsDir "raw_phases.csv"
Write-Host "=== [3/4] Running End-to-End Scope Breakdown (Init vs Disk I/O vs Compute) ==="
& $BenchExe --mode phases `
    --sizes "100000,1000000,10000000" `
    --threads "1,2,4,8,16,22" `
    --runs $Runs `
    --tag "O3_native" `
    --temp-dir $DataDir `
    --csv $PhasesCsv
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$FlagsCsv = Join-Path $ResultsDir "raw_compiler_flags.csv"
$ExeO0 = Join-Path $BuildDir "dot_bench_O0.exe"
$ExeO2 = Join-Path $BuildDir "dot_bench_O2.exe"
$ExeO3 = Join-Path $BuildDir "dot_bench_O3_native.exe"
if ((Test-Path $ExeO0) -and (Test-Path $ExeO2) -and (Test-Path $ExeO3)) {
    Write-Host "=== [4/4] Running Compiler Optimization Flag Comparison (-O0 vs -O2 vs -O3 -march=native) ==="
    & $ExeO0 --mode scaling --sizes "10000000" --threads "1,6,12,16,22" --kernels "seq_baseline,omp_red_static,omp_simd_static" --warmup $Warmup --runs $Runs --tag "O0" --csv $FlagsCsv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $ExeO2 --mode scaling --sizes "10000000" --threads "1,6,12,16,22" --kernels "seq_baseline,omp_red_static,omp_simd_static" --warmup $Warmup --runs $Runs --tag "O2" --csv $FlagsCsv --append
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $ExeO3 --mode scaling --sizes "10000000" --threads "1,6,12,16,22" --kernels "seq_baseline,omp_red_static,omp_simd_static" --warmup $Warmup --runs $Runs --tag "O3_native" --csv $FlagsCsv --append
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "=== All Benchmark Suites Completed Successfully ==="
