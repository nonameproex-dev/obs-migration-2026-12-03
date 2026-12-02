# AI 재현 가이드 — OBS 33.0.3 햄스터 방송 세팅

이 문서는 **AI 에이전트가 이 저장소만 보고 새 Windows PC에서 방송 세팅을 그대로 재현**하기 위한 실행 명세입니다. 사람이 따라 해도 됩니다.
기계 판독용 작업 목록은 [`AI_TASK.json`](AI_TASK.json), 자동 검증은 [`verify_setup.ps1`](verify_setup.ps1)을 사용하세요.

---

## 0. AI를 위한 3줄 요약

1. **OBS 33.0.3을 설치하고 완전히 종료**한 뒤, 관리자 PowerShell에서 `obs_migration_2026-12-03\restore_obs.ps1`을 실행한다.
2. ZEPETO LIVE 0.4.36을 설치해 Spout 5개를 만들고, 오버레이 런타임(`new-chat\work\zepeto`)을 복사하거나 재구성한 뒤 `실행.vbs`로 오버레이를 켠다.
3. Roblox 창을 `윈도우 캡쳐` 소스에 다시 연결하고, **새 스트림 키**를 발급해 OBS에 넣은 뒤 `verify_setup.ps1`로 검증한다.

> 이 저장소에는 OBS 설정·장면·자산·플러그인·오버레이 소스가 모두 들어 있습니다.
> 없는 것은 **ZEPETO LIVE 설치 파일(408 MB)**, **오버레이 런타임(9.8 GB)**, **새 스트림 키**, **Roblox**뿐입니다. 3장과 5장을 참고하세요.

---

## 1. 목표 상태 (검증 기준값)

| 항목 | 값 |
|---|---|
| OBS | **33.0.3 (64-bit, windows)** — 업그레이드 금지 |
| 프로파일 | `제목 없음` (`ProfileDir=제목_없음`) |
| 장면 컬렉션 | `NONAME 햄스터 V3` |
| 현재 장면 | `게임` |
| 장면 | `메인`(11개 아이템), `게임`(3개 아이템) |
| 소스 | 총 **15개** (spout_capture 5, image_source 3, ffmpeg_source 3, window_capture 1, browser_source 1, scene 2) |
| 전환 | `서서히 사라지기` 300 ms |
| 영상 | 720 x 1280, 30 fps, NV12, Rec.709 Partial, Bicubic, Direct3D 11 |
| 방송 | Simple, x264 2500 kbps, AAC 160 kbps, 48 kHz stereo |
| 녹화 | Lossless, x264, `hybrid_mp4`, `%USERPROFILE%\Videos` |
| 오디오 | 데스크탑 오디오 1개(기본 출력), 마이크 없음 |
| 플러그인 | win-spout 1.15.0 (`%PROGRAMDATA%\obs-studio\plugins\win-spout`) |
| Spout 송출 | `ZEPETO Live #1 - Character/Chat/Gesture/VoiceDonation/Wishlist` |
| 오버레이 | `http://127.0.0.1:18766/overlay?client=obs&v=walk-r2` |
| 로컬 LLM | Ollama `127.0.0.1:11434`, `qwen3.5:4b` (대체 `qwen2.5:3b`) |
| RTMP | `rtmp://tglc.zepeto.io/ZEPETO_LIVE/` + **새 스트림 키** |

---

## 2. 저장소 구조

```
<REPO>
├─ README.md
├─ AI_SETUP.md
├─ AI_TASK.json
├─ verify_setup.ps1
└─ obs_migration_2026-12-03\
   ├─ README_먼저읽기.md        # 사람용 한국어 설명
   ├─ REPORT_설정값.md          # 원본 설정 상세
   ├─ restore_obs.ps1           # 복원 + 경로 재작성
   ├─ verify_checksums.ps1      # 무결성 검사
   ├─ checksums.txt             # SHA-256 98개
   ├─ config\obs-studio\        # OBS 설정 전체
   ├─ assets\                   # 장면 자산 5개
   ├─ plugins\win-spout\        # win-spout 1.15.0
   ├─ installers\               # Spout 설치 파일, ZEPETO 안내
   ├─ extras\obs_scene_import\  # 수동 가져오기용 백업 JSON
   └─ overlay_app\ZepetoChatBubble\  # 오버레이 앱 소스 + 모델 + 기억 DB
```

