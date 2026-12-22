# Build Chashm.exe for Windows with PyInstaller.
# Usage (from anywhere):  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Push-Location $Root
try {
    python -m pip install --upgrade pip
    python -m pip install -r packaging\windows\requirements-build.txt
    python -m PyInstaller --noconfirm --clean packaging\windows\chashm.spec
} finally {
    Pop-Location
}

Write-Host ""
Write-Host "Built: $Root\dist\Chashm.exe"
Write-Host "Copy it anywhere and run it; no Python installation is needed."
