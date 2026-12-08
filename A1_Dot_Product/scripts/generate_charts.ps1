$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$ResultsDir  = Join-Path $ProjectRoot "results"
$ChartsDir   = Join-Path $ResultsDir "charts"

if (-not (Test-Path $ChartsDir)) {
    New-Item -ItemType Directory -Force -Path $ChartsDir | Out-Null
}

$Scaling = Import-Csv (Join-Path $ResultsDir "summary_scaling.csv")
$Phases  = Import-Csv (Join-Path $ResultsDir "summary_phases.csv")
$Flags   = Import-Csv (Join-Path $ResultsDir "summary_compiler_flags.csv")

function New-Canvas([int]$W = 1600, [int]$H = 960) {
    $bmp = New-Object System.Drawing.Bitmap($W, $H)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
    $g.Clear([System.Drawing.Color]::FromArgb(255, 250, 251, 253))
    return @{ Bmp = $bmp; G = $g; W = $W; H = $H }
}

function Get-Color([string]$Hex, [int]$Alpha = 255) {
    $Hex = $Hex.TrimStart('#')
    $r = [Convert]::ToInt32($Hex.Substring(0, 2), 16)
    $g = [Convert]::ToInt32($Hex.Substring(2, 2), 16)
    $b = [Convert]::ToInt32($Hex.Substring(4, 2), 16)
    return [System.Drawing.Color]::FromArgb($Alpha, $r, $g, $b)
}

$FontTitle    = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Bold)
$FontSubtitle = New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Regular)
$FontPanel    = New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)
$FontAxis     = New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)
$FontTick     = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)
$FontLegend   = New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Regular)
$FontSmall    = New-Object System.Drawing.Font("Segoe UI", 9, [System.Drawing.FontStyle]::Regular)

$BrushText    = New-Object System.Drawing.SolidBrush((Get-Color "#1E293B"))
$BrushMuted   = New-Object System.Drawing.SolidBrush((Get-Color "#64748B"))
$BrushWhite   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$PenGrid      = New-Object System.Drawing.Pen((Get-Color "#E2E8F0"), 1.0)
$PenGrid.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
$PenAxis      = New-Object System.Drawing.Pen((Get-Color "#475569"), 1.8)
$PenBorder    = New-Object System.Drawing.Pen((Get-Color "#CBD5E1"), 1.2)

function Draw-Header($g, [string]$Title, [string]$Subtitle) {
    $g.DrawString($Title, $FontTitle, $BrushText, 60, 22)
    $g.DrawString($Subtitle, $FontSubtitle, $BrushMuted, 62, 62)
}

function Draw-PlotBox($g, [float]$X, [float]$Y, [float]$W, [float]$H, [string]$PanelTitle = "") {
    $g.FillRectangle($BrushWhite, $X, $Y, $W, $H)
    $g.DrawRectangle($PenBorder, $X, $Y, $W, $H)
    if ($PanelTitle -ne "") {
        $g.DrawString($PanelTitle, $FontPanel, $BrushText, $X, ($Y - 30))
    }
}

function Draw-RotatedYLabel($g, [string]$Text, [float]$X, [float]$CenterY) {
    $state = $g.Save()
    $g.TranslateTransform($X, $CenterY)
    $g.RotateTransform(-90)
    $sz = $g.MeasureString($Text, $FontAxis)
    $g.DrawString($Text, $FontAxis, $BrushText, (-$sz.Width / 2.0), (-$sz.Height / 2.0))
    $g.Restore($state)
}

function Draw-CenteredString($g, [string]$Text, $Font, $Brush, [float]$CenterX, [float]$Y) {
    $sz = $g.MeasureString($Text, $Font)
    $g.DrawString($Text, $Font, $Brush, ($CenterX - $sz.Width / 2.0), $Y)
}

function Draw-RightString($g, [string]$Text, $Font, $Brush, [float]$RightX, [float]$CenterY) {
    $sz = $g.MeasureString($Text, $Font)
    $g.DrawString($Text, $Font, $Brush, ($RightX - $sz.Width), ($CenterY - $sz.Height / 2.0))
}

$ThreadTicks = @(1, 2, 4, 6, 8, 12, 16, 22)

# Helper to map X equally spaced across discrete thread ticks (cleaner visual spacing for 1,2,4,6,8,12,16,22)
function Map-ThreadX([int]$P, [float]$PlotX, [float]$PlotW) {
    $idx = [Array]::IndexOf($ThreadTicks, $P)
    if ($idx -lt 0) { $idx = 0 }
    $pad = 38.0
    $usable = $PlotW - 2.0 * $pad
    return $PlotX + $pad + ($idx / [double]($ThreadTicks.Count - 1)) * $usable
}