`<REPO>`는 이 저장소를 clone한 실제 경로로 바꾸세요. 아래 명령은 모두 **관리자 PowerShell** 기준입니다.

---

## 3. 준비물 다운로드

| # | 항목 | 버전/크기 | 출처 | 필수 |
|---|---|---|---|---|
| 1 | OBS Studio | **33.0.3** / 193,809,816 B | https://github.com/obsproject/obs-studio/releases/download/33.0.3/OBS-Studio-33.0.3-Windows-x64-Installer.exe | 예 |
| 2 | win-spout | 1.15.0 / 405,904 B | 저장소 `installers\OBS_Spout2_Plugin_Install_v1.15.0.exe` | 예 |
| 3 | ZEPETO LIVE | 0.4.36.000.0 / 408,028,440 B | https://docs.zepeto.me/studio-guide-kr/zepeto-live-pc (로그인 필요) | 예 |
| 4 | Roblox | 최신 | https://www.roblox.com/download | 예 |
| 5 | Python | **3.12.10 64-bit** | https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe | 오버레이 재구성 시 |
| 6 | Ollama (선택) | 최신 | https://ollama.com/download/windows | 런타임 재구성 시 |
| 7 | 오버레이 런타임 | 약 9.8 GB | 원본 PC `new-chat\work\zepeto` USB 복사 | 권장 |

ZEPETO LIVE 다운로드 링크는 로그인 후 열립니다:
`https://studio.zepeto.me/ko/console/auth/signin?redirect=%2Fconsole%2Fdownload%2F673be8a92b0fec626ea1a500`

> ZEPETO LIVE 설치 파일과 `new-chat` 런타임은 크기 때문에 저장소에 넣지 않았습니다.
> 런타임은 **복사가 가장 안전**합니다. 재구성은 5-B를 따르세요.

---

## 4. Phase 0 — 패키지 무결성 확인

```powershell
cd "<REPO>"
Get-ChildItem .\obs_migration_2026-12-03 -Recurse -File | Measure-Object | Select-Object Count
# 기대: Count = 99

powershell -NoProfile -ExecutionPolicy Bypass -File .\obs_migration_2026-12-03\verify_checksums.ps1
# 기대: 98/98 OK, exit 0
```

ZIP으로 받았다면:
```powershell
Get-FileHash .\obs_migration_2026-12-03.zip -Algorithm SHA256
# 기대: 83E94394D9A808CCD4C635FA8C979EAFD8135013231490EC44FA50535339FCED
```

실패하면 압축을 다시 풀거나 clone을 다시 받으세요. **한글 파일명**이 있으므로 반디집/7-Zip 또는 Git을 사용하세요.

---

## 5. Phase 1 — OBS 33.0.3 설치

1. 위 URL에서 `OBS-Studio-33.0.3-Windows-x64-Installer.exe`를 받아 설치합니다.
2. 설치 후 OBS를 **한 번 실행했다면 완전히 종료**합니다. 트레이 아이콘까지 종료하세요.

```powershell
Get-Process obs64 -ErrorAction SilentlyContinue | Stop-Process
```

3. 버전 확인:

```powershell
(Get-Item "$env:ProgramFiles\obs-studio\bin\64bit\obs64.exe").VersionInfo.ProductVersion
# 기대: 33.0.3
# (설치 방식에 따라 bin\obs64.exe일 수 있습니다. verify_setup.ps1은 둘 다 확인합니다.)
```

> **OBS를 34 이상으로 올리지 마세요.** win-spout 1.15.0은 libobs 33.0.0 기준으로 빌드되어 34에서 동작하지 않을 수 있습니다.

---

## 6. Phase 2 — OBS 설정 복원

OBS가 **꺼진 상태**에서 관리자 PowerShell을 열고:

```powershell
cd "<REPO>\obs_migration_2026-12-03"
powershell -NoProfile -ExecutionPolicy Bypass -File .\restore_obs.ps1
```

스크립트가 하는 일:

