# OBS 33.0.3 마이그레이션 패키지

- 만든 날짜: 2026-12-03
- 원본 PC 사용자 폴더: `C:\Users\a`
- 원본 OBS: **OBS Studio 33.0.3 (64-bit)**
- 원본 프로파일: `제목 없음`
- 원본 장면 컬렉션: `NONAME 햄스터 V3`
- 패키지 크기: 약 102 MB (압축 전)
- 배포용 ZIP: `obs_migration_2026-12-03.zip` (약 99.8 MB, SHA-256 사이드카 포함)

이 폴더는 OBS 설정, 장면, 소스, 장면 자산, win-spout 플러그인, 오버레이 앱 소스를
한 번에 새 PC로 옮기기 위한 패키지입니다. 아래 순서만 따라 하면 됩니다.

---

## 0. 패키지 구성

| 경로 | 내용 |
|---|---|
| `config\obs-studio\` | OBS 설정 전체 (`%APPDATA%\obs-studio`에 복원) |
| `assets\` | 장면에서 쓰는 이미지/영상 5개 |
| `plugins\win-spout\` | win-spout 1.15.0 플러그인 파일 |
| `installers\` | Spout2 플러그인 설치 파일, ZEPETO 설치 파일 위치 안내 |
| `overlay_app\ZepetoChatBubble\` | 햄스터 말풍선 오버레이 앱 소스 |
| `overlay_app\ZepetoChatBubble\setup_overlay_venv.ps1` | 오버레이용 Python 가상환경 재생성 스크립트 |
| `extras\obs_scene_import\` | 장면 컬렉션 수동 가져오기용 백업 JSON |
| `restore_obs.ps1` | 설정/자산 복원 + 경로 자동 수정 스크립트 |
| `verify_checksums.ps1` | 패키지 파일 무결성 검사 스크립트 |
| `checksums.txt` | 모든 파일의 SHA-256 목록 |
| `REPORT_설정값.md` | 현재 OBS 설정 상세 보고서 |
| `README_먼저읽기.md` | 이 문서 |

> `extras\obs_scene_import\NONAME_햄스터_V3_OBS.json`은 비상용 백업입니다.
> 이 파일의 자산 경로는 원본 PC 기준이므로 일반 복원에는 사용하지 마세요.
> 일반 복원은 `restore_obs.ps1`이 활성 장면 컬렉션의 경로를 자동으로 고칩니다.

---

## 1. 새 PC 준비물

| 항목 | 필요한 버전/비고 |
|---|---|
| Windows | Windows 10 1903 이상 또는 Windows 11 64-bit |
| OBS Studio | **33.0.3 (64-bit)** — 같은 버전 사용 권장 |
| ZEPETO LIVE | 0.4.36.000.0 (패키지에 없음, 별도 복사) |
| Roblox | 최신 버전 |
| Python | **3.12.10 64-bit** (오버레이 앱용) |
| Ollama | 별도 설치 불필요 — 오버레이 런타임에 포함 |
| 여유 공간 | 최소 12 GB (OBS + ZEPETO + 오버레이 런타임) |

> win-spout 1.15.0은 libobs 33.0.0 기준으로 빌드되어 있습니다.
> OBS를 34 이상으로 올리면 Spout 소스가 동작하지 않을 수 있으므로
> 마이그레이션 직후에는 **33.0.3을 그대로 사용**하세요.

---

## 2. 빠른 이전 순서

### 2-1. 파일 복사
1. 이 폴더(`obs_migration_2026-12-03`) 전체를 새 PC로 복사합니다.
2. `C:\Users\a\Downloads\(Windows)ZEPETO_LIVE_v0.4.36.000.0.zip` (408 MB)을
   새 PC로 함께 복사합니다.
3. `C:\Users\a\Documents\Codex\2026-11-30\new-chat` 폴더(약 9.8 GB)를
   새 PC의 같은 위치(`%USERPROFILE%\Documents\Codex\2026-11-30\new-chat`)로 복사합니다.
   - USB가 `D:`라면 관리자 명령 프롬프트에서:
     ```bat
     robocopy "C:\Users\a\Documents\Codex\2026-11-30\new-chat" "D:\new-chat" /E /XD __pycache__ .git /XF *.pyc ollama.zip
     ```
   - `ollama.zip`(1.6 GB)은 이미 압축을 풀었으므로 제외해도 됩니다.
   - 최소 필요 폴더는 `work\zepeto\venv`, `work\zepeto\ollama`,
     `work\zepeto\models`, `work\zepeto\voice-models`입니다.

### 2-2. OBS 설치
4. 새 PC에 **OBS Studio 33.0.3 (64-bit)** 을 설치합니다.
5. OBS를 한 번 실행했다면 **완전히 종료**합니다. (트레이 아이콘까지 종료)

### 2-3. 설정 복원
6. 이 폴더의 `restore_obs.ps1`을 **관리자 PowerShell**에서 실행합니다.
   ```powershell
   cd "복사한 경로\obs_migration_2026-12-03"
   powershell -NoProfile -ExecutionPolicy Bypass -File .\restore_obs.ps1
   ```
   - 관리자 권한이 없으면 win-spout 플러그인만 복사되지 않습니다.
     이때는 스크립트가 안내하는 폴더를 직접 복사하거나,
     `installers\OBS_Spout2_Plugin_Install_v1.15.0.exe`를 관리자로 실행하세요.
   - 기존 OBS 설정이 있으면 `%APPDATA%\obs-studio.backup-날짜-시간`으로
     자동 백업한 뒤 새 설정을 넣습니다.

### 2-4. OBS 확인
7. OBS를 실행합니다.
   - 프로파일: `제목 없음`
   - 장면 컬렉션: `NONAME 햄스터 V3`
   - 현재 장면: `게임`
   - 해상도: 720x1280, 30 fps
8. `설정 → 방송`에서 서비스가 `사용자 지정`이고
   서버가 `rtmp://tglc.zepeto.io/ZEPETO_LIVE/`인지 확인합니다.
   **스트림 키는 비어 있습니다.** 2-7에서 새로 발급합니다.

