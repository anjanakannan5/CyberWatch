# CyberWatch Windows Service Shutdown Script
Write-Host "Stopping CyberWatch processes..." -ForegroundColor Yellow

# Kill Python instances running cyberwatch.api.app
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*cyberwatch.api.app*" } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped CyberWatch API (PID $($_.ProcessId))" -ForegroundColor Green
}

# Kill Vite dev server
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*vite*" } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped Vite Dev Server (PID $($_.ProcessId))" -ForegroundColor Green
}

Write-Host "All CyberWatch services stopped." -ForegroundColor Cyan