# ==============================================================================
# FIGURE 1: 2x2 Panel - Execution Time (ms) with Min-Max & IQR Error Bars
# ==============================================================================
$c1 = New-Canvas 1600 1000
$g = $c1.G
Draw-Header $g "Execution Time vs. Thread Count Across Dataset Scales (Median & Min-Max)" `
               "Intel Core Ultra 7 155H (6P + 8E + 2LPE = 22 Threads) | GCC 16.2.0 -O3 -march=native -fopenmp | 7 Measured Runs/Config"

$SizesInfo = @(
    @{ N = "100000";    Title = "N = 100,000 (1.53 MiB - L2/L3 Cache)";   X = 100; Y = 145; W = 640; H = 340 },
    @{ N = "1000000";   Title = "N = 1,000,000 (15.26 MiB - L3 Cache)";   X = 870; Y = 145; W = 640; H = 340 },
    @{ N = "10000000";  Title = "N = 10,000,000 (152.6 MiB - DRAM)";      X = 100; Y = 565; W = 640; H = 340 },
    @{ N = "100000000"; Title = "N = 100,000,000 (1.49 GiB - Large DRAM)"; X = 870; Y = 565; W = 640; H = 340 }
)

$SeriesFig1 = @(
    @{ Kernel = "omp_red_static";  Label = "OpenMP Reduction (Static)";  Color = "#2563EB" },
    @{ Kernel = "omp_red_guided";  Label = "OpenMP Reduction (Guided)";  Color = "#16A34A" },
    @{ Kernel = "omp_simd_static"; Label = "OpenMP + SIMD Aligned (64B)"; Color = "#DC2626" }
)

foreach ($pInfo in $SizesInfo) {
    $px = [float]$pInfo.X; $py = [float]$pInfo.Y; $pw = [float]$pInfo.W; $ph = [float]$pInfo.H
    Draw-PlotBox $g $px $py $pw $ph $pInfo.Title

    $subRows = $Scaling | Where-Object { $_.n -eq $pInfo.N -and ($_.kernel -in @("seq_baseline","omp_red_static","omp_red_guided","omp_simd_static")) }
    $maxY = 0.0
    foreach ($r in $subRows) {
        $v = [double]$r.compute_max_ms
        if ($v -gt $maxY) { $maxY = $v }
    }
    $maxY = $maxY * 1.12

    # Gridlines & Y ticks (5 intervals)
    for ($i = 0; $i -le 5; $i++) {
        $val = ($maxY / 5.0) * $i
        $yy = $py + $ph - ($i / 5.0) * ($ph - 20.0) - 5.0
        $g.DrawLine($PenGrid, $px, $yy, ($px + $pw), $yy)
        $fmt = if ($maxY -lt 1.0) { "{0:F3}" -f $val } elseif ($maxY -lt 15.0) { "{0:F1}" -f $val } else { "{0:F0}" -f $val }
        Draw-RightString $g $fmt $FontTick $BrushMuted ($px - 8) $yy
    }
    $g.DrawLine($PenAxis, $px, ($py + $ph), ($px + $pw), ($py + $ph))
    $g.DrawLine($PenAxis, $px, $py, $px, ($py + $ph))

    # X ticks
    foreach ($tp in $ThreadTicks) {
        $xx = Map-ThreadX $tp $px $pw
        $g.DrawLine($PenGrid, $xx, $py, $xx, ($py + $ph))
        Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py + $ph + 8)
    }
    Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px + $pw / 2.0) ($py + $ph + 32)
    Draw-RotatedYLabel $g "Compute Time (ms)" ($px - 62) ($py + $ph / 2.0)

    # Sequential baseline horizontal dashed line
    $seqRow = $subRows | Where-Object { $_.kernel -eq "seq_baseline" } | Select-Object -First 1
    if ($seqRow) {
        $seqVal = [double]$seqRow.compute_median_ms
        $syy = $py + $ph - ($seqVal / $maxY) * ($ph - 20.0) - 5.0
        $penSeq = New-Object System.Drawing.Pen((Get-Color "#475569"), 2.0)
        $penSeq.DashStyle = [System.Drawing.Drawing2D.DashStyle]::DashDot
        $g.DrawLine($penSeq, ($px + 10), $syy, ($px + $pw - 10), $syy)
        $lblSeq = "seq_baseline = {0:F3} ms" -f $seqVal
        $g.DrawString($lblSeq, $FontSmall, $BrushText, ($px + $pw - 175), ($syy - 18))
    }

    foreach ($ser in $SeriesFig1) {
        $rows = $subRows | Where-Object { $_.kernel -eq $ser.Kernel } | Sort-Object { [int]$_.threads }
        $col = Get-Color $ser.Color
        $penLine = New-Object System.Drawing.Pen($col, 2.6)
        $penErr  = New-Object System.Drawing.Pen((Get-Color $ser.Color 150), 1.5)
        $brPt    = New-Object System.Drawing.SolidBrush($col)

        $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
        foreach ($r in $rows) {
            $tp  = [int]$r.threads
            $med = [double]$r.compute_median_ms
            $mn  = [double]$r.compute_min_ms
            $mx  = [double]$r.compute_max_ms
            $xx  = Map-ThreadX $tp $px $pw
            $ym  = $py + $ph - ($med / $maxY) * ($ph - 20.0) - 5.0
            $y1  = $py + $ph - ($mn / $maxY) * ($ph - 20.0) - 5.0
            $y2  = $py + $ph - ($mx / $maxY) * ($ph - 20.0) - 5.0

            $g.DrawLine($penErr, $xx, $y1, $xx, $y2)
            $g.DrawLine($penErr, ($xx - 4), $y1, ($xx + 4), $y1)
            $g.DrawLine($penErr, ($xx - 4), $y2, ($xx + 4), $y2)
            $pts.Add((New-Object System.Drawing.PointF($xx, $ym)))
        }
        if ($pts.Count -ge 2) {
            $g.DrawLines($penLine, $pts.ToArray())
        }
        foreach ($pt in $pts) {
            $g.FillEllipse($brPt, ($pt.X - 4.5), ($pt.Y - 4.5), 9.0, 9.0)
        }
    }
}

# Legend at bottom
$legX = 320.0; $legY = 958.0
$penSeqLeg = New-Object System.Drawing.Pen((Get-Color "#475569"), 2.0)
$penSeqLeg.DashStyle = [System.Drawing.Drawing2D.DashStyle]::DashDot
$g.DrawLine($penSeqLeg, $legX, ($legY + 10), ($legX + 30), ($legY + 10))
$g.DrawString("Sequential Baseline (T_seq)", $FontLegend, $BrushText, ($legX + 36), $legY)
$legX += 260
foreach ($ser in $SeriesFig1) {
    $col = Get-Color $ser.Color
    $pL = New-Object System.Drawing.Pen($col, 3.0)
    $bL = New-Object System.Drawing.SolidBrush($col)
    $g.DrawLine($pL, $legX, ($legY + 10), ($legX + 30), ($legY + 10))
    $g.FillEllipse($bL, ($legX + 11), ($legY + 6), 8, 8)
    $g.DrawString($ser.Label, $FontLegend, $BrushText, ($legX + 36), $legY)
    $legX += 285
}
$c1.Bmp.Save((Join-Path $ChartsDir "fig1_execution_time_scaling.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c1.Bmp.Dispose()
Write-Host "[OK] Saved fig1_execution_time_scaling.png"

# ==============================================================================
# FIGURE 2: Speedup & Parallel Efficiency Across All 4 Dataset Sizes (omp_simd_static)
# ==============================================================================
$c2 = New-Canvas 1600 880
$g = $c2.G
Draw-Header $g "Speedup (S_p) and Parallel Efficiency (E_p) Across Data Scales" `
               "Kernel: omp_simd_static vs. seq_baseline | Demonstrates Overhead (10^5), L3 Cache Super-gain (10^6), and DRAM Wall (10^8)"