### 2-5. ZEPETO LIVE + Spout
9. ZEPETO LIVE를 설치하고 로그인한 뒤 방송을 시작합니다.
10. ZEPETO LIVE가 다음 5개 Spout 송출을 만들었는지 확인합니다.
    - `ZEPETO Live #1 - Character`
    - `ZEPETO Live #1 - Chat`
    - `ZEPETO Live #1 - Gesture`
    - `ZEPETO Live #1 - VoiceDonation`
    - `ZEPETO Live #1 - Wishlist`
11. OBS에서 Spout2 소스 5개가 정상으로 보이는지 확인합니다.
    이름이 다르면 각 소스의 `속성`에서 해당 송출을 다시 선택합니다.

### 2-6. 오버레이 앱
12. `new-chat\outputs\ZepetoChatBubble\실행.vbs`를 더블클릭합니다.
    - 처음 실행이 실패하면 `setup_overlay_venv.ps1`을 실행해
      Python 가상환경을 새 PC에 맞게 다시 만듭니다. (4-4 참고)
13. 제어판이 열리면 `http://127.0.0.1:18766/control`에 접속해 동작을 확인합니다.
14. OBS의 `NONAME AI 햄스터 + 말풍선` 브라우저 소스가
    `http://127.0.0.1:18766/overlay?client=obs&v=walk-r2`를 보고 있는지 확인합니다.
    오버레이 앱이 꺼져 있으면 브라우저 소스는 투명/빈 화면으로 보입니다.

### 2-7. Roblox + 스트림 키
15. Roblox를 실행한 뒤 OBS의 `게임` 장면에서 `윈도우 캡쳐` 소스를 더블클릭하고
    **Roblox 창을 다시 선택**합니다.
    - 기존 값 `Roblox:WINDOWSCLIENT:RobloxPlayerBeta.exe`는 새 PC에서 유효하지 않습니다.
16. ZEPETO LIVE에서 **새 스트림 키**를 발급합니다.
    - 기존 키는 2026-11-29 08:26:39에 만료된 것으로 확인되어 패키지에서 제거했습니다.
    - OBS `설정 → 방송 → 스트림 키`에 새 키를 붙여넣습니다.
17. OBS `설정 → 출력`에서 다음 값을 확인합니다.
    - 방송: x264, 2500 kbps, AAC 160 kbps, 48 kHz 스테레오
    - 녹화: Lossless, x264, `hybrid_mp4`, 저장 폴더 `%USERPROFILE%\Videos`
18. OBS `설정 → 오디오`에서 `데스크탑 오디오` 장치가 새 PC의 기본 출력 장치인지 확인합니다.
    - 원본에는 마이크 소스가 없습니다. 필요하면 직접 추가하세요.

---

## 3. restore_obs.ps1 상세

