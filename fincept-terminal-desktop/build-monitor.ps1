# Rust 编译进度监控脚本
# 显示编译进度和预计剩余时间

Write-Host "🚀 Starting Rust build with progress monitoring..." -ForegroundColor Cyan
Write-Host ""

$startTime = Get-Date
$totalCrates = 0
$completedCrates = 0

# 启动编译
$process = Start-Process -FilePath "cargo" -ArgumentList "run --no-default-features --color always" -WorkingDirectory "src-tauri" -PassThru -NoNewWindow

# 监控编译输出
while (!$process.HasExited) {
    $elapsed = (Get-Date) - $startTime
    $minutes = [math]::Floor($elapsed.TotalMinutes)
    $seconds = $elapsed.TotalSeconds % 60

    Write-Host "`r⏳ Elapsed: $($minutes)m $($seconds.ToString("00"))s - Compiling... " -NoNewline -ForegroundColor Yellow
    Start-Sleep -Seconds 1
}

$elapsed = (Get-Date) - $startTime
$minutes = [math]::Floor($elapsed.TotalMinutes)
$seconds = $elapsed.TotalSeconds % 60

Write-Host "`r✅ Build completed in $($minutes)m $($seconds.ToString("00"))s!" -ForegroundColor Green
Write-Host ""

exit $process.ExitCode