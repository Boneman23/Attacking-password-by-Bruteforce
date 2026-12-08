param(
    [ValidateSet("all", "test", "bench", "flags", "version")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BuildDir    = Join-Path $ProjectRoot "build"
$IncludeDir  = Join-Path $ProjectRoot "include"

if (-not (Test-Path $BuildDir)) {
    New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null
}

$MsysBin = "C:\msys64\ucrt64\bin"
if (Test-Path $MsysBin) {
    $env:PATH = "$MsysBin;$env:PATH"
}

$GppCmd = Get-Command "g++.exe" -ErrorAction SilentlyContinue
if (-not $GppCmd) {
    Write-Error "g++.exe not found. Please install MSYS2 UCRT64 toolchain or add g++ to PATH."
    exit 1
}
$Gpp = $GppCmd.Source

function Invoke-Compile {
    param(
        [string[]]$Flags,
        [string[]]$Sources,
        [string]$OutputExe
    )

    # Attempt static link first so binaries run standalone anywhere without external DLL PATH
    $StaticArgs = @("-std=c++17") + $Flags + @("-static", "-Wall", "-Wextra", "-I$IncludeDir") + $Sources + @("-o", $OutputExe)
    & $Gpp @StaticArgs
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Built (static): $OutputExe"
        return
    }

    Write-Host "[INFO] Static link returned $LASTEXITCODE; falling back to dynamic link + runtime DLL staging..."
    $DynArgs = @("-std=c++17") + $Flags + @("-Wall", "-Wextra", "-I$IncludeDir") + $Sources + @("-o", $OutputExe)
    & $Gpp @DynArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Compilation failed with exit code $LASTEXITCODE for $OutputExe"
        exit $LASTEXITCODE
    }

    if (Test-Path $MsysBin) {
        foreach ($dll in @("libgomp-1.dll", "libwinpthread-1.dll", "libstdc++-6.dll", "libgcc_s_seh-1.dll")) {
            $srcDll = Join-Path $MsysBin $dll
            if (Test-Path $srcDll) {
                Copy-Item -Force $srcDll (Join-Path $BuildDir $dll)
            }
        }
    }
    Write-Host "[OK] Built (dynamic): $OutputExe"
}

if ($Target -eq "version") {
    & $Gpp --version
    exit $LASTEXITCODE
}

$CoreSources = @(Join-Path $ProjectRoot "src\dot_sequential.cpp")
$OmpSource   = Join-Path $ProjectRoot "src\dot_openmp.cpp"
if (Test-Path $OmpSource) {
    $CoreSources += $OmpSource
}

if ($Target -eq "all" -or $Target -eq "test") {
    $TestSrc = Join-Path $ProjectRoot "tests\test_dot_product.cpp"
    if (Test-Path $TestSrc) {
        $TestExe = Join-Path $BuildDir "test_dot_product.exe"
        Invoke-Compile -Flags @("-O3", "-march=native", "-fopenmp") -Sources ($CoreSources + @($TestSrc)) -OutputExe $TestExe
    }
}

if ($Target -eq "all" -or $Target -eq "bench") {
    $MainSrc = Join-Path $ProjectRoot "src\main.cpp"
    if (Test-Path $MainSrc) {
        $BenchExe = Join-Path $BuildDir "dot_bench.exe"
        Invoke-Compile -Flags @("-O3", "-march=native", "-fopenmp") -Sources ($CoreSources + @($MainSrc)) -OutputExe $BenchExe
    }
}

if ($Target -eq "all" -or $Target -eq "flags") {
    $MainSrc = Join-Path $ProjectRoot "src\main.cpp"
    if (-not (Test-Path $MainSrc)) {
        Write-Error "src/main.cpp not found for flags build."
        exit 1
    }
    Invoke-Compile -Flags @("-O0", "-fopenmp") -Sources ($CoreSources + @($MainSrc)) -OutputExe (Join-Path $BuildDir "dot_bench_O0.exe")
    Invoke-Compile -Flags @("-O2", "-fopenmp") -Sources ($CoreSources + @($MainSrc)) -OutputExe (Join-Path $BuildDir "dot_bench_O2.exe")
    Invoke-Compile -Flags @("-O3", "-march=native", "-fopenmp") -Sources ($CoreSources + @($MainSrc)) -OutputExe (Join-Path $BuildDir "dot_bench_O3_native.exe")
}