1. OBS 실행 중이면 중단
2. 기존 `%APPDATA%\obs-studio`를 `obs-studio.backup-YYYYMMDD-HHMMSS`로 백업
3. `config\obs-studio` → `%APPDATA%\obs-studio`
4. `assets` 5개 → `%USERPROFILE%\Downloads\OBS_Migration_Assets`
5. 장면 JSON의 `C:/Users/a/...` 경로를 새 자산 경로로 재작성
6. `basic.ini`의 `C:\Users\a\Videos`를 `%USERPROFILE%\Videos`로 재작성
7. 모든 장면 JSON 파싱 검증
8. 관리자 권한이면 `plugins\win-spout` → `%PROGRAMDATA%\obs-studio\plugins\win-spout`

기대 출력:
```
[OK] config, assets, 활성 장면 컬렉션 확인
[OK] OBS가 실행 중이 아님
[OK] 백업 완료: ...
[OK] config\obs-studio -> ...
[OK] assets -> ...
[OK] NONAME_햄스터_V3.json 경로 재작성 및 JSON 검증
[OK] 녹화/방송 파일 경로 -> ...
[OK] win-spout -> ...
```

옵션:

| 옵션 | 설명 |
|---|---|
| `-PackageRoot <경로>` | 패키지 루트 (기본: 스크립트 폴더) |
| `-TargetObsDir <경로>` | OBS 설정 폴더 (기본: `%APPDATA%\obs-studio`) |
| `-AssetsDir <경로>` | 자산 폴더 (기본: `%USERPROFILE%\Downloads\OBS_Migration_Assets`) |
| `-SkipPlugin` | win-spout 복사 생략 |
| `-SkipProcessCheck` | OBS 실행 검사 생략 (테스트 전용) |

복원 후 OBS를 실행해 다음을 확인합니다.
- 프로파일 `제목 없음`, 장면 컬렉션 `NONAME 햄스터 V3`, 현재 장면 `게임`
- `설정 → 방송`: 서비스 `사용자 지정`, 서버 `rtmp://tglc.zepeto.io/ZEPETO_LIVE/`, 키는 **비어 있음**
- `설정 → 출력`: x264 2500 kbps, AAC 160 kbps
- `설정 → 비디오`: 720x1280, 30 fps

---

## 7. Phase 3 — win-spout 플러그인 확인

복원 스크립트가 관리자 권한으로 실행됐다면 자동 복사됩니다.

```powershell
Test-Path "$env:PROGRAMDATA\obs-studio\plugins\win-spout\win-spout.dll"
# 기대: True
```

없으면:

```powershell
Start-Process -Verb RunAs -FilePath "<REPO>\obs_migration_2026-12-03\installers\OBS_Spout2_Plugin_Install_v1.15.0.exe"
```

또는 관리자 PowerShell에서:

```powershell
Copy-Item "<REPO>\obs_migration_2026-12-03\plugins\win-spout" "$env:PROGRAMDATA\obs-studio\plugins\win-spout" -Recurse -Force
```

OBS를 재시작하고 소스 추가 목록에 `Spout2 캡쳐`가 보이면 성공입니다.

---

## 8. Phase 4 — ZEPETO LIVE + Spout 5개

1. ZEPETO LIVE **0.4.36.000.0**을 설치합니다. (공식 사이트 로그인 필요)
2. ZEPETO 계정으로 로그인합니다.
3. ZEPETO LIVE에서 방송/프리뷰를 시작합니다. (Spout 송출은 ZEPETO LIVE가 방송/프리뷰를 시작할 때 생성됩니다.)
4. 다음 5개 Spout 송출이 보이는지 확인합니다.

```
ZEPETO Live #1 - Character
ZEPETO Live #1 - Chat
ZEPETO Live #1 - Gesture
ZEPETO Live #1 - VoiceDonation
ZEPETO Live #1 - Wishlist
```

5. OBS의 `메인`/`게임` 장면에서 Spout 소스가 실제 영상을 표시하는지 확인합니다.
6. 이름이 다르면 각 소스 우클릭 → `속성` → 해당 송출을 다시 선택합니다.

