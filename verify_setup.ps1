# OBS 33.0.3 마이그레이션 결과 자동 검증
# ---------------------------------------------------------------------------
# 사용법:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1 -SkipRuntime
#
# 옵션:
#   -RepoRoot <경로>     저장소 루트 (기본: 이 스크립트가 있는 폴더)
#   -SkipRuntime         오버레이/Ollama HTTP 검사 생략 (앱이 꺼져 있을 때)
#   -SkipChecksums       패키지 체크섬 검사 생략 (빠른 확인)
#   -RequireStreamKey    스트림 키가 비어 있으면 FAIL 처리 (최종 확인용)
#
# 종료 코드: FAIL 개수 (0이면 성공)
# ---------------------------------------------------------------------------

[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [switch]$SkipRuntime,
    [switch]$SkipChecksums,
    [switch]$RequireStreamKey
)

$ErrorActionPreference = "Continue"

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    if ($PSScriptRoot) { $RepoRoot = $PSScriptRoot }
    else { $RepoRoot = (Get-Location).Path }
}

$PackageRoot = Join-Path $RepoRoot "obs_migration_2026-12-03"
$script:PassCount = 0
$script:FailCount = 0
$script:WarnCount = 0
$script:SkipCount = 0

function Write-Pass([string]$Name, [string]$Detail = "") {
    $script:PassCount++
    Write-Host ("  [PASS] {0}{1}" -f $Name, $(if ($Detail) { " — $Detail" } else { "" })) -ForegroundColor Green
}
function Write-Fail([string]$Name, [string]$Detail = "") {
    $script:FailCount++
    Write-Host ("  [FAIL] {0}{1}" -f $Name, $(if ($Detail) { " — $Detail" } else { "" })) -ForegroundColor Red
}
function Write-Warn([string]$Name, [string]$Detail = "") {
    $script:WarnCount++
    Write-Host ("  [WARN] {0}{1}" -f $Name, $(if ($Detail) { " — $Detail" } else { "" })) -ForegroundColor Yellow
}
function Write-Skip([string]$Name, [string]$Detail = "") {
    $script:SkipCount++
    Write-Host ("  [SKIP] {0}{1}" -f $Name, $(if ($Detail) { " — $Detail" } else { "" })) -ForegroundColor DarkGray
}

function Get-IniValue([string]$Path, [string]$Section, [string]$Key) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    $current = ""
    foreach ($line in Get-Content -LiteralPath $Path -Encoding utf8) {
        $trimmed = $line.Trim()
        if ($trimmed -match '^\[(.+)\]$') {
            $current = $matches[1]
            continue
        }
        if ($current -eq $Section -and $trimmed -match "^$([regex]::Escape($Key))=(.*)$") {
            return $matches[1].Trim()
        }
    }
    return $null
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor White
Write-Host " OBS 33.0.3 마이그레이션 검증" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor White
Write-Host " 저장소 : $RepoRoot"
Write-Host " 패키지 : $PackageRoot"
Write-Host ""

# ---------------------------------------------------------------------------
Write-Host "[1] 패키지 파일" -ForegroundColor Cyan
if (Test-Path -LiteralPath $PackageRoot) {
    $files = @(Get-ChildItem -LiteralPath $PackageRoot -Recurse -File -ErrorAction SilentlyContinue)
    if ($files.Count -eq 99) { Write-Pass "패키지 파일 수" "99개" }
    else { Write-Fail "패키지 파일 수" "기대 99, 실제 $($files.Count)" }
} else {
    Write-Fail "패키지 폴더" "없음: $PackageRoot"
}