$ScaleSeries = @(
    @{ N = "100000";    Label = "N = 10^5 (1.53 MiB - L2/L3)";  Color = "#9333EA" },
    @{ N = "1000000";   Label = "N = 10^6 (15.3 MiB - L3)";     Color = "#16A34A" },
    @{ N = "10000000";  Label = "N = 10^7 (152.6 MiB - DRAM)";  Color = "#2563EB" },
    @{ N = "100000000"; Label = "N = 10^8 (1.49 GiB - DRAM)";   Color = "#DC2626" }
)

# Left panel: Speedup
$px1 = 105.0; $py1 = 150.0; $pw1 = 640.0; $ph1 = 600.0
Draw-PlotBox $g $px1 $py1 $pw1 $ph1 "A. Speedup S_p = T_seq / T_p"
$maxSp = 6.0
for ($i = 0; $i -le 6; $i++) {
    $yy = $py1 + $ph1 - ($i / $maxSp) * ($ph1 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px1, $yy, ($px1 + $pw1), $yy)
    Draw-RightString $g ("{0:F1}x" -f [double]$i) $FontTick $BrushMuted ($px1 - 8) $yy
}
$g.DrawLine($PenAxis, $px1, ($py1 + $ph1), ($px1 + $pw1), ($py1 + $ph1))
$g.DrawLine($PenAxis, $px1, $py1, $px1, ($py1 + $ph1))
foreach ($tp in $ThreadTicks) {
    $xx = Map-ThreadX $tp $px1 $pw1
    $g.DrawLine($PenGrid, $xx, $py1, $xx, ($py1 + $ph1))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py1 + $ph1 + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px1 + $pw1 / 2.0) ($py1 + $ph1 + 36)
Draw-RotatedYLabel $g "Speedup vs. Sequential Baseline (x)" ($px1 - 62) ($py1 + $ph1 / 2.0)

# Ideal linear speedup reference up to P=6
$penIdeal = New-Object System.Drawing.Pen((Get-Color "#94A3B8"), 2.0)
$penIdeal.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
$idealPts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
foreach ($tp in @(1, 2, 4, 6)) {
    $xx = Map-ThreadX $tp $px1 $pw1
    $yy = $py1 + $ph1 - ($tp / $maxSp) * ($ph1 - 25.0) - 5.0
    $idealPts.Add((New-Object System.Drawing.PointF($xx, $yy)))
}
$g.DrawLines($penIdeal, $idealPts.ToArray())
$g.DrawString("Ideal Linear (S_p = P)", $FontSmall, $BrushMuted, ($px1 + 190), ($py1 + 25))

foreach ($sc in $ScaleSeries) {
    $rows = $Scaling | Where-Object { $_.n -eq $sc.N -and $_.kernel -eq "omp_simd_static" } | Sort-Object { [int]$_.threads }
    $col = Get-Color $sc.Color
    $pen = New-Object System.Drawing.Pen($col, 2.8)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $xx = Map-ThreadX ([int]$r.threads) $px1 $pw1
        $sp = [double]$r.speedup_compute_vs_seq
        $yy = $py1 + $ph1 - ([Math]::Min($sp, $maxSp) / $maxSp) * ($ph1 - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5), ($pt.Y - 5), 10, 10) }
}

# Right panel: Efficiency
$px2 = 870.0; $py2 = 150.0; $pw2 = 640.0; $ph2 = 600.0
Draw-PlotBox $g $px2 $py2 $pw2 $ph2 "B. Parallel Efficiency E_p = S_p / P (%)"
$maxEf = 250.0
for ($i = 0; $i -le 5; $i++) {
    $val = 50.0 * $i
    $yy = $py2 + $ph2 - ($val / $maxEf) * ($ph2 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px2, $yy, ($px2 + $pw2), $yy)
    Draw-RightString $g ("{0:F0}%" -f $val) $FontTick $BrushMuted ($px2 - 8) $yy
}
# 100% reference line
$y100 = $py2 + $ph2 - (100.0 / $maxEf) * ($ph2 - 25.0) - 5.0
$g.DrawLine($penIdeal, $px2, $y100, ($px2 + $pw2), $y100)
$g.DrawString("100% Ideal Scalar Efficiency (SIMD > 100% at low P)", $FontSmall, $BrushMuted, ($px2 + 230), ($y100 - 18))

$g.DrawLine($PenAxis, $px2, ($py2 + $ph2), ($px2 + $pw2), ($py2 + $ph2))
$g.DrawLine($PenAxis, $px2, $py2, $px2, ($py2 + $ph2))
foreach ($tp in $ThreadTicks) {
    $xx = Map-ThreadX $tp $px2 $pw2
    $g.DrawLine($PenGrid, $xx, $py2, $xx, ($py2 + $ph2))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py2 + $ph2 + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px2 + $pw2 / 2.0) ($py2 + $ph2 + 36)
Draw-RotatedYLabel $g "Parallel Efficiency (%)" ($px2 - 62) ($py2 + $ph2 / 2.0)

foreach ($sc in $ScaleSeries) {
    $rows = $Scaling | Where-Object { $_.n -eq $sc.N -and $_.kernel -eq "omp_simd_static" } | Sort-Object { [int]$_.threads }
    $col = Get-Color $sc.Color
    $pen = New-Object System.Drawing.Pen($col, 2.8)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $xx = Map-ThreadX ([int]$r.threads) $px2 $pw2
        $ef = 100.0 * [double]$r.efficiency_compute_vs_seq
        $yy = $py2 + $ph2 - ([Math]::Min($ef, $maxEf) / $maxEf) * ($ph2 - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5), ($pt.Y - 5), 10, 10) }
}

