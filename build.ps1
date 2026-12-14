# 打包成 exe（可选）
# 用法：powershell -ExecutionPolicy Bypass -File .\build.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "检查 PyInstaller..." -ForegroundColor Cyan
python -m pip show pyinstaller > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "正在安装 PyInstaller..." -ForegroundColor Yellow
    python -m pip install pyinstaller
}

Write-Host "开始打包..." -ForegroundColor Cyan
python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name "BranchCraft" `
    --exclude-module tkinter `
    --exclude-module PyQt5.QtWebEngineWidgets `
    --exclude-module PyQt5.QtQml `
    run.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "打包完成：dist\BranchCraft\BranchCraft.exe" -ForegroundColor Green
} else {
    Write-Host "打包失败" -ForegroundColor Red
    exit 1
}