### 하는 일
1. OBS가 실행 중이면 중단
2. 기존 `%APPDATA%\obs-studio`를 `obs-studio.backup-YYYYMMDD-HHMMSS`로 백업
3. `config\obs-studio`의 설정을 `%APPDATA%\obs-studio`로 복사
4. `assets`의 5개 파일을 `%USERPROFILE%\Downloads\OBS_Migration_Assets`로 복사
5. 장면 JSON의 `C:/Users/a/Downloads/...`를 새 자산 폴더로 변경
6. `basic.ini`의 `C:\Users\a\Videos`를 새 `%USERPROFILE%\Videos`로 변경
7. 모든 장면 JSON을 파싱해 JSON이 깨지지 않았는지 검증
8. 관리자 권한이 있으면 `plugins\win-spout`을
   `%PROGRAMDATA%\obs-studio\plugins\win-spout`으로 복사 (기존 것은 백업)

### 옵션
| 옵션 | 설명 |
|---|---|
| `-PackageRoot <경로>` | 패키지 루트 (기본: 스크립트 폴더) |
| `-TargetObsDir <경로>` | OBS 설정 폴더 (기본: `%APPDATA%\obs-studio`) |
| `-AssetsDir <경로>` | 장면 자산 폴더 (기본: `%USERPROFILE%\Downloads\OBS_Migration_Assets`) |
| `-SkipPlugin` | win-spout 복사 생략 |
| `-SkipProcessCheck` | OBS 실행 검사 생략 (테스트 전용) |

### 복원 후 위치
- OBS 설정: `%APPDATA%\obs-studio`
- 장면 자산: `%USERPROFILE%\Downloads\OBS_Migration_Assets`
- 이전 설정 백업: `%APPDATA%\obs-studio.backup-YYYYMMDD-HHMMSS`
- win-spout: `%PROGRAMDATA%\obs-studio\plugins\win-spout`

---

## 4. 새 PC에서 반드시 다시 해야 하는 것

### 4-1. 스트림 키
- 기존 키는 만료되어 **빈 값**으로 저장했습니다.
- ZEPETO LIVE에서 새 키를 발급해 OBS에 입력해야 방송이 됩니다.
- 서버 주소는 그대로 `rtmp://tglc.zepeto.io/ZEPETO_LIVE/`입니다.

### 4-2. 윈도우 캡쳐
- Roblox를 먼저 실행한 뒤 OBS에서 Roblox 창을 다시 선택합니다.
- 검은 화면이면:
  - Roblox를 창 모드/테두리 없음으로 실행
  - OBS와 Roblox를 같은 권한(둘 다 관리자 또는 둘 다 일반)으로 실행
  - `윈도우 캡쳐` 속성의 캡쳐 방법을 `Windows 10/11` 방식으로 변경

### 4-3. Spout2 송출 이름
- ZEPETO LIVE 방송을 시작해야 송출이 생깁니다.
- OBS 소스 이름과 실제 송출 이름이 다르면 각 Spout2 소스 속성에서 다시 선택하세요.
- 송출이 5개가 아니면 ZEPETO LIVE의 방송 설정을 확인하세요.

### 4-4. 오버레이 Python 가상환경
원본 `venv\pyvenv.cfg`에는 다음 경로가 들어 있습니다.
```
home = C:\Users\a\AppData\Local\Programs\Python\Python312
```
새 PC 사용자 이름이 `a`가 아니거나 Python 설치 위치가 다르면 이 venv는 깨집니다.
이때 `setup_overlay_venv.ps1`을 실행하세요.
```powershell
cd "new-chat\outputs\ZepetoChatBubble"
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_overlay_venv.ps1
```
이 스크립트는:
1. Python 3.12를 찾고
2. 기존 `work\zepeto\venv`를 백업하고
3. 새 venv를 만들고
4. `requirements-lock-v4.txt`의 패키지를 설치합니다.

