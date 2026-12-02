# OBS 33.0.3 마이그레이션 복원 스크립트
# ---------------------------------------------------------------------------
# 사용법 (OBS를 완전히 종료한 뒤 실행):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\restore_obs.ps1
#
# 옵션:
#   -PackageRoot <경로>   패키지 루트 (기본: 이 스크립트가 있는 폴더)
#   -TargetObsDir <경로>  OBS 설정 폴더 (기본: %APPDATA%\obs-studio)
#   -AssetsDir <경로>     장면 자산을 복사할 폴더
#                         (기본: %USERPROFILE%\Downloads\OBS_Migration_Assets)
#   -SkipPlugin           win-spout 플러그인 복사를 건너뜀
#   -SkipProcessCheck     OBS 실행 여부 검사를 건너뜀 (테스트 전용)
#
# 이 스크립트가 하는 일:
#   1. OBS가 실행 중인지 확인
#   2. 기존 %APPDATA%\obs-studio 폴더를 날짜별로 백업
#   3. config\obs-studio 설정을 새 PC의 OBS 설정 폴더로 복사
#   4. assets 폴더의 장면 자산을 -AssetsDir 로 복사
#   5. 장면 JSON과 basic.ini의 C:\Users\a 경로를 새 PC 경로로 재작성
#   6. 모든 장면 JSON이 올바른 JSON인지 검증
#   7. 관리자 권한이 있으면 win-spout 플러그인을 PROGRAMDATA에 복사
# ---------------------------------------------------------------------------

[CmdletBinding()]
param(
    [string]$PackageRoot = "",
    [string]$TargetObsDir = "",
    [string]$AssetsDir = "",
    [switch]$SkipPlugin,
    [switch]$SkipProcessCheck
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($PackageRoot)) { $PackageRoot = $PSScriptRoot }
if ([string]::IsNullOrWhiteSpace($TargetObsDir)) { $TargetObsDir = Join-Path $env:APPDATA "obs-studio" }
if ([string]::IsNullOrWhiteSpace($AssetsDir)) { $AssetsDir = Join-Path $env:USERPROFILE "Downloads\OBS_Migration_Assets" }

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
function Replace-TextInsensitive([string]$Text, [string]$Old, [string]$New) {
    # 리터럴 치환. 경로에 $ 문자가 들어가도 안전하도록 보정한다.
    $replacement = $New.Replace('$', '$$')
    return [regex]::Replace(
        $Text,
        [regex]::Escape($Old),
        $replacement,
        [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
    )
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor White
Write-Host " OBS 33.0.3 마이그레이션 복원" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor White
Write-Host " 패키지 : $PackageRoot"
Write-Host " OBS 설정: $TargetObsDir"
Write-Host " 자산    : $AssetsDir"

$configSrc = Join-Path $PackageRoot "config\obs-studio"
$assetsSrc = Join-Path $PackageRoot "assets"
$activeScene = Join-Path $configSrc "basic\scenes\NONAME_햄스터_V3.json"

Write-Step "패키지 구성 확인"
foreach ($required in @($configSrc, $assetsSrc, $activeScene)) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "패키지 구성이 올바르지 않습니다. 없음: $required"
    }
}
Write-Ok "config, assets, 활성 장면 컬렉션 확인"