> `Spout2 채팅창`은 `메인` 장면에서 원래 **숨김** 상태입니다. 이는 정상입니다.

---

## 9. Phase 5 — 햄스터 오버레이

오버레이 앱은 `new-chat` 워크스페이스의 **상대 경로**를 사용합니다. 따라서 아래 구조를 유지해야 합니다.

```
<WORKSPACE>\
├─ outputs\ZepetoChatBubble\   ← 저장소의 overlay_app\ZepetoChatBubble 내용
└─ work\zepeto\
   ├─ venv\                    ← Python 3.12 가상환경
   ├─ ollama\ollama.exe        ← 로컬 LLM 서버
   ├─ models\                  ← qwen3.5:4b, qwen2.5:3b
   └─ voice-models\            ← faster-whisper-small, silero_vad.onnx (선택)
```

원본 워크스페이스: `%USERPROFILE%\Documents\Codex\2026-11-30\new-chat`

### 5-A. 런타임 복사 (권장, 빠름)

1. 원본 PC에서 `new-chat\work\zepeto` 전체(약 9.8 GB)를 새 PC의 같은 상대 위치로 복사합니다.
2. 저장소의 `overlay_app\ZepetoChatBubble` 내용을 `<WORKSPACE>\outputs\ZepetoChatBubble`에 복사합니다.
3. 새 PC의 사용자 이름이 `a`가 아니거나 Python 경로가 다르면 venv를 재생성합니다.

```powershell
cd "<WORKSPACE>\outputs\ZepetoChatBubble"
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_overlay_venv.ps1
```

`setup_overlay_venv.ps1`은 기존 `work\zepeto\venv`를 백업하고 Python 3.12로 새 venv를 만든 뒤 `requirements-lock-v4.txt`를 설치합니다. **인터넷 필요.**

### 5-B. 런타임 재구성 (복사가 어려울 때)

1. **Python 3.12.10 64-bit** 설치 (`Add python.exe to PATH` 체크).
2. 워크스페이스와 폴더 생성:

```powershell
$ws = "$env:USERPROFILE\Documents\Codex\2026-11-30\new-chat"
New-Item -ItemType Directory -Force "$ws\outputs\ZepetoChatBubble" | Out-Null
New-Item -ItemType Directory -Force "$ws\work\zepeto\models" | Out-Null
New-Item -ItemType Directory -Force "$ws\work\zepeto\voice-models" | Out-Null
New-Item -ItemType Directory -Force "$ws\work\zepeto\ollama" | Out-Null
Copy-Item "<REPO>\obs_migration_2026-12-03\overlay_app\ZepetoChatBubble\*" "$ws\outputs\ZepetoChatBubble" -Recurse -Force
```

3. venv 생성:

```powershell
cd "$ws\outputs\ZepetoChatBubble"
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_overlay_venv.ps1
```

4. Ollama 준비:
   - https://ollama.com/download/windows 에서 Windows용을 받아 압축을 풀고, `ollama.exe`와 런타임 파일을 `<WORKSPACE>\work\zepeto\ollama`에 넣습니다.
   - 모델 다운로드:

```powershell
$runtime = "$ws\work\zepeto"
$env:OLLAMA_MODELS = "$runtime\models"
$env:OLLAMA_HOST = "127.0.0.1:11434"

# Ollama 서버를 먼저 띄운다 (이미 떠 있으면 건너뛰어도 됨)
Start-Process -FilePath "$runtime\ollama\ollama.exe" -ArgumentList "serve" -WindowStyle Hidden
Start-Sleep -Seconds 3

& "$runtime\ollama\ollama.exe" pull qwen3.5:4b
& "$runtime\ollama\ollama.exe" pull qwen2.5:3b

# 확인
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

> `ollama serve`가 이미 실행 중이면 새로 띄우지 말고 바로 `pull` 하세요.

5. 음성 모델(선택):
   - `faster-whisper-small` 폴더와 `silero_vad.onnx`를 원본 PC의 `work\zepeto\voice-models`에서 복사하는 것이 가장 확실합니다.
   - 없으면 음성 인식 기능만 비활성화되고 말풍선/LLM은 동작합니다.

6. Live2D 햄스터 모델은 저장소에 포함되어 있습니다 (`overlay_app\ZepetoChatBubble\model\...`, 약 4.4 MB). 별도 다운로드 불필요.

### 5-C. 실행 및 확인

```powershell
cd "<WORKSPACE>\outputs\ZepetoChatBubble"
.\실행.vbs
```

또는 콘솔에서:

```powershell
& "<WORKSPACE>\work\zepeto\venv\Scripts\python.exe" .\launcher.py
```

확인:

```powershell
Invoke-RestMethod http://127.0.0.1:18766/state
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

