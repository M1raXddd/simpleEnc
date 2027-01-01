# build_release.ps1 — Скрипт збірки simpleEnc для GitHub релізу
# Використання: .\build_release.ps1 -Version 0.0.3

param(
    [string]$Version = "0.0.3",
    [string]$ManifestUrl = "https://github.com/M1raXddd/simpleEnc/releases/download/v$Version/simpleEnc.exe"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$DistPath = Join-Path $ProjectRoot "dist"
$ReleasePath = Join-Path $ProjectRoot "release"
$ManifestPath = Join-Path $ProjectRoot "update_manifest.json"
$ExeName = "simpleEnc.exe"
$HashName = ".simpleEnc.hash"

Write-Host "=== simpleEnc Release Build v$Version ===" -ForegroundColor Cyan

# 1. Очищення старих артефактів
Write-Host "Очищення старих артефактів..." -ForegroundColor Yellow
if (Test-Path $DistPath) { Remove-Item $DistPath -Recurse -Force }
if (Test-Path $ReleasePath) { Remove-Item $ReleasePath -Recurse -Force }
New-Item -ItemType Directory -Path $ReleasePath | Out-Null

# 2. Збірка через PyInstaller
Write-Host "Збірка через PyInstaller..." -ForegroundColor Yellow
& pyinstaller simpleEnc.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) {
    Write-Host "Помилка PyInstaller!" -ForegroundColor Red
    exit 1
}

# 3. Перевірка наявності .exe
$ExePath = Join-Path $DistPath $ExeName
if (-not (Test-Path $ExePath)) {
    Write-Host "Не знайдено $ExeName у dist/" -ForegroundColor Red
    exit 1
}

# 4. Обчислення SHA-256 хешу перших 64 KB (для anti-tamper)
Write-Host "Обчислення SHA-256 хешу..." -ForegroundColor Yellow
$sha = [System.Security.Cryptography.SHA256]::Create()
$stream = [System.IO.File]::OpenRead($ExePath)
$buffer = New-Object byte[] 65536
$read = $stream.Read($buffer, 0, 65536)
$stream.Close()
$hashBytes = $sha.ComputeHash($buffer, 0, $read)
$hashHex = ($hashBytes | ForEach-Object { $_.ToString("x2") }) -join ""

$HashPath = Join-Path $DistPath $HashName
Set-Content -Path $HashPath -Value $hashHex -Encoding UTF8
Write-Host "Хеш: $hashHex" -ForegroundColor Green

# 5. Копіювання .exe та .hash у release/
$ReleaseExe = Join-Path $ReleasePath $ExeName
$ReleaseHash = Join-Path $ReleasePath $HashName
Copy-Item $ExePath $ReleaseExe -Force
Copy-Item $HashPath $ReleaseHash -Force

# 6. Оновлення update_manifest.json
Write-Host "Оновлення update_manifest.json..." -ForegroundColor Yellow
$manifest = @{
    version = $Version
    url = $ManifestUrl
    sha256 = $hashHex
    notes = "simpleEnc v$Version — Release. Див. примітки до релізу на GitHub."
} | ConvertTo-Json -Depth 3
Set-Content -Path $ManifestPath -Value $manifest -Encoding UTF8

# 7. Копіювання маніфесту у release/
$ReleaseManifest = Join-Path $ReleasePath "update_manifest.json"
Copy-Item $ManifestPath $ReleaseManifest -Force

Write-Host "=== Збірка завершена! ===" -ForegroundColor Cyan
Write-Host "EXE: $ReleaseExe" -ForegroundColor Green
Write-Host "Hash: $ReleaseHash" -ForegroundColor Green
Write-Host "Manifest: $ReleaseManifest" -ForegroundColor Green
Write-Host "" -ForegroundColor Cyan
Write-Host "Наступні кроки для GitHub:" -ForegroundColor Yellow
Write-Host "1. Завантажте simpleEnc.exe та .simpleEnc.hash у GitHub Releases (тег v$Version)"
Write-Host "2. Оновіть update_manifest.json у репозиторії з правильним SHA-256"
Write-Host "3. Оновіть URL у update_manifest.json якщо потрібно"