if (-not $SkipProcessCheck) {
    Write-Step "OBS 실행 여부 확인"
    $obsProcesses = @(Get-Process -Name "obs64", "obs" -ErrorAction SilentlyContinue)
    if ($obsProcesses.Count -gt 0) {
        throw "OBS가 실행 중입니다. OBS를 완전히 종료한 뒤 다시 실행하세요."
    }
    Write-Ok "OBS가 실행 중이 아님"
} else {
    Write-Warn "OBS 실행 여부 검사를 건너뜀 (-SkipProcessCheck)"
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupDir = "$TargetObsDir.backup-$stamp"
$hadExistingTarget = Test-Path -LiteralPath $TargetObsDir
$pluginBackupDir = ""

try {
    Write-Step "기존 OBS 설정 백업"
    if ($hadExistingTarget) {
        Move-Item -LiteralPath $TargetObsDir -Destination $backupDir
        Write-Ok "백업 완료: $backupDir"
    } else {
        Write-Ok "기존 설정 폴더가 없어 백업을 건너뜀"
    }
    New-Item -ItemType Directory -Force -Path $TargetObsDir | Out-Null

    Write-Step "OBS 설정 복사"
    Get-ChildItem -LiteralPath $configSrc -Force | Copy-Item -Destination $TargetObsDir -Recurse -Force
    Write-Ok "config\obs-studio -> $TargetObsDir"

    Write-Step "장면 자산 복사"
    New-Item -ItemType Directory -Force -Path $AssetsDir | Out-Null
    Get-ChildItem -LiteralPath $assetsSrc -File | Copy-Item -Destination $AssetsDir -Force
    Write-Ok "assets -> $AssetsDir"

    Write-Step "장면 JSON 경로 재작성"
    $assetsForward = $AssetsDir.Replace('\', '/')
    $profileForward = $env:USERPROFILE.Replace('\', '/')
    $sceneDir = Join-Path $TargetObsDir "basic\scenes"
    $jsonFiles = @()
    $jsonFiles += @(Get-ChildItem -LiteralPath $sceneDir -Filter "*.json" -File -ErrorAction SilentlyContinue)
    $jsonFiles += @(Get-ChildItem -LiteralPath $sceneDir -Filter "*.json.bak" -File -ErrorAction SilentlyContinue)
    if ($jsonFiles.Count -eq 0) {
        throw "장면 JSON 파일을 찾지 못했습니다: $sceneDir"
    }
    $downloadsPrefix = "$profileForward/Downloads"
    foreach ($file in $jsonFiles) {
        $raw = [System.IO.File]::ReadAllText($file.FullName, [System.Text.Encoding]::UTF8)
        # 먼저 C:/Users/a 전체를 새 프로필로 바꾼 뒤, Downloads만 자산 폴더로 바꾼다.
        # (새 프로필 경로가 우연히 C:/Users/a 아래에 있어도 중복 치환되지 않음)
        $new = Replace-TextInsensitive $raw "C:/Users/a" $profileForward
        $new = Replace-TextInsensitive $new $downloadsPrefix $assetsForward
        if ($new -ne $raw) {
            [System.IO.File]::WriteAllText($file.FullName, $new, (New-Object System.Text.UTF8Encoding($false)))
        }
        try {
            $null = $new | ConvertFrom-Json
        } catch {
            throw "JSON 검증 실패: $($file.Name) - $($_.Exception.Message)"
        }
        Write-Ok "$($file.Name) 경로 재작성 및 JSON 검증"
    }

    Write-Step "basic.ini 경로 재작성"
    $iniPath = Join-Path $TargetObsDir "basic\profiles\제목_없음\basic.ini"
    if (Test-Path -LiteralPath $iniPath) {
        $videosPath = Join-Path $env:USERPROFILE "Videos"
        $videosEscaped = $videosPath.Replace('\', '\\')
        $profileEscaped = $env:USERPROFILE.Replace('\', '\\')
        $rawIni = [System.IO.File]::ReadAllText($iniPath, [System.Text.Encoding]::UTF8)
        # C:\Users\a 전체를 새 프로필로 먼저 바꾼 뒤, Videos만 새 Videos 경로로 바꾼다.
        $newIni = $rawIni.Replace('C:\\Users\\a\\', $profileEscaped + '\\')
        $videosPrefix = $profileEscaped + '\\Videos'
        $newIni = $newIni.Replace($videosPrefix, $videosEscaped)
        if ($newIni -ne $rawIni) {
            [System.IO.File]::WriteAllText($iniPath, $newIni, (New-Object System.Text.UTF8Encoding($false)))
        }
        Write-Ok "녹화/방송 파일 경로 -> $videosPath"
    } else {
        Write-Warn "basic.ini를 찾지 못해 경로 재작성을 건너뜀: $iniPath"
    }

    if (-not $SkipPlugin) {
        Write-Step "win-spout 플러그인 복사"
        $pluginSrc = Join-Path $PackageRoot "plugins\win-spout"
        $pluginDst = Join-Path $env:PROGRAMDATA "obs-studio\plugins\win-spout"
        if (Test-Path -LiteralPath $pluginSrc) {
            $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
                [Security.Principal.WindowsBuiltInRole]::Administrator
            )
            if ($isAdmin) {
                if (Test-Path -LiteralPath $pluginDst) {
                    $pluginBackupDir = "$pluginDst.backup-$stamp"
                    Move-Item -LiteralPath $pluginDst -Destination $pluginBackupDir
                    Write-Ok "기존 win-spout 백업: $pluginBackupDir"
                }
                New-Item -ItemType Directory -Force -Path (Split-Path -Parent $pluginDst) | Out-Null
                Copy-Item -LiteralPath $pluginSrc -Destination $pluginDst -Recurse -Force
                Write-Ok "win-spout -> $pluginDst"
            } else {
                Write-Warn "관리자 권한이 없어 win-spout을 복사하지 못했습니다."
                Write-Host "        관리자 PowerShell에서 이 스크립트를 다시 실행하거나," -ForegroundColor Yellow
                Write-Host "        다음 폴더를 직접 복사하세요:" -ForegroundColor Yellow
                Write-Host "        $pluginSrc" -ForegroundColor Yellow
                Write-Host "        -> $pluginDst" -ForegroundColor Yellow
            }
        } else {
            Write-Warn "패키지에 plugins\win-spout 폴더가 없습니다."
        }
    } else {
        Write-Warn "win-spout 플러그인 복사를 건너뜀 (-SkipPlugin)"
    }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " 복원 완료" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " OBS 설정 : $TargetObsDir"
    if ($hadExistingTarget) { Write-Host " 이전 설정 백업: $backupDir" }
    Write-Host " 장면 자산: $AssetsDir"
    if ($pluginBackupDir -ne "") { Write-Host " win-spout 백업: $pluginBackupDir" }
    Write-Host ""
    Write-Host " 다음 단계:" -ForegroundColor White
    Write-Host "  1. OBS 33.0.3을 실행하고 프로파일 '제목 없음', 장면 컬렉션 'NONAME 햄스터 V3' 확인"
    Write-Host "  2. ZEPETO LIVE 설치/로그인 후 방송 시작 -> Spout2 송출 5개 확인"
    Write-Host "  3. 오버레이 앱 실행 (new-chat\outputs\ZepetoChatBubble\실행.vbs)"
    Write-Host "  4. Roblox 실행 후 '게임' 장면의 '윈도우 캡쳐'에서 Roblox 창 다시 선택"
    Write-Host "  5. ZEPETO LIVE에서 새 스트림 키를 발급해 OBS 방송 설정에 입력"
    Write-Host "  6. 오디오 장치, 녹화 폴더, 해상도(720x1280/30fps) 확인"
    Write-Host ""
} catch {
    Write-Host ""
    Write-Host "[ERROR] 복원 중 오류가 발생했습니다." -ForegroundColor Red
    Write-Host "        $($_.Exception.Message)" -ForegroundColor Red
    if (Test-Path -LiteralPath $TargetObsDir) {
        Remove-Item -LiteralPath $TargetObsDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if ($hadExistingTarget -and (Test-Path -LiteralPath $backupDir)) {
        Move-Item -LiteralPath $backupDir -Destination $TargetObsDir -ErrorAction SilentlyContinue
        Write-Host "        기존 설정을 되돌렸습니다: $TargetObsDir" -ForegroundColor Yellow
    }
    throw
}