$legX = 240.0; $legY = 825.0
foreach ($sc in $ScaleSeries) {
    $col = Get-Color $sc.Color
    $pL = New-Object System.Drawing.Pen($col, 3.0)
    $bL = New-Object System.Drawing.SolidBrush($col)
    $g.DrawLine($pL, $legX, ($legY + 10), ($legX + 30), ($legY + 10))
    $g.FillEllipse($bL, ($legX + 11), ($legY + 6), 8, 8)
    $g.DrawString($sc.Label, $FontLegend, $BrushText, ($legX + 36), $legY)
    $legX += 290
}
$c2.Bmp.Save((Join-Path $ChartsDir "fig2_speedup_and_efficiency.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c2.Bmp.Dispose()
Write-Host "[OK] Saved fig2_speedup_and_efficiency.png"

# ==============================================================================
# FIGURE 3: Effective Memory Bandwidth (GB/s) - L3 Cache vs LPDDR5x DRAM Roofline
# ==============================================================================
$c3 = New-Canvas 1600 840
$g = $c3.G
Draw-Header $g "Sustained Effective Memory Bandwidth (GB/s) vs. Thread Count" `
               "Arithmetic Intensity = 0.125 FLOP/Byte (16 Bytes/Element Pair) | L3 Cache Peak ~119 GB/s vs. LPDDR5x DRAM Ceiling ~74.4 GB/s"

$px = 120.0; $py = 145.0; $pw = 1380.0; $ph = 570.0
Draw-PlotBox $g $px $py $pw $ph "Effective Memory Throughput (2 * N * 8 Bytes / T_median)"
$maxBW = 135.0
for ($i = 0; $i -le 9; $i++) {
    $val = 15.0 * $i
    $yy = $py + $ph - ($val / $maxBW) * ($ph - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px, $yy, ($px + $pw), $yy)
    Draw-RightString $g ("{0:F0} GB/s" -f $val) $FontTick $BrushMuted ($px - 8) $yy
}

# DRAM Bandwidth Ceiling annotation at ~74.4 GB/s
$yDram = $py + $ph - (74.4 / $maxBW) * ($ph - 25.0) - 5.0
$penDram = New-Object System.Drawing.Pen((Get-Color "#DC2626"), 1.8)
$penDram.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
$g.DrawLine($penDram, $px, $yDram, ($px + $pw), $yDram)
$g.DrawString("Measured LPDDR5x DRAM Sustained Ceiling (~74.4 GB/s)", $FontLegend, (New-Object System.Drawing.SolidBrush((Get-Color "#B91C1C"))), ($px + 760), ($yDram - 24))

$g.DrawLine($PenAxis, $px, ($py + $ph), ($px + $pw), ($py + $ph))
$g.DrawLine($PenAxis, $px, $py, $px, ($py + $ph))
foreach ($tp in $ThreadTicks) {
    $xx = Map-ThreadX $tp $px $pw
    $g.DrawLine($PenGrid, $xx, $py, $xx, ($py + $ph))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py + $ph + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px + $pw / 2.0) ($py + $ph + 36)
Draw-RotatedYLabel $g "Effective Memory Bandwidth (GB/s)" ($px - 75) ($py + $ph / 2.0)

foreach ($sc in $ScaleSeries) {
    $rows = $Scaling | Where-Object { $_.n -eq $sc.N -and $_.kernel -eq "omp_simd_static" } | Sort-Object { [int]$_.threads }
    $col = Get-Color $sc.Color
    $pen = New-Object System.Drawing.Pen($col, 3.0)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $xx = Map-ThreadX ([int]$r.threads) $px $pw
        $bw = [double]$r.bandwidth_gbps
        $yy = $py + $ph - ($bw / $maxBW) * ($ph - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5.5), ($pt.Y - 5.5), 11, 11) }
}

$legX = 240.0; $legY = 785.0
foreach ($sc in $ScaleSeries) {
    $col = Get-Color $sc.Color
    $pL = New-Object System.Drawing.Pen($col, 3.0)
    $bL = New-Object System.Drawing.SolidBrush($col)
    $g.DrawLine($pL, $legX, ($legY + 10), ($legX + 30), ($legY + 10))
    $g.FillEllipse($bL, ($legX + 11), ($legY + 6), 8, 8)
    $g.DrawString($sc.Label, $FontLegend, $BrushText, ($legX + 36), $legY)
    $legX += 290
}
$c3.Bmp.Save((Join-Path $ChartsDir "fig3_bandwidth_roofline.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c3.Bmp.Dispose()
Write-Host "[OK] Saved fig3_bandwidth_roofline.png"

# ==============================================================================
# FIGURE 4: Synchronization Overhead & Cache-Line False Sharing (2 Panels, N=10^6)
# ==============================================================================
$c4 = New-Canvas 1600 880
$g = $c4.G
Draw-Header $g "Impact of Synchronization Bottlenecks & 64-Byte Cache-Line False Sharing" `
               "Dataset N = 1,000,000 (15.26 MiB, L3 Cache Resident) | Left: Log10 Time Across All Variants | Right: False Sharing vs. 64B Padding"

# Left Panel: Log10 Compute Time (0.1 ms to 100 ms -> log10 from -1 to +2)
$px1 = 110.0; $py1 = 150.0; $pw1 = 635.0; $ph1 = 600.0
Draw-PlotBox $g $px1 $py1 $pw1 $ph1 "A. All Agglomeration Levels (Log10 Scale, N = 10^6)"
$logMin = -1.0; $logMax = 2.1
foreach ($exp in @(-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0)) {
    $val = [Math]::Pow(10.0, $exp)
    $yy = $py1 + $ph1 - (($exp - $logMin) / ($logMax - $logMin)) * ($ph1 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px1, $yy, ($px1 + $pw1), $yy)
    $lbl = if ($val -lt 1.0) { "{0:F2}" -f $val } elseif ($val -lt 10.0) { "{0:F1}" -f $val } else { "{0:F0}" -f $val }
    Draw-RightString $g "$lbl ms" $FontTick $BrushMuted ($px1 - 8) $yy
}
$g.DrawLine($PenAxis, $px1, ($py1 + $ph1), ($px1 + $pw1), ($py1 + $ph1))
$g.DrawLine($PenAxis, $px1, $py1, $px1, ($py1 + $ph1))
foreach ($tp in $ThreadTicks) {
    $xx = Map-ThreadX $tp $px1 $pw1
    $g.DrawLine($PenGrid, $xx, $py1, $xx, ($py1 + $ph1))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py1 + $ph1 + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px1 + $pw1 / 2.0) ($py1 + $ph1 + 36)
Draw-RotatedYLabel $g "Median Compute Time (ms, Log10)" ($px1 - 72) ($py1 + $ph1 / 2.0)

$SyncSeries = @(
    @{ Kernel = "omp_atomic";        Label = "omp_atomic (No Agglomeration)"; Color = "#7C2D12" },
    @{ Kernel = "omp_false_sharing"; Label = "omp_false_sharing (Unpadded)";  Color = "#EA580C" },
    @{ Kernel = "omp_padded";        Label = "omp_padded (alignas(64))";      Color = "#D97706" },
    @{ Kernel = "omp_red_static";    Label = "omp_red_static (Register)";     Color = "#2563EB" },
    @{ Kernel = "omp_simd_static";   Label = "omp_simd_static (Register+AVX2)"; Color = "#16A34A" }
)

foreach ($ser in $SyncSeries) {
    $rows = $Scaling | Where-Object { $_.n -eq "1000000" -and $_.kernel -eq $ser.Kernel } | Sort-Object { [int]$_.threads }
    $col = Get-Color $ser.Color
    $pen = New-Object System.Drawing.Pen($col, 2.8)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $xx = Map-ThreadX ([int]$r.threads) $px1 $pw1
        $lg = [Math]::Log10([double]$r.compute_median_ms)
        $yy = $py1 + $ph1 - (($lg - $logMin) / ($logMax - $logMin)) * ($ph1 - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5), ($pt.Y - 5), 10, 10) }
}

