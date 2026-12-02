# campus-os 一键启动（Windows PowerShell）
# 用法：在本目录右键「使用 PowerShell 运行」，或命令行执行 .\start.ps1

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host ""
Write-Host "  Campus OS · 任务面板" -ForegroundColor Cyan
Write-Host "  ----------------------------------------"

# 显示本机局域网 IP（平板访问用）
Write-Host "  本机局域网地址（平板访问用）：" -ForegroundColor Yellow
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.IPAddress -notlike "127.*" -and $_.PrefixOrigin -ne "WellKnown" } |
  ForEach-Object { Write-Host ("    http://{0}:8000" -f $_.IPAddress) -ForegroundColor Green }
Write-Host "  本机访问： http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  ----------------------------------------"
Write-Host ""

python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
