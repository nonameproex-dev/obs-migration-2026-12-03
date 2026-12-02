# 오버레이 앱용 Python 가상환경 재생성 스크립트
# ---------------------------------------------------------------------------
# 이 스크립트는 new-chat\outputs\ZepetoChatBubble 폴더에 복사한 뒤 실행하세요.
# (패키지의 overlay_app\ZepetoChatBubble 내용을 그 위치에 덮어쓴 상태)
#
# 사용법:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_overlay_venv.ps1
#
# 옵션:
#   -RuntimeDir <경로>  work\zepeto 폴더 (기본: ..\..\work\zepeto)
#   -Python <경로>      사용할 Python 3.12 실행 파일
# ---------------------------------------------------------------------------

[CmdletBinding()]
param(
    [string]$RuntimeDir = "",
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$here = $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($RuntimeDir)) {
    $RuntimeDir = Join-Path (Split-Path -Parent (Split-Path -Parent $here)) "work\zepeto"
}

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "[STEP] $Message" -ForegroundColor Cyan
}
function Write-Ok([string]$Message) {
    Write-Host "  [OK] $Message" -ForegroundColor Green
}
function Write-Warn([string]$Message) {
    Write-Host "  [WARN] $Message" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor White
Write-Host " 오버레이 Python 가상환경 재생성" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor White
Write-Host " 앱 폴더 : $here"
Write-Host " 런타임  : $RuntimeDir"

$requirements = Join-Path $here "requirements-lock-v4.txt"
if (-not (Test-Path -LiteralPath $requirements)) {
    throw "requirements-lock-v4.txt를 찾지 못했습니다: $requirements"
}
if (-not (Test-Path -LiteralPath $RuntimeDir)) {
    throw "런타임 폴더를 찾지 못했습니다: $RuntimeDir`nnew-chat 폴더를 먼저 복사했는지 확인하세요."
}

Write-Step "Python 3.12 찾기"
$pythonExe = ""
if (-not [string]::IsNullOrWhiteSpace($Python)) {
    if (-not (Test-Path -LiteralPath $Python)) { throw "지정한 Python이 없습니다: $Python" }
    $pythonExe = $Python
} else {
    $candidates = @()
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCmd) {
        try {
            $out = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) {
                $candidates += (($out | Select-Object -First 1).Trim())
            }
        } catch { }
    }
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) { $candidates += $pythonCmd.Source }
    foreach ($candidate in $candidates) {
        try {
            $ver = & $candidate -c "import sys; print(str(sys.version_info[0])+'.'+str(sys.version_info[1]))" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver.Trim() -eq "3.12") {
                $pythonExe = $candidate
                break
            }
        } catch { }
    }
}
if ([string]::IsNullOrWhiteSpace($pythonExe)) {
    throw "Python 3.12를 찾지 못했습니다. python.org에서 Python 3.12.10 64-bit를 설치한 뒤 다시 실행하세요."
}
Write-Ok "Python: $pythonExe"

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$venv = Join-Path $RuntimeDir "venv"
$venvBackup = "$venv.backup-$stamp"
$hadVenv = Test-Path -LiteralPath $venv

try {
    Write-Step "기존 venv 백업"
    if ($hadVenv) {
        Move-Item -LiteralPath $venv -Destination $venvBackup
        Write-Ok "백업: $venvBackup"
    } else {
        Write-Ok "기존 venv 없음"
    }

    Write-Step "새 venv 생성"
    & $pythonExe -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "venv 생성에 실패했습니다. (exit $LASTEXITCODE)" }
    $venvPython = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $venvPython)) { throw "venv Python이 없습니다: $venvPython" }
    Write-Ok "생성: $venv"

    Write-Step "패키지 설치 (인터넷 필요)"
    Write-Host "  requirements-lock-v4.txt 설치 중... 시간이 걸릴 수 있습니다." -ForegroundColor Gray
    & $venvPython -m pip install --disable-pip-version-check -r $requirements
    if ($LASTEXITCODE -ne 0) { throw "pip install 실패 (exit $LASTEXITCODE)" }
    Write-Ok "패키지 설치 완료"

    Write-Step "설치 확인"
    & $venvPython -c "import PIL, numpy, onnxruntime, av; print('core imports ok')"
    if ($LASTEXITCODE -ne 0) { Write-Warn "일부 모듈 import 확인 실패 (앱 실행 후 확인 필요)" }
    & $venvPython -m pip check
    if ($LASTEXITCODE -ne 0) { Write-Warn "pip check 경고가 있습니다. 앱 실행을 확인하세요." }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " 완료" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " 이제 실행.vbs를 더블클릭하세요."
    Write-Host " 제어판: http://127.0.0.1:18766/control"
    Write-Host " OBS 오버레이: http://127.0.0.1:18766/overlay?client=obs&v=walk-r2"
    if ($hadVenv) { Write-Host " 이전 venv 백업: $venvBackup" }
} catch {
    Write-Host ""
    Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
    if (Test-Path -LiteralPath $venv) {
        Remove-Item -LiteralPath $venv -Recurse -Force -ErrorAction SilentlyContinue
    }
    if ($hadVenv -and (Test-Path -LiteralPath $venvBackup)) {
        Move-Item -LiteralPath $venvBackup -Destination $venv -ErrorAction SilentlyContinue
        Write-Host "기존 venv를 되돌렸습니다." -ForegroundColor Yellow
    }
    throw
}