- `18766/state`가 200 JSON이면 오버레이 서버 정상
- `11434/api/tags`에 `qwen3.5:4b`, `qwen2.5:3b`가 있으면 LLM 정상
- 제어판: http://127.0.0.1:18766/control
- OBS 브라우저 소스: `http://127.0.0.1:18766/overlay?client=obs&v=walk-r2`

> 오버레이 앱이 꺼져 있으면 OBS 브라우저 소스는 투명/빈 화면으로 보입니다. 이는 오류가 아닙니다.

---

## 10. Phase 6 — Roblox 윈도우 캡쳐

1. Roblox를 설치하고 실행합니다.
2. OBS에서 장면 `게임` 선택 → 소스 `윈도우 캡쳐` 더블클릭.
3. **Roblox 창을 다시 선택**합니다. (원본 문자열 `Roblox:WINDOWSCLIENT:RobloxPlayerBeta.exe`는 새 PC에서 유효하지 않음)
4. 캡쳐 방법이 `Windows 10/11`인지 확인합니다.
5. 검은 화면이면:
   - Roblox를 창 모드/테두리 없음으로 실행
   - OBS와 Roblox를 같은 권한(둘 다 관리자 또는 둘 다 일반)으로 실행
   - 캡쳐 방법을 `Windows 10/11`로 변경

---

## 11. Phase 7 — 새 스트림 키 + 방송 설정

기존 키는 **2026-11-29 08:26:39 만료**되어 패키지에서 제거했습니다.

1. ZEPETO LIVE PC 프로그램에서 로그인 후 **새 스트림 키**를 발급/확인합니다.
2. OBS → `설정 → 방송`:
   - 서비스: `사용자 지정`
   - 서버: `rtmp://tglc.zepeto.io/ZEPETO_LIVE/`
   - 스트림 키: 새 키 붙여넣기
3. OBS → `설정 → 출력`:
   - 방송: x264, 2500 kbps, AAC 160 kbps
   - 녹화: Lossless, x264, `hybrid_mp4`, `%USERPROFILE%\Videos`
4. OBS → `설정 → 오디오`: 데스크탑 오디오가 새 PC의 기본 출력 장치인지 확인
5. (선택) OBS WebSocket을 쓰려면 `도구 → WebSocket 서버 설정`에서 새 비밀번호를 설정하세요. 기본은 비활성입니다.

> 스트림 키를 `service.json`, Git, 채팅, 스크린샷에 저장하지 마세요.

---

## 12. Phase 8 — 최종 검증

```powershell
cd "<REPO>"
powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1
```

오버레이가 아직 꺼져 있으면:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1 -SkipRuntime
```

스트림 키 입력까지 끝냈다면 최종 확인은:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1 -RequireStreamKey
```

수동 확인 체크리스트:

- [ ] OBS 33.0.3, 프로파일 `제목 없음`, 장면 컬렉션 `NONAME 햄스터 V3`
- [ ] 현재 장면 `게임`, 해상도 720x1280, 30 fps
- [ ] `메인` 11개 / `게임` 3개 아이템
- [ ] Spout 소스 5개가 ZEPETO LIVE 방송 중 실제 영상 표시
- [ ] `윈도우 캡쳐`가 Roblox 창 표시
- [ ] 오버레이 햄스터 + 말풍선이 OBS에 표시
- [ ] `http://127.0.0.1:18766/state` 200
- [ ] `http://127.0.0.1:11434/api/tags`에 qwen 모델 2개
- [ ] 녹화 10초 테스트 → `%USERPROFILE%\Videos`에 `hybrid_mp4` 파일 생성
- [ ] 방송 테스트 → ZEPETO LIVE에 화면/소리 송출
- [ ] 새 스트림 키 입력 완료 (값은 출력하지 않음)