# Right Panel: Direct Linear Comparison of False Sharing vs 64B Padded vs Register Reduction (N=10^6)
$px2 = 870.0; $py2 = 150.0; $pw2 = 640.0; $ph2 = 600.0
Draw-PlotBox $g $px2 $py2 $pw2 $ph2 "B. False Sharing vs. 64B Cache-Line Padding (Linear ms)"
$maxFs = 2.5
for ($i = 0; $i -le 5; $i++) {
    $val = 0.5 * $i
    $yy = $py2 + $ph2 - ($val / $maxFs) * ($ph2 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px2, $yy, ($px2 + $pw2), $yy)
    Draw-RightString $g ("{0:F1} ms" -f $val) $FontTick $BrushMuted ($px2 - 8) $yy
}
$g.DrawLine($PenAxis, $px2, ($py2 + $ph2), ($px2 + $pw2), ($py2 + $ph2))
$g.DrawLine($PenAxis, $px2, $py2, $px2, ($py2 + $ph2))
foreach ($tp in $ThreadTicks) {
    $xx = Map-ThreadX $tp $px2 $pw2
    $g.DrawLine($PenGrid, $xx, $py2, $xx, ($py2 + $ph2))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py2 + $ph2 + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px2 + $pw2 / 2.0) ($py2 + $ph2 + 36)
Draw-RotatedYLabel $g "Median Compute Time (ms)" ($px2 - 66) ($py2 + $ph2 / 2.0)

foreach ($ser in $SyncSeries | Where-Object { $_.Kernel -ne "omp_atomic" }) {
    $rows = $Scaling | Where-Object { $_.n -eq "1000000" -and $_.kernel -eq $ser.Kernel } | Sort-Object { [int]$_.threads }
    $col = Get-Color $ser.Color
    $pen = New-Object System.Drawing.Pen($col, 2.8)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $xx = Map-ThreadX ([int]$r.threads) $px2 $pw2
        $v  = [double]$r.compute_median_ms
        $yy = $py2 + $ph2 - ([Math]::Min($v, $maxFs) / $maxFs) * ($ph2 - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5), ($pt.Y - 5), 10, 10) }
}
$g.DrawString("At P=8: Padding cuts time from 1.12 ms -> 0.72 ms (-35.7%)", $FontSmall, $BrushText, ($px2 + 135), ($py2 + 45))
$g.DrawString("Register reduction + SIMD cuts further -> 0.134 ms (5.4x faster)", $FontSmall, $BrushText, ($px2 + 135), ($py2 + 65))

