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
$CompilerJson = (& $BenchExe --mode info) -join "`n"
$EnvScript = @"
import ctypes, datetime, json, os, platform, sys, winreg

compiler_info = json.loads(r'''$CompilerJson''')

cpu_name = platform.processor()
cpu_mhz = None
try:
    k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0')
    cpu_name = winreg.QueryValueEx(k, 'ProcessorNameString')[0].strip()
    cpu_mhz = int(winreg.QueryValueEx(k, '~MHz')[0])
except Exception:
    pass

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ('dwLength', ctypes.c_ulong),
        ('dwMemoryLoad', ctypes.c_ulong),
        ('ullTotalPhys', ctypes.c_ulonglong),
        ('ullAvailPhys', ctypes.c_ulonglong),
        ('ullTotalPageFile', ctypes.c_ulonglong),
        ('ullAvailPageFile', ctypes.c_ulonglong),
        ('ullTotalVirtual', ctypes.c_ulonglong),
        ('ullAvailVirtual', ctypes.c_ulonglong),
        ('ullAvailExtendedVirtual', ctypes.c_ulonglong),
    ]

mem = MEMORYSTATUSEX()
mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))

env_data = {
    "timestamp_local": datetime.datetime.now().astimezone().isoformat(),
    "cpu_model": cpu_name,
    "cpu_architecture": "Hybrid x86_64 (6 P-cores + 8 E-cores + 2 LP E-cores = 16 physical cores, 22 logical threads)" if "155H" in cpu_name else platform.machine(),
    "physical_cores": 16 if "155H" in cpu_name else None,
    "logical_processors": os.cpu_count(),
    "base_clock_mhz": cpu_mhz,
    "ram_total_gib": round(mem.ullTotalPhys / (1024 ** 3), 2),
    "ram_avail_gib": round(mem.ullAvailPhys / (1024 ** 3), 2),
    "os": platform.platform(),
    "python_version": sys.version.split()[0],
    "compiler": "MSYS2 MinGW-w64 UCRT64 g++ " + compiler_info.get("compiler_version", ""),
    "compiler_flags_primary": "-std=c++17 -O3 -march=native -fopenmp -static",
    "compiler_flags_tested": [
        "-std=c++17 -O0 -fopenmp -static",
        "-std=c++17 -O2 -fopenmp -static",
        "-std=c++17 -O3 -march=native -fopenmp -static"
    ],
    "openmp_spec": compiler_info.get("openmp_version"),
    "omp_max_threads": compiler_info.get("omp_max_threads"),
    "vector_alignment_bytes": compiler_info.get("alignment_bytes"),
    "precision": "IEEE-754 float64 (double, 8 bytes)"
}

out_file = os.path.join(r'''$ResultsDir''', 'environment.json')
with open(out_file, 'w', encoding='utf-8') as f:
    json.dump(env_data, f, indent=2, ensure_ascii=False)
print("[OK] Saved environment metadata to", out_file)
"@

python -c $EnvScript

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