---

## 13. 문제 해결

| 증상 | 원인 / 해결 |
|---|---|
| OBS가 기본 장면으로 시작 | `restore_obs.ps1` 재실행, `%APPDATA%\obs-studio\user.ini`의 `SceneCollection` 확인 |
| Spout 소스가 빨간색/빈 화면 | ZEPETO LIVE 방송 시작 여부, 송출 이름 일치 여부 확인 |
| 소스 목록에 Spout2 없음 | win-spout DLL 위치 확인, 관리자 권한으로 재복사, OBS 재시작 |
| 브라우저 소스가 투명 | 오버레이 앱 실행, `18766/state` 확인 |
| 오버레이 실행 오류 | `setup_overlay_venv.ps1` 실행, Python 3.12.10 확인 |
| 말풍선이 말을 못 함 | `11434/api/tags` 확인, `models` 폴더/ollama.exe 확인 |
| 음성 인식 오류 | `voice-models\faster-whisper-small\model.bin`, `silero_vad.onnx` 확인 (선택 기능) |
| 윈도우 캡쳐 검은 화면 | Roblox 창 모드, OBS/Roblox 권한 통일, 캡쳐 방법 변경 |
| 녹화가 엉뚱한 곳에 저장 | `basic.ini`의 `FilePath`, `RecFilePath` 확인 |
| 한글 파일명 깨짐 | 반디집/7-Zip 사용, Windows 로캘 한국어 |
| 포트 18766 충돌 | 다른 앱 종료, `app.py`의 `PORT`와 OBS URL 동시 변경 |
| 포트 11434 충돌 | 기존 Ollama 종료, `launcher.py`의 포트/환경 확인 |

로그 위치:
- OBS: `%APPDATA%\obs-studio\logs\`
- 오버레이: `<WORKSPACE>\work\zepeto\ollama-launch.log`, 앱 콘솔
- 복원: `restore_obs.ps1` 출력

---

## 14. 하지 말 것

- OBS를 34 이상으로 업그레이드하지 마세요. (win-spout 호환성)
- OBS가 실행 중일 때 `restore_obs.ps1`을 실행하지 마세요. (스크립트가 중단함)
- 만료된 기존 스트림 키를 재사용하지 마세요. (새로 발급)
- 스트림 키/WebSocket 비밀번호를 Git에 커밋하지 마세요.
- `cognition.sqlite3`를 공개 저장소에 올리지 마세요. (개인 대화 기억)
- `new-chat\work\zepeto\venv`를 다른 사용자 이름의 PC에 그대로 쓰지 마세요. (pyvenv.cfg 경로 깨짐)
- ZIP 안의 파일을 반디집 없이 Windows 기본 압축 해제로 풀지 마세요. (한글 파일명 깨짐 가능)

---

## 15. 가정 / 한계

1. 새 PC에 OBS 33.0.3이 표준 경로(`C:\Program Files\obs-studio`)에 설치된다고 가정합니다.
2. Windows 사용자 이름이 `a`가 아니어도 `restore_obs.ps1`이 경로를 자동 재작성합니다.
3. ZEPETO LIVE Spout 송출 이름이 `#1` 기준이라고 가정합니다. 다르면 OBS에서 다시 선택하세요.
4. 데스크탑 오디오 장치 이름은 PC마다 다를 수 있습니다. OBS에서 기본 출력 장치를 확인하세요.
5. 오버레이 venv는 원본 Python 경로를 담고 있어 새 PC에서 재생성이 필요할 수 있습니다.
6. ZEPETO LIVE 설치 파일과 `new-chat` 런타임은 저장소에 없습니다. 3장/5장을 따르세요.
7. 음성 인식은 선택 기능입니다. `voice-models`가 없으면 말풍선/LLM은 정상 동작합니다.
8. `extras\obs_scene_import\NONAME_햄스터_V3_OBS.json`은 비상용 백업입니다. 일반 복원에는 `restore_obs.ps1`을 사용하세요. 이 파일의 경로는 원본 PC 기준입니다.