if ($SkipChecksums) {
    Write-Skip "체크섬" "-SkipChecksums"
} elseif (Test-Path -LiteralPath (Join-Path $PackageRoot "verify_checksums.ps1")) {
    $verifyScript = Join-Path $PackageRoot "verify_checksums.ps1"
    $output = & powershell -NoProfile -ExecutionPolicy Bypass -File $verifyScript 2>&1
    $code = $LASTEXITCODE
    if ($code -eq 0) { Write-Pass "체크섬" "98/98 OK" }
    else { Write-Fail "체크섬" "verify_checksums.ps1 종료 코드 $code" }
} else {
    Write-Fail "체크섬 스크립트" "없음"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[2] OBS 설치" -ForegroundColor Cyan
$obsExe = $null
$obsCandidates = @(
    (Join-Path $env:ProgramFiles "obs-studio\bin\64bit\obs64.exe"),
    (Join-Path $env:ProgramFiles "obs-studio\bin\obs64.exe")
)
foreach ($candidate in $obsCandidates) {
    if (Test-Path -LiteralPath $candidate) { $obsExe = $candidate; break }
}
if (-not $obsExe) {
    $obsInstall = (Get-ItemProperty "HKLM:\SOFTWARE\OBS Studio" -ErrorAction SilentlyContinue).'(default)'
    if ($obsInstall) {
        foreach ($relative in @("bin\64bit\obs64.exe", "bin\obs64.exe")) {
            $candidate = Join-Path $obsInstall $relative
            if (Test-Path -LiteralPath $candidate) { $obsExe = $candidate; break }
        }
    }
}
if ($obsExe) {
    $obsVersion = (Get-Item -LiteralPath $obsExe).VersionInfo.ProductVersion
    if ($obsVersion -eq "33.0.3") { Write-Pass "OBS 버전" "33.0.3 ($obsExe)" }
    else { Write-Fail "OBS 버전" "기대 33.0.3, 실제 $obsVersion" }
} else {
    Write-Fail "OBS 실행 파일" "obs64.exe를 찾지 못했습니다"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[3] OBS 프로파일 / 장면 컬렉션" -ForegroundColor Cyan
$userIni = Join-Path $env:APPDATA "obs-studio\user.ini"
if (Test-Path -LiteralPath $userIni) {
    Write-Pass "user.ini" $userIni
    $profile = Get-IniValue $userIni "Basic" "Profile"
    $collection = Get-IniValue $userIni "Basic" "SceneCollection"
    if ($profile -eq "제목 없음") { Write-Pass "프로파일" $profile }
    else { Write-Fail "프로파일" "기대 '제목 없음', 실제 '$profile'" }
    if ($collection -eq "NONAME 햄스터 V3") { Write-Pass "장면 컬렉션" $collection }
    else { Write-Fail "장면 컬렉션" "기대 'NONAME 햄스터 V3', 실제 '$collection'" }
} else {
    Write-Fail "user.ini" "없음: $userIni"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[4] 장면 JSON" -ForegroundColor Cyan
$scenePath = Join-Path $env:APPDATA "obs-studio\basic\scenes\NONAME_햄스터_V3.json"
if (Test-Path -LiteralPath $scenePath) {
    try {
        $scene = Get-Content -LiteralPath $scenePath -Raw -Encoding utf8 | ConvertFrom-Json
        Write-Pass "JSON 파싱" "성공"

        if ($scene.current_scene -eq "게임") { Write-Pass "현재 장면" "게임" }
        else { Write-Fail "현재 장면" "기대 '게임', 실제 '$($scene.current_scene)'" }

        $sourceCount = @($scene.sources).Count
        if ($sourceCount -eq 15) { Write-Pass "소스 수" "15" }
        else { Write-Fail "소스 수" "기대 15, 실제 $sourceCount" }

        $sceneSources = @($scene.sources | Where-Object { $_.id -eq "scene" })
        if ($sceneSources.Count -eq 2) { Write-Pass "장면 수" "2" }
        else { Write-Fail "장면 수" "기대 2, 실제 $($sceneSources.Count)" }

        foreach ($expected in @(
            @{ Name = "메인"; Items = 11 },
            @{ Name = "게임"; Items = 3 }
        )) {
            $s = $sceneSources | Where-Object { $_.name -eq $expected.Name } | Select-Object -First 1
            if (-not $s) {
                Write-Fail "장면 '$($expected.Name)'" "없음"
            } else {
                $items = @($s.settings.items).Count
                if ($items -eq $expected.Items) { Write-Pass "장면 '$($expected.Name)' 아이템" "$items" }
                else { Write-Fail "장면 '$($expected.Name)' 아이템" "기대 $($expected.Items), 실제 $items" }
            }
        }

        $spoutCount = @($scene.sources | Where-Object { $_.id -eq "spout_capture" }).Count
        if ($spoutCount -eq 5) { Write-Pass "Spout 소스" "5" }
        else { Write-Fail "Spout 소스" "기대 5, 실제 $spoutCount" }

        $resolution = $scene.resolution
        if ($resolution.x -eq 720 -and $resolution.y -eq 1280) { Write-Pass "장면 해상도" "720x1280" }
        else { Write-Fail "장면 해상도" "실제 $($resolution.x)x$($resolution.y)" }

        if ($scene.current_transition -eq "서서히 사라지기" -and $scene.transition_duration -eq 300) {
            Write-Pass "전환" "서서히 사라지기 300ms"
        } else {
            Write-Fail "전환" "실제 '$($scene.current_transition)' $($scene.transition_duration)ms"
        }

        $browser = $scene.sources | Where-Object { $_.id -eq "browser_source" } | Select-Object -First 1
        if ($browser -and $browser.settings.url -eq "http://127.0.0.1:18766/overlay?client=obs&v=walk-r2") {
            Write-Pass "브라우저 소스 URL" $browser.settings.url
        } elseif ($browser) {
            Write-Fail "브라우저 소스 URL" "실제 $($browser.settings.url)"
        } else {
            Write-Fail "브라우저 소스" "없음"
        }

        $mediaPaths = @()
        foreach ($s in $scene.sources) {
            if ($s.settings.file) { $mediaPaths += $s.settings.file }
            if ($s.settings.local_file) { $mediaPaths += $s.settings.local_file }
        }
        $mediaPaths = @($mediaPaths | Select-Object -Unique)
        $missing = @($mediaPaths | Where-Object { -not (Test-Path -LiteralPath $_) })
        if ($mediaPaths.Count -ge 5 -and $missing.Count -eq 0) { Write-Pass "장면 미디어 경로" "$($mediaPaths.Count)개 모두 존재" }
        elseif ($missing.Count -gt 0) { Write-Fail "장면 미디어 경로" "없음: $($missing -join ', ')" }
        else { Write-Warn "장면 미디어 경로" "발견 $($mediaPaths.Count)개" }
    } catch {
        Write-Fail "JSON 파싱" $_.Exception.Message
    }
} else {
    Write-Fail "장면 JSON" "없음: $scenePath"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[5] OBS 영상 / 출력 설정" -ForegroundColor Cyan
$basicIni = Join-Path $env:APPDATA "obs-studio\basic\profiles\제목_없음\basic.ini"
if (Test-Path -LiteralPath $basicIni) {
    $expectations = @(
        @{ Section = "Video"; Key = "BaseCX"; Value = "720" },
        @{ Section = "Video"; Key = "BaseCY"; Value = "1280" },
        @{ Section = "Video"; Key = "OutputCX"; Value = "720" },
        @{ Section = "Video"; Key = "OutputCY"; Value = "1280" },
        @{ Section = "Video"; Key = "FPSCommon"; Value = "30" },
        @{ Section = "Video"; Key = "ScaleType"; Value = "bicubic" },
        @{ Section = "Video"; Key = "ColorFormat"; Value = "NV12" },
        @{ Section = "Video"; Key = "ColorSpace"; Value = "709" },
        @{ Section = "Video"; Key = "ColorRange"; Value = "Partial" },
        @{ Section = "SimpleOutput"; Key = "VBitrate"; Value = "2500" },
        @{ Section = "SimpleOutput"; Key = "ABitrate"; Value = "160" },
        @{ Section = "SimpleOutput"; Key = "StreamEncoder"; Value = "x264" },
        @{ Section = "SimpleOutput"; Key = "RecFormat2"; Value = "hybrid_mp4" }
    )
    foreach ($e in $expectations) {
        $actual = Get-IniValue $basicIni $e.Section $e.Key
        if ($actual -eq $e.Value) { Write-Pass "$($e.Section).$($e.Key)" $actual }
        else { Write-Fail "$($e.Section).$($e.Key)" "기대 '$($e.Value)', 실제 '$actual'" }
    }
} else {
    Write-Fail "basic.ini" "없음: $basicIni"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[6] 방송 서버 / 스트림 키" -ForegroundColor Cyan
$servicePath = Join-Path $env:APPDATA "obs-studio\basic\profiles\제목_없음\service.json"
if (Test-Path -LiteralPath $servicePath) {
    try {
        $service = Get-Content -LiteralPath $servicePath -Raw -Encoding utf8 | ConvertFrom-Json
        if ($service.type -eq "rtmp_custom") { Write-Pass "서비스 유형" "rtmp_custom" }
        else { Write-Fail "서비스 유형" "실제 '$($service.type)'" }
        if ($service.settings.server -eq "rtmp://tglc.zepeto.io/ZEPETO_LIVE/") { Write-Pass "서버" $service.settings.server }
        else { Write-Fail "서버" "실제 '$($service.settings.server)'" }
        if ([string]::IsNullOrEmpty($service.settings.key)) {
            if ($RequireStreamKey) { Write-Fail "스트림 키" "비어 있음 — ZEPETO LIVE에서 새 키 발급 필요" }
            else { Write-Warn "스트림 키" "비어 있음 — ZEPETO LIVE에서 새 키 발급 필요" }
        } else {
            Write-Pass "스트림 키" "설정됨 (값은 출력하지 않음)"
        }
    } catch {
        Write-Fail "service.json" $_.Exception.Message
    }
} else {
    Write-Fail "service.json" "없음: $servicePath"
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[7] 장면 자산" -ForegroundColor Cyan
$assetsDir = Join-Path $env:USERPROFILE "Downloads\OBS_Migration_Assets"
$expectedAssets = @(
    "be48fdd7-358f-434b-aa3b-0c0f9ebc76c4.png",
    "달빛 아래의 고요한 서재.png",
    "4f715888-61c6-45df-bd88-01604a9567e9.png",
    "hologram_transparent.webm",
    "stream_room_motion.mp4"
)
$missingAssets = @()
foreach ($name in $expectedAssets) {
    if (-not (Test-Path -LiteralPath (Join-Path $assetsDir $name))) { $missingAssets += $name }
}
if ($missingAssets.Count -eq 0) { Write-Pass "자산 5개" $assetsDir }
else { Write-Fail "자산" "없음: $($missingAssets -join ', ')" }

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[8] win-spout 플러그인" -ForegroundColor Cyan
$pluginDll = Join-Path $env:PROGRAMDATA "obs-studio\plugins\win-spout\win-spout.dll"
if (Test-Path -LiteralPath $pluginDll) { Write-Pass "win-spout.dll" $pluginDll }
else { Write-Fail "win-spout.dll" "없음: $pluginDll" }

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[9] 녹화 폴더" -ForegroundColor Cyan
$videos = Join-Path $env:USERPROFILE "Videos"
if (Test-Path -LiteralPath $videos) { Write-Pass "Videos 폴더" $videos }
else { Write-Warn "Videos 폴더" "없음: $videos" }

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[10] 오버레이 / Ollama" -ForegroundColor Cyan
if ($SkipRuntime) {
    Write-Skip "오버레이 HTTP" "-SkipRuntime"
    Write-Skip "Ollama HTTP" "-SkipRuntime"
} else {
    try {
        $state = Invoke-WebRequest -Uri "http://127.0.0.1:18766/state" -UseBasicParsing -TimeoutSec 3
        if ($state.StatusCode -eq 200) { Write-Pass "오버레이 /state" "HTTP 200" }
        else { Write-Fail "오버레이 /state" "HTTP $($state.StatusCode)" }
    } catch {
        Write-Fail "오버레이 /state" "연결 실패 — 실행.vbs로 앱을 켜세요"
    }

    try {
        $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
        $names = @($tags.models | ForEach-Object { $_.name })
        $hasPrimary = @($names | Where-Object { $_ -eq "qwen3.5:4b" -or $_ -like "qwen3.5:4b*" }).Count -gt 0
        $hasFallback = @($names | Where-Object { $_ -eq "qwen2.5:3b" -or $_ -like "qwen2.5:3b*" }).Count -gt 0
        if ($hasPrimary -and $hasFallback) { Write-Pass "Ollama 모델" "qwen3.5:4b, qwen2.5:3b" }
        elseif ($hasPrimary) { Write-Warn "Ollama 모델" "qwen3.5:4b만 있음 (대체 모델 없음)" }
        else { Write-Fail "Ollama 모델" "qwen3.5:4b 없음. 실제: $($names -join ', ')" }
    } catch {
        Write-Fail "Ollama /api/tags" "연결 실패 — launcher.py가 Ollama를 시작하는지 확인"
    }
}

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[11] 외부 앱 감지 (참고)" -ForegroundColor Cyan
$zepetoCandidates = @(
    (Join-Path $env:LOCALAPPDATA "Programs\ZEPETO LIVE"),
    (Join-Path $env:ProgramFiles "ZEPETO LIVE")
)
$zepetoFound = $false
foreach ($c in $zepetoCandidates) { if (Test-Path -LiteralPath $c) { $zepetoFound = $true } }
if ($zepetoFound) { Write-Pass "ZEPETO LIVE 설치 감지" "" }
else { Write-Warn "ZEPETO LIVE" "자동 감지 실패 — 설치/로그인을 수동 확인" }

if (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA "Roblox")) { Write-Pass "Roblox 설치 감지" "" }
else { Write-Warn "Roblox" "자동 감지 실패 — 설치를 수동 확인" }

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "============================================================" -ForegroundColor White
Write-Host (" 결과: PASS {0} / FAIL {1} / WARN {2} / SKIP {3}" -f $script:PassCount, $script:FailCount, $script:WarnCount, $script:SkipCount) -ForegroundColor White
Write-Host "============================================================" -ForegroundColor White

if ($script:FailCount -eq 0) {
    Write-Host " 자동 검증 통과. 수동 체크리스트(AI_SETUP.md 12장)를 마무리하세요." -ForegroundColor Green
} else {
    Write-Host " 실패 항목을 먼저 해결하세요. AI_SETUP.md 13장 문제 해결을 참고하세요." -ForegroundColor Red
}
Write-Host ""

exit $script:FailCount
