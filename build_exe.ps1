Param(
    [string]$AppName = "FluentFileOrganizer"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "==> Installing dependencies..."
python -m pip install --upgrade pip
python -m pip install -r "$Root\requirements.txt"

Write-Host "==> Cleaning old build artifacts..."
if (Test-Path "$Root\build") { Remove-Item "$Root\build" -Recurse -Force }
if (Test-Path "$Root\dist") { Remove-Item "$Root\dist" -Recurse -Force }
if (Test-Path "$Root\$AppName.spec") { Remove-Item "$Root\$AppName.spec" -Force }

Write-Host "==> Building EXE with PyInstaller..."
python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onefile `
    --name $AppName `
    "$Root\app\main.py"

Write-Host ""
Write-Host "Build done: $Root\dist\$AppName.exe"