Python이 없으면 [python.org](https://www.python.org/downloads/)에서
**Python 3.12.10 64-bit**를 설치하고 `Add python.exe to PATH`를 체크하세요.
인터넷이 필요한 단계입니다.

### 4-5. Ollama 모델
- `new-chat\work\zepeto\models`에 `qwen3.5:4b`와 `qwen2.5:3b`가 들어 있습니다.
- `new-chat\work\zepeto\ollama\ollama.exe`도 함께 복사해야 합니다.
- 오버레이 앱이 자동으로 `127.0.0.1:11434`에 Ollama를 띄웁니다.
- 확인: 브라우저에서 `http://127.0.0.1:11434/api/tags` 접속.

---

## 5. 패키지에 넣지 않은 것 (별도 복사)

| 항목 | 크기 | 이유 |
|---|---|---|
| `(Windows)ZEPETO_LIVE_v0.4.36.000.0.zip` | 408 MB | 설치 파일은 OBS 설정과 별개 |
| `new-chat\work\zepeto` | 9.8 GB | 모델/venv가 커서 USB 복사 권장 |
| `obs-browser` 캐시 | 151.9 MB | OBS가 새 PC에서 자동 재생성 |
| OBS 로그/크래시/프로파일러 | 소량 | 이전 불필요 |
| OBS 업데이트 파일 | 소량 | 이전 불필요 |

`new-chat` 전체를 복사하면 9.8 GB지만, 실제 필수는 약 8.2 GB입니다.
`ollama.zip`(1.6 GB), `videos`, `research*`, `pre-v4`, 로그, 테스트 스크립트는
빼도 오버레이 실행에 지장이 없습니다.

---

## 6. 보안 / 개인정보

이 패키지에는 다음 조치를 했습니다.
- ZEPETO 스트림 키: **빈 값으로 제거**
- OBS WebSocket 비밀번호: **빈 값으로 제거**, `server_enabled=false`
- `global.ini`의 `[Locations]`(원본 PC 경로): **제거**
- `user.ini`의 `FirstRun=false` 설정
- OBS 브라우저 캐시(로그인/방문 기록 포함 가능): **제외**
- OBS 로그/크래시 덤프: **제외**

포함된 개인 데이터:
- 장면 자산 5개 (방송용 이미지/영상)
- 오버레이 앱의 `data\cognition.sqlite3` (햄스터 대화 기억)
  - 원하지 않으면 복원 후 이 파일을 삭제해도 앱은 새로 시작합니다.
- `user.ini`의 OBS 창 배치, `basic.ini`의 YouTube 채널 이름 `노네임`

패키지를 USB로 옮길 때 다른 사람이 접근하지 않도록 주의하세요.

### 무결성 확인
```powershell
cd "복사한 경로\obs_migration_2026-12-03"
powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_checksums.ps1
```
또는 ZIP 파일 자체:
```powershell
Get-FileHash .\obs_migration_2026-12-03.zip -Algorithm SHA256
```

---

## 7. 문제 해결

| 증상 | 확인 |
|---|---|
| OBS가 기본 장면 컬렉션으로 시작 | `restore_obs.ps1`을 다시 실행하고 `%APPDATA%\obs-studio\user.ini`의 `SceneCollection` 값 확인 |
| Spout2 소스가 빨간색/빈 화면 | ZEPETO LIVE 방송 시작 여부, 송출 이름 일치 여부 확인 |
| `win-spout`이 소스 목록에 없음 | 관리자 권한으로 `restore_obs.ps1` 재실행 또는 `installers\OBS_Spout2_Plugin_Install_v1.15.0.exe` 설치 |
| 브라우저 소스가 투명/빈 화면 | `실행.vbs`로 오버레이 실행, `http://127.0.0.1:18766/state` 확인 |
| 오버레이 실행 오류 | `setup_overlay_venv.ps1` 실행, Python 3.12 설치 확인 |
| 오버레이가 말을 못 함 | `http://127.0.0.1:11434/api/tags` 확인, `models` 폴더 복사 여부 확인 |
| 윈도우 캡쳐가 검은 화면 | Roblox 창 모드, OBS/Roblox 권한 통일, 캡쳐 방법 변경 |
| 녹화 파일이 엉뚱한 곳에 저장 | `basic.ini`의 `FilePath`, `RecFilePath` 확인 |
| 한글 파일명이 깨짐 | 반디집/7-Zip으로 압축 해제, Windows 로캘을 한국어로 설정 |
| 포트 18766 충돌 | 다른 앱을 종료하거나 `app.py`의 `PORT` 값을 바꾸고 OBS 브라우저 소스 URL도 같이 변경 |

---

## 8. 원본 설정 요약

자세한 값은 `REPORT_설정값.md`를 참고하세요.

- 영상: 720x1280 (9:16), 30 fps, NV12, Rec.709 Partial, Bicubic
- 방송: Simple 모드, x264 2500 kbps, AAC 160 kbps, 48 kHz 스테레오
- 녹화: Lossless, x264, `hybrid_mp4`, `%USERPROFILE%\Videos`
- 오디오: 데스크탑 오디오 1개 (기본 출력 장치), 마이크 없음
- 장면: `메인`(11개 아이템), `게임`(3개 아이템)
- 현재 장면: `게임`
- 전환: `서서히 사라지기` 300 ms
- 플러그인: win-spout 1.15.0
- 외부 앱: ZEPETO LIVE(Spout 5개), Roblox(윈도우 캡쳐), 오버레이 서버(18766)
