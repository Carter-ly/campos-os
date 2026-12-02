# 打包部署文件（在 Windows 本机执行）
# 用法：.\deploy\package.ps1              只打包代码和前端构建产物
#       .\deploy\package.ps1 -IncludeData  连同本地数据库一起打包（首次迁移用）
param([switch]$IncludeData)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$output = Join-Path $root "campus-os-deploy.tar.gz"

if (-not (Test-Path (Join-Path $root "frontend\dist\index.html"))) {
    throw "缺少前端构建产物，请先在 frontend 目录执行 npm run build"
}

$items = @("backend", "frontend/dist", "requirements.txt", "deploy/deploy.sh", "deploy/campus-os.service")
if ($IncludeData) {
    if (-not (Test-Path (Join-Path $root "data\campus.sqlite3"))) { throw "缺少 data/campus.sqlite3" }
    $items += "data/campus.sqlite3"
}

if (Test-Path $output) { Remove-Item $output }

tar -czf $output -C $root --exclude "__pycache__" @items
if ($LASTEXITCODE -ne 0) { throw "打包失败" }

$size = [math]::Round((Get-Item $output).Length / 1MB, 2)
Write-Host "已生成 $output（$size MB）"
Write-Host "上传示例： scp `"$output`" 用户名@服务器IP:/tmp/"
