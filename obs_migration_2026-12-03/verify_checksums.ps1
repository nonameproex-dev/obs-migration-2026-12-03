# 패키지 무결성 검사 스크립트
# ---------------------------------------------------------------------------
# 사용법:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_checksums.ps1
#
# checksums.txt에 기록된 SHA-256과 실제 파일을 비교합니다.
# ---------------------------------------------------------------------------

[CmdletBinding()]
param(
    [string]$Root = ""
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($Root)) { $Root = $PSScriptRoot }

$checksumFile = Join-Path $Root "checksums.txt"
if (-not (Test-Path -LiteralPath $checksumFile)) {
    Write-Host "[ERROR] checksums.txt를 찾지 못했습니다: $checksumFile" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "패키지 무결성 검사: $Root" -ForegroundColor Cyan
Write-Host ""

$okCount = 0
$badCount = 0
$missingCount = 0
$lineNumber = 0

foreach ($line in Get-Content -LiteralPath $checksumFile -Encoding UTF8) {
    $lineNumber++
    $line = $line.TrimEnd("`r")
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') {
        Write-Host "  [BAD] $lineNumber 번째 줄 형식 오류: $line" -ForegroundColor Red
        $badCount++
        continue
    }
    $expected = $matches[1].ToLowerInvariant()
    $relative = $matches[2]
    $path = Join-Path $Root $relative
    if (-not (Test-Path -LiteralPath $path)) {
        Write-Host "  [MISSING] $relative" -ForegroundColor Red
        $missingCount++
        continue
    }
    try {
        $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    } catch {
        Write-Host "  [ERROR] $relative - $($_.Exception.Message)" -ForegroundColor Red
        $badCount++
        continue
    }
    if ($actual -ne $expected) {
        Write-Host "  [MISMATCH] $relative" -ForegroundColor Red
        Write-Host "            expected: $expected" -ForegroundColor DarkGray
        Write-Host "            actual  : $actual" -ForegroundColor DarkGray
        $badCount++
    } else {
        $okCount++
    }
}

Write-Host ""
Write-Host "정상: $okCount / 불일치: $badCount / 누락: $missingCount" -ForegroundColor White
if (($badCount + $missingCount) -gt 0) {
    Write-Host "검사 실패. 파일이 손상되었거나 빠졌습니다." -ForegroundColor Red
    exit 1
}
Write-Host "모든 파일이 정상입니다." -ForegroundColor Green
exit 0