$legX = 65.0; $legY = 825.0
foreach ($ser in $SyncSeries) {
    $col = Get-Color $ser.Color
    $pL = New-Object System.Drawing.Pen($col, 3.0)
    $bL = New-Object System.Drawing.SolidBrush($col)
    $g.DrawLine($pL, $legX, ($legY + 10), ($legX + 26), ($legY + 10))
    $g.FillEllipse($bL, ($legX + 9), ($legY + 6), 8, 8)
    $g.DrawString($ser.Label, $FontSmall, $BrushText, ($legX + 32), ($legY + 2))
    $legX += 300
}
$c4.Bmp.Save((Join-Path $ChartsDir "fig4_synchronization_false_sharing.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c4.Bmp.Dispose()
Write-Host "[OK] Saved fig4_synchronization_false_sharing.png"

# ==============================================================================
# FIGURE 5: Hybrid P-Core / E-Core Scheduling Comparison (Static vs Dynamic vs Guided, N=10^8)
# ==============================================================================
$c5 = New-Canvas 1600 840
$g = $c5.G
Draw-Header $g "OpenMP Mapping Strategies on Hybrid CPU (Static vs. Dynamic vs. Guided)" `
               "N = 100,000,000 (1.49 GiB) on Intel Core Ultra 7 155H (6 P-cores / 12 HT + 8 E-cores + 2 LP E-cores) | Bars show Median Speedup & IQR"

$px = 120.0; $py = 150.0; $pw = 1380.0; $ph = 560.0
Draw-PlotBox $g $px $py $pw $ph "Compute Speedup vs. seq_baseline Across Thread Regimes (P = 1..22)"
$maxSp5 = 4.6
for ($i = 0; $i -le 9; $i++) {
    $val = 0.5 * $i
    $yy = $py + $ph - ($val / $maxSp5) * ($ph - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px, $yy, ($px + $pw), $yy)
    Draw-RightString $g ("{0:F1}x" -f $val) $FontTick $BrushMuted ($px - 8) $yy
}
$g.DrawLine($PenAxis, $px, ($py + $ph), ($px + $pw), ($py + $ph))
$g.DrawLine($PenAxis, $px, $py, $px, ($py + $ph))

$SchedSeries = @(
    @{ Kernel = "omp_red_static";  Label = "schedule(static)";         Color = "#2563EB" },
    @{ Kernel = "omp_red_dynamic"; Label = "schedule(dynamic, 65536)"; Color = "#F59E0B" },
    @{ Kernel = "omp_red_guided";  Label = "schedule(guided, 4096)";   Color = "#16A34A" },
    @{ Kernel = "omp_simd_static"; Label = "simd + schedule(static)";  Color = "#DC2626" }
)

$groupWidth = 115.0
$barW = $groupWidth / $SchedSeries.Count
for ($ti = 0; $ti -lt $ThreadTicks.Count; $ti++) {
    $tp = $ThreadTicks[$ti]
    $cx = $px + 95.0 + $ti * (($pw - 190.0) / ($ThreadTicks.Count - 1))
    Draw-CenteredString $g "P = $tp" $FontTick $BrushText $cx ($py + $ph + 10)

    for ($si = 0; $si -lt $SchedSeries.Count; $si++) {
        $ser = $SchedSeries[$si]
        $row = $Scaling | Where-Object { $_.n -eq "100000000" -and $_.kernel -eq $ser.Kernel -and [int]$_.threads -eq $tp } | Select-Object -First 1
        if ($row) {
            $sp  = [double]$row.speedup_compute_vs_seq
            $seq = [double]$row.seq_compute_ms
            $q25 = [double]$row.compute_q25_ms
            $q75 = [double]$row.compute_q75_ms
            $spLow  = if ($q75 -gt 0) { $seq / $q75 } else { $sp }
            $spHigh = if ($q25 -gt 0) { $seq / $q25 } else { $sp }

            $bh = ($sp / $maxSp5) * ($ph - 25.0)
            $bx = $cx - ($groupWidth / 2.0) + $si * $barW
            $by = $py + $ph - $bh - 1.0
            $br = New-Object System.Drawing.SolidBrush((Get-Color $ser.Color))
            $g.FillRectangle($br, $bx, $by, ($barW - 3.0), $bh)

            $yLow  = $py + $ph - ([Math]::Min($spLow, $maxSp5) / $maxSp5) * ($ph - 25.0) - 1.0
            $yHigh = $py + $ph - ([Math]::Min($spHigh, $maxSp5) / $maxSp5) * ($ph - 25.0) - 1.0
            $bcx   = $bx + ($barW - 3.0) / 2.0
            $penW  = New-Object System.Drawing.Pen((Get-Color "#1E293B"), 1.4)
            $g.DrawLine($penW, $bcx, $yLow, $bcx, $yHigh)
            $g.DrawLine($penW, ($bcx - 3.5), $yLow, ($bcx + 3.5), $yLow)
            $g.DrawLine($penW, ($bcx - 3.5), $yHigh, ($bcx + 3.5), $yHigh)
        }
    }
}
Draw-CenteredString $g "Thread Count Regimes (P <= 6: P-cores | P = 8..12: P+HT/E-core Transition | P = 16..22: Full Hybrid Saturation)" $FontAxis $BrushText ($px + $pw / 2.0) ($py + $ph + 40)
Draw-RotatedYLabel $g "Median Compute Speedup (x)" ($px - 70) ($py + $ph / 2.0)

$legX = 250.0; $legY = 780.0
foreach ($ser in $SchedSeries) {
    $bL = New-Object System.Drawing.SolidBrush((Get-Color $ser.Color))
    $g.FillRectangle($bL, $legX, ($legY + 3), 22, 14)
    $g.DrawString($ser.Label, $FontLegend, $BrushText, ($legX + 30), $legY)
    $legX += 295
}
$c5.Bmp.Save((Join-Path $ChartsDir "fig5_hybrid_scheduling.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c5.Bmp.Dispose()
Write-Host "[OK] Saved fig5_hybrid_scheduling.png"

# ==============================================================================
# FIGURE 6: Scope / Phase Breakdown (Init vs Disk I/O vs Compute) & Amdahl's Law (N=10^7)
# ==============================================================================
$c6 = New-Canvas 1600 880
$g = $c6.G
Draw-Header $g "Phase Timing Breakdown (Init, Disk I/O, Compute) & Amdahl's Law Impact" `
               "Dataset N = 10,000,000 (152.6 MiB) | Comparing Sequential Init, Parallel First-Touch Init, and Binary Disk File I/O"

$PhaseTicks = @(1, 2, 4, 8, 16, 22)

# Left Panel: Stacked time at P=1 vs P=8 vs P=22 across the 3 modes
$px1 = 110.0; $py1 = 150.0; $pw1 = 650.0; $ph1 = 590.0
Draw-PlotBox $g $px1 $py1 $pw1 $ph1 "A. Stacked Execution Scope Breakdown (ms)"
$maxTot = 82.0
for ($i = 0; $i -le 8; $i++) {
    $val = 10.0 * $i
    $yy = $py1 + $ph1 - ($val / $maxTot) * ($ph1 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px1, $yy, ($px1 + $pw1), $yy)
    Draw-RightString $g ("{0:F0} ms" -f $val) $FontTick $BrushMuted ($px1 - 8) $yy
}
$g.DrawLine($PenAxis, $px1, ($py1 + $ph1), ($px1 + $pw1), ($py1 + $ph1))
$g.DrawLine($PenAxis, $px1, $py1, $px1, ($py1 + $ph1))
Draw-RotatedYLabel $g "End-to-End Time Breakdown (ms)" ($px1 - 68) ($py1 + $ph1 / 2.0)

$Cases = @(
    @{ Mode = "phase_seq_init"; P = 1;  Lbl = "SeqInit`nP=1" },
    @{ Mode = "phase_seq_init"; P = 8;  Lbl = "SeqInit`nP=8" },
    @{ Mode = "phase_seq_init"; P = 22; Lbl = "SeqInit`nP=22" },
    @{ Mode = "phase_par_init"; P = 1;  Lbl = "ParInit`nP=1" },
    @{ Mode = "phase_par_init"; P = 8;  Lbl = "ParInit`nP=8" },
    @{ Mode = "phase_par_init"; P = 22; Lbl = "ParInit`nP=22" },
    @{ Mode = "phase_disk_io";  P = 1;  Lbl = "DiskIO`nP=1" },
    @{ Mode = "phase_disk_io";  P = 8;  Lbl = "DiskIO`nP=8" },
    @{ Mode = "phase_disk_io";  P = 22; Lbl = "DiskIO`nP=22" }
)

$brInit = New-Object System.Drawing.SolidBrush((Get-Color "#3B82F6"))
$brIO   = New-Object System.Drawing.SolidBrush((Get-Color "#F59E0B"))
$brComp = New-Object System.Drawing.SolidBrush((Get-Color "#10B981"))

for ($ci = 0; $ci -lt $Cases.Count; $ci++) {
    $cs = $Cases[$ci]
    $row = $Phases | Where-Object { $_.n -eq "10000000" -and $_.mode -eq $cs.Mode -and [int]$_.threads -eq $cs.P } | Select-Object -First 1
    if ($row) {
        $tInit = [double]$row.alloc_median_ms + [double]$row.init_median_ms
        $tIO   = [double]$row.io_median_ms
        $tComp = [double]$row.compute_median_ms

        $bx = $px1 + 25.0 + $ci * 68.0
        $bw = 44.0
        $curY = $py1 + $ph1 - 1.0

        $hInit = ($tInit / $maxTot) * ($ph1 - 25.0)
        if ($hInit -gt 0.5) {
            $g.FillRectangle($brInit, $bx, ($curY - $hInit), $bw, $hInit)
            $curY -= $hInit
        }
        $hIO = ($tIO / $maxTot) * ($ph1 - 25.0)
        if ($hIO -gt 0.5) {
            $g.FillRectangle($brIO, $bx, ($curY - $hIO), $bw, $hIO)
            $curY -= $hIO
        }
        $hComp = ($tComp / $maxTot) * ($ph1 - 25.0)
        if ($hComp -gt 0.5) {
            $g.FillRectangle($brComp, $bx, ($curY - $hComp), $bw, $hComp)
            $curY -= $hComp
        }
        Draw-CenteredString $g $cs.Lbl $FontSmall $BrushText ($bx + $bw / 2.0) ($py1 + $ph1 + 6)
    }
}

# Right Panel: Total End-to-End Speedup Across P = 1..22 for the 3 Scenarios
$px2 = 870.0; $py2 = 150.0; $pw2 = 640.0; $ph2 = 590.0
Draw-PlotBox $g $px2 $py2 $pw2 $ph2 "B. End-to-End Total Speedup (S_total = T_total(1) / T_total(P))"
$maxSt = 3.2
for ($i = 0; $i -le 6; $i++) {
    $val = 0.5 * $i
    $yy = $py2 + $ph2 - ($val / $maxSt) * ($ph2 - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px2, $yy, ($px2 + $pw2), $yy)
    Draw-RightString $g ("{0:F1}x" -f $val) $FontTick $BrushMuted ($px2 - 8) $yy
}
$g.DrawLine($PenAxis, $px2, ($py2 + $ph2), ($px2 + $pw2), ($py2 + $ph2))
$g.DrawLine($PenAxis, $px2, $py2, $px2, ($py2 + $ph2))

for ($pi = 0; $pi -lt $PhaseTicks.Count; $pi++) {
    $tp = $PhaseTicks[$pi]
    $xx = $px2 + 40.0 + ($pi / [double]($PhaseTicks.Count - 1)) * ($pw2 - 80.0)
    $g.DrawLine($PenGrid, $xx, $py2, $xx, ($py2 + $ph2))
    Draw-CenteredString $g "$tp" $FontTick $BrushText $xx ($py2 + $ph2 + 8)
}
Draw-CenteredString $g "Number of OpenMP Threads (P)" $FontAxis $BrushText ($px2 + $pw2 / 2.0) ($py2 + $ph2 + 36)
Draw-RotatedYLabel $g "Total End-to-End Speedup (x)" ($px2 - 64) ($py2 + $ph2 / 2.0)

$PhaseModes = @(
    @{ Mode = "phase_par_init"; Label = "Total Speedup (Parallel First-Touch Init + Compute)"; Color = "#16A34A" },
    @{ Mode = "phase_seq_init"; Label = "Total Speedup (Sequential Init -> Amdahl Wall 1.17x)"; Color = "#2563EB" },
    @{ Mode = "phase_disk_io";  Label = "Total Speedup (Disk Binary I/O -> Amdahl Wall 1.06x)"; Color = "#DC2626" }
)
foreach ($pm in $PhaseModes) {
    $rows = $Phases | Where-Object { $_.n -eq "10000000" -and $_.mode -eq $pm.Mode } | Sort-Object { [int]$_.threads }
    $col = Get-Color $pm.Color
    $pen = New-Object System.Drawing.Pen($col, 2.8)
    $br  = New-Object System.Drawing.SolidBrush($col)
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($r in $rows) {
        $pi = [Array]::IndexOf($PhaseTicks, [int]$r.threads)
        $xx = $px2 + 40.0 + ($pi / [double]($PhaseTicks.Count - 1)) * ($pw2 - 80.0)
        $st = [double]$r.speedup_total
        $yy = $py2 + $ph2 - ($st / $maxSt) * ($ph2 - 25.0) - 5.0
        $pts.Add((New-Object System.Drawing.PointF($xx, $yy)))
    }
    if ($pts.Count -ge 2) { $g.DrawLines($pen, $pts.ToArray()) }
    foreach ($pt in $pts) { $g.FillEllipse($br, ($pt.X - 5), ($pt.Y - 5), 10, 10) }
}

# Legends
$g.FillRectangle($brInit, 110, 815, 20, 14); $g.DrawString("Alloc + Init Scope", $FontSmall, $BrushText, 136, 814)
$g.FillRectangle($brIO,   290, 815, 20, 14); $g.DrawString("File I/O Scope", $FontSmall, $BrushText, 316, 814)
$g.FillRectangle($brComp, 450, 815, 20, 14); $g.DrawString("Pure Compute Scope", $FontSmall, $BrushText, 476, 814)

$legY = 798.0
foreach ($pm in $PhaseModes) {
    $col = Get-Color $pm.Color
    $pL = New-Object System.Drawing.Pen($col, 3.0)
    $g.DrawLine($pL, 870, ($legY + 8), 900, ($legY + 8))
    $g.DrawString($pm.Label, $FontSmall, $BrushText, 908, $legY)
    $legY += 22.0
}
$c6.Bmp.Save((Join-Path $ChartsDir "fig6_phase_breakdown_amdahl.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c6.Bmp.Dispose()
Write-Host "[OK] Saved fig6_phase_breakdown_amdahl.png"

# ==============================================================================
# FIGURE 7: Compiler Optimization Flag Comparison (-O0 vs -O2 vs -O3 -march=native, N=10^7)
# ==============================================================================
$c7 = New-Canvas 1600 820
$g = $c7.G
Draw-Header $g "Effect of Compiler Optimization Flags (-O0 vs. -O2 vs. -O3 -march=native)" `
               "Dataset N = 10,000,000 (152.6 MiB) | Kernel: omp_simd_static & seq_baseline | GCC 16.2.0 OpenMP 5.2"

$px = 120.0; $py = 150.0; $pw = 1380.0; $ph = 540.0
Draw-PlotBox $g $px $py $pw $ph "Median Compute Time (ms) Across Compiler Optimization Levels"
$maxF = 26.0
for ($i = 0; $i -le 5; $i++) {
    $val = 5.0 * $i
    $yy = $py + $ph - ($val / $maxF) * ($ph - 25.0) - 5.0
    $g.DrawLine($PenGrid, $px, $yy, ($px + $pw), $yy)
    Draw-RightString $g ("{0:F0} ms" -f $val) $FontTick $BrushMuted ($px - 8) $yy
}
$g.DrawLine($PenAxis, $px, ($py + $ph), ($px + $pw), ($py + $ph))
$g.DrawLine($PenAxis, $px, $py, $px, ($py + $ph))
Draw-RotatedYLabel $g "Median Compute Time (ms) - Lower is Better" ($px - 68) ($py + $ph / 2.0)

$FlagGroups = @(
    @{ Kernel = "seq_baseline";    P = 1;  Lbl = "seq_baseline (P=1)" },
    @{ Kernel = "omp_simd_static"; P = 1;  Lbl = "omp_simd (P=1)" },
    @{ Kernel = "omp_simd_static"; P = 6;  Lbl = "omp_simd (P=6)" },
    @{ Kernel = "omp_simd_static"; P = 12; Lbl = "omp_simd (P=12)" },
    @{ Kernel = "omp_simd_static"; P = 16; Lbl = "omp_simd (P=16)" },
    @{ Kernel = "omp_simd_static"; P = 22; Lbl = "omp_simd (P=22)" }
)
$FlagTags = @(
    @{ Tag = "O0";        Label = "-O0 -fopenmp (No Vectorization)";         Color = "#94A3B8" },
    @{ Tag = "O2";        Label = "-O2 -fopenmp (Standard Optimization)";    Color = "#2563EB" },
    @{ Tag = "O3_native"; Label = "-O3 -march=native -fopenmp (AVX2 + FMA)"; Color = "#16A34A" }
)

$grpW = 150.0; $bW = $grpW / 3.0
for ($gi = 0; $gi -lt $FlagGroups.Count; $gi++) {
    $fg = $FlagGroups[$gi]
    $cx = $px + 130.0 + $gi * (($pw - 260.0) / ($FlagGroups.Count - 1))
    Draw-CenteredString $g $fg.Lbl $FontTick $BrushText $cx ($py + $ph + 12)

    for ($ti = 0; $ti -lt $FlagTags.Count; $ti++) {
        $ft = $FlagTags[$ti]
        $row = $Flags | Where-Object { $_.tag -eq $ft.Tag -and $_.kernel -eq $fg.Kernel -and [int]$_.threads -eq $fg.P } | Select-Object -First 1
        if ($row) {
            $v = [double]$row.compute_median_ms
            $bh = ($v / $maxF) * ($ph - 25.0)
            $bx = $cx - ($grpW / 2.0) + $ti * $bW
            $by = $py + $ph - $bh - 1.0
            $br = New-Object System.Drawing.SolidBrush((Get-Color $ft.Color))
            $g.FillRectangle($br, $bx, $by, ($bW - 5.0), $bh)
            Draw-CenteredString $g ("{0:F1}" -f $v) $FontSmall $BrushText ($bx + ($bW - 5.0)/2.0) ($by - 18)
        }
    }
}

$legX = 210.0; $legY = 755.0
foreach ($ft in $FlagTags) {
    $bL = New-Object System.Drawing.SolidBrush((Get-Color $ft.Color))
    $g.FillRectangle($bL, $legX, ($legY + 3), 24, 15)
    $g.DrawString($ft.Label, $FontLegend, $BrushText, ($legX + 32), $legY)
    $legX += 410
}
$c7.Bmp.Save((Join-Path $ChartsDir "fig7_compiler_flags.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $c7.Bmp.Dispose()
Write-Host "[OK] Saved fig7_compiler_flags.png"
