# CyberWatch Windows Service Startup Script
# Starts Flask REST API and React Vite Frontend

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CyberWatch Services Startup (Windows)  " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 1. Start Flask API in background
Write-Host "`n[1/2] Starting CyberWatch Flask REST API on http://localhost:5000..." -ForegroundColor Green
$pyExec = if (Test-Path ".\venv311\Scripts\python.exe") { ".\venv311\Scripts\python.exe" } else { "python" }
$env:PYTHONPATH = "src;."
Start-Process -FilePath $pyExec -ArgumentList "-m", "cyberwatch.api.app", "--host", "127.0.0.1", "--port", "5000" -WindowStyle Normal

# 2. Start React Frontend
Write-Host "`n[2/2] Starting React + Vite Frontend on http://localhost:5173..." -ForegroundColor Green
Set-Location -Path "frontend"
Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm run dev" -WindowStyle Normal
Set-Location -Path ".."

Write-Host "`nServices launched successfully!" -ForegroundColor Cyan
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor White
Write-Host "  REST API: http://localhost:5000/api/health" -ForegroundColor White
Write-Host "`nTo stop services, run: .\scripts\stop_services.ps1" -ForegroundColor Yellow
