# OBS 설정값 상세 보고서

- 작성일: 2026-12-03
- 원본 PC: `C:\Users\a`
- OBS: **33.0.3 (64-bit, windows)**
- 프로파일: `제목 없음` (`basic\profiles\제목_없음`)
- 장면 컬렉션: `NONAME 햄스터 V3` (`basic\scenes\NONAME_햄스터_V3.json`)
- 현재 장면: `게임`

---

## 1. 영상 설정

| 항목 | 값 |
|---|---|
| 기본(캔버스) 해상도 | 720 x 1280 |
| 출력 해상도 | 720 x 1280 |
| FPS | 30 (Common) |
| 다운스케일 필터 | Bicubic |
| 색 형식 | NV12 |
| 색 공간 | Rec.709 |
| 색 범위 | Partial |
| SDR 흰색 레벨 | 300 |
| HDR 명목 피크 | 1000 |
| 렌더러 | Direct3D 11 |

9:16 세로 방송용 설정입니다.

---

## 2. 오디오 설정

| 항목 | 값 |
|---|---|
| 샘플 레이트 | 48 kHz |
| 채널 | 스테레오 |
| 모니터링 장치 | 기본값 (`default`) |
| 오디오 덕킹 | 비활성 (`DisableAudioDucking=true`) |
| 데스크탑 오디오 | `wasapi_output_capture`, 장치 `default` |
| 마이크/보조 오디오 | 없음 |

장면 컬렉션의 오디오 소스는 `DesktopAudioDevice1` 하나뿐입니다.
마이크를 쓰려면 새 PC에서 직접 `오디오 입력 캡쳐` 소스를 추가해야 합니다.

---

## 3. 출력 / 방송 설정

| 항목 | 값 |
|---|---|
| 출력 모드 | Simple |
| 방송 인코더 | x264 |
| 방송 비트레이트 | 2500 kbps |
| 방송 오디오 인코더 | AAC |
| 방송 오디오 비트레이트 | 160 kbps |
| 프리셋 | fast |
| 자동 재연결 | 사용 |
| 재연결 지연 | 2초 |
| 최대 재시도 | 25회 |
| 지연 방송 | 비활성 (20초 설정값은 있으나 미사용) |
| 파일 이름 형식 | `%CCYY-%MM-%DD %hh-%mm-%ss` |

### 방송 서비스

| 항목 | 값 |
|---|---|
| 서비스 유형 | `rtmp_custom` (사용자 지정) |
| 서버 | `rtmp://tglc.zepeto.io/ZEPETO_LIVE/` |
| 스트림 키 | **제거됨 (빈 값)** |
| 인증 | 사용 안 함 |
| 대역폭 테스트 | 사용 안 함 |

기존 스트림 키는 `txTime=6B0B632F` 기준
**2026-11-29 08:26:39**에 만료된 것으로 확인되어 패키지에서 삭제했습니다.
새 PC에서 ZEPETO LIVE로 새 키를 발급해야 합니다.

---

## 4. 녹화 설정

| 항목 | 값 |
|---|---|
| 녹화 품질 | Lossless |
| 녹화 인코더 | x264 |
| 녹화 형식 | `hybrid_mp4` |
| 녹화 경로 | `C:\Users\a\Videos` → 복원 시 `%USERPROFILE%\Videos` |
| 리플레이 버퍼 | 비활성 |
| 녹화 트랙 | 1 |
| 오디오 트랙 1~6 | 각 160 kbps |

`[AdvOut]` 섹션에도 값이 있지만 `UseAdvanced=false`라서
실제로는 Simple 모드 설정이 사용됩니다.

---

## 5. 장면 구성

### 5-1. 장면 순서

| 순서 | 장면 | 아이템 수 |
|---|---|---|
| 1 | `메인` | 11 |
| 2 | `게임` | 3 |

현재 장면/프로그램 장면은 `게임`입니다.
전환은 `서서히 사라지기` 300 ms입니다.

### 5-2. `메인` 장면 아이템

| # | 아이템 | 표시 | 잠금 | 위치 (x, y) | 크기 (x, y) |
|---|---|---|---|---|---|
| 1 | `Spout2 채팅창` | 숨김 | 아니오 | 0, 44 | 0.91139, 0.91150 |
| 2 | `Spout2 재스처` | 표시 | 아니오 | 0, 0 | 1.0, 1.0 |
| 3 | `Spout2 보이스` | 표시 | 아니오 | 0, 0 | 1.0, 1.0 |
| 4 | `Spout2 위시리스트` | 표시 | 아니오 | 0, 0 | 0.73765, 0.73750 |
| 5 | `배경` | 표시 | 예 | 0, 0 | 0.76514, 0.76495 |
| 6 | `Spout2 캐릭터` | 표시 | 예 | -273, 0 | 1.0, 1.0 |
| 7 | `테두리` | 표시 | 예 | -16, -19 | 0.80409, 0.80390 |
| 8 | `4f715888-61c6-45df-bd88-01604a9567e9.png` | 표시 | 아니오 | 29, 1080 | 0.30479, 0.30525 |
| 9 | `hologram_transparent.webm` | 표시 | 아니오 | -46, 149 | 0.10677, 0.10694 |
| 10 | `미디어` | 표시 | 아니오 | 0, 0 | 1.0, 1.0 |
| 11 | `NONAME AI 햄스터 + 말풍선` | 표시 | 예 | 0, 0 | 1.0, 1.0 |

`Spout2 채팅창`은 소스는 존재하지만 `메인` 장면에서 숨김 상태입니다.
`미디어` 소스는 설정이 비어 있는 자리표시자입니다.

### 5-3. `게임` 장면 아이템

| # | 아이템 | 표시 | 잠금 | 위치 (x, y) | 크기 (x, y) |
|---|---|---|---|---|---|
| 1 | `stream_room_motion.mp4` | 표시 | 아니오 | 0, 0 | 1.46371, 1.46296 |
| 2 | `윈도우 캡쳐` | 표시 | 아니오 | 0, 0 | 1.0, 1.0 |
| 3 | `NONAME AI 햄스터 + 말풍선` | 표시 | 예 | 0, 0 | 1.0, 1.0 |

`NONAME AI 햄스터 + 말풍선`은 `메인`과 `게임`에서 같은 소스를 공유합니다.
오버레이 앱은 한 번만 실행하면 두 장면 모두에 나타납니다.

---

## 6. 소스 상세

| 소스 | 종류 | 주요 설정 |
|---|---|---|
| `Spout2 캐릭터` | `spout_capture` | sender `ZEPETO Live #1 - Character`, tick limit 1, composite mode 3 |
| `Spout2 채팅창` | `spout_capture` | sender `ZEPETO Live #1 - Chat` |
| `Spout2 재스처` | `spout_capture` | sender `ZEPETO Live #1 - Gesture` |
| `Spout2 보이스` | `spout_capture` | sender `ZEPETO Live #1 - VoiceDonation` |
| `Spout2 위시리스트` | `spout_capture` | sender `ZEPETO Live #1 - Wishlist` |
| `테두리` | `image_source` | `be48fdd7-358f-434b-aa3b-0c0f9ebc76c4.png` |
| `배경` | `image_source` | `달빛 아래의 고요한 서재.png` |
| `4f715888-61c6-45df-bd88-01604a9567e9.png` | `image_source` | 동명 PNG |
| `hologram_transparent.webm` | `ffmpeg_source` | looping, speed 200% |
| `미디어` | `ffmpeg_source` | 설정 없음 (사용 안 함) |
| `stream_room_motion.mp4` | `ffmpeg_source` | looping |
| `윈도우 캡쳐` | `window_capture` | `Roblox:WINDOWSCLIENT:RobloxPlayerBeta.exe`, method 2 |
| `NONAME AI 햄스터 + 말풍선` | `browser_source` | 아래 참고 |

### 브라우저 소스

| 항목 | 값 |
|---|---|
| URL | `http://127.0.0.1:18766/overlay?client=obs&v=walk-r2` |
| 로컬 파일 | 아니오 |
| 크기 | 720 x 1280 |
| FPS | 30 (custom) |
| 오디오 | 라우팅 안 함 (`reroute_audio=false`) |
| 종료 시 브라우저 종료 | 아니오 (`shutdown=false`) |
| 활성화 시 재시작 | 아니오 |
| CSS | `body { background-color: rgba(0, 0, 0, 0); margin: 0px; overflow: hidden; }` |

### 윈도우 캡쳐

- 원본 대상: `Roblox:WINDOWSCLIENT:RobloxPlayerBeta.exe`
- 캡쳐 방법: `2` (Windows 10/11 방식)
- 새 PC에서는 Roblox를 먼저 실행한 뒤 창을 다시 선택해야 합니다.
  창 핸들/문자열은 PC마다 달라질 수 있습니다.

---

## 7. 장면 자산

| 파일 | 크기 | 원본 경로 | 복원 후 경로 |
|---|---:|---|---|
| `be48fdd7-358f-434b-aa3b-0c0f9ebc76c4.png` | 650,827 B | `C:\Users\a\Downloads\` | `%USERPROFILE%\Downloads\OBS_Migration_Assets\` |
| `달빛 아래의 고요한 서재.png` | 1,853,089 B | `C:\Users\a\Downloads\` | `%USERPROFILE%\Downloads\OBS_Migration_Assets\` |
| `4f715888-61c6-45df-bd88-01604a9567e9.png` | 1,179,803 B | `C:\Users\a\Downloads\` | `%USERPROFILE%\Downloads\OBS_Migration_Assets\` |
| `hologram_transparent.webm` | 91,626,025 B | `C:\Users\a\Downloads\` | `%USERPROFILE%\Downloads\OBS_Migration_Assets\` |
| `stream_room_motion.mp4` | 317,899 B | `C:\Users\a\Downloads\` | `%USERPROFILE%\Downloads\OBS_Migration_Assets\` |

합계 약 95.6 MB. `hologram_transparent.webm`이 대부분을 차지합니다.

---

## 8. 플러그인

### win-spout 1.15.0

| 항목 | 값 |
|---|---|
| 설치 위치 | `C:\ProgramData\obs-studio\plugins\win-spout` |
| 모듈 이름 | `win-spout` |
| 활성화 | 예 |
| 소스 | `spout_capture`, `win_spout_filter` |
| 출력 | `spout_output` |
| 설치 파일 | `OBS_Spout2_Plugin_Install_v1.15.0.exe` (405,904 B) |

포함된 DLL:
- `win-spout.dll` (82,088 B)
- `Spout.dll` (212,136 B)
- `SpoutDX.dll` (158,376 B)
- `SpoutLibrary.dll` (205,992 B)
- `uninstall-spout2-plugin.exe` (56,847 B)
- `data\locale\*.ini`

OBS 33.0.3과 함께 사용해야 합니다.
플러그인 복사에는 관리자 권한이 필요합니다.

---

## 9. 외부 연동

### ZEPETO LIVE
- 버전: 0.4.36.000.0
- 설치 파일: `(Windows)ZEPETO_LIVE_v0.4.36.000.0.zip` (408,028,440 B)
- RTMP 서버: `rtmp://tglc.zepeto.io/ZEPETO_LIVE/`
- Spout 송출 5개:
  - `ZEPETO Live #1 - Character`
  - `ZEPETO Live #1 - Chat`
  - `ZEPETO Live #1 - Gesture`
  - `ZEPETO Live #1 - VoiceDonation`
  - `ZEPETO Live #1 - Wishlist`

### Roblox
- `윈도우 캡쳐` 소스로 Roblox 창을 캡쳐
- 새 PC에서 창을 다시 선택해야 함

### 햄스터 오버레이
| 항목 | 값 |
|---|---|
| 앱 경로 | `new-chat\outputs\ZepetoChatBubble` |
| 실행 | `실행.vbs` |
| 제어판 | `http://127.0.0.1:18766/control` |
| OBS 오버레이 | `http://127.0.0.1:18766/overlay?client=obs&v=walk-r2` |
| 상태 API | `http://127.0.0.1:18766/state` |
| 로컬 LLM | Ollama `127.0.0.1:11434` |
| 주 모델 | `qwen3.5:4b` |
| 대체 모델 | `qwen2.5:3b` |
| Live2D 모델 | `Hamster` (원본 Producer X 모델) |
| 음성 모델 | `faster-whisper-small`, Silero VAD (선택) |
| Python | 3.12.10 (venv) |

오버레이 런타임 크기:
| 폴더 | 크기 |
|---|---:|
| `work\zepeto\venv` | 461.4 MB |
| `work\zepeto\ollama` | 2,263.4 MB |
| `work\zepeto\models` | 5,010.7 MB |
| `work\zepeto\voice-models` | 465.8 MB |
| `work\zepeto` 전체 | 9,872.2 MB |

`ollama.zip`(1,638.7 MB)은 이미 압축이 풀려 있으므로 복사에서 제외해도 됩니다.
오버레이 앱의 `data\cognition.sqlite3`에는 대화 기억이 저장되어 있습니다.

---

## 10. 마이그레이션을 위해 변경한 값

| 파일 | 변경 |
|---|---|
| `basic\profiles\제목_없음\service.json` | `key`를 빈 문자열로 변경 |
| `plugin_config\obs-websocket\config.json` | `server_password` 빈 값, `server_enabled=false` |
| `global.ini` | `[Locations]` 섹션 제거 (원본 PC 경로) |
| `user.ini` | `FirstRun=false` |
| `plugin_config\obs-browser` | 패키지에서 제외 (151.9 MB 캐시) |
| `logs`, `crashes`, `profiler_data`, `updates` | 패키지에서 제외 |

유지한 값:
- OBS 프로파일/장면 선택 (`Profile`, `SceneCollection`)
- 창 배치(`DockState`, `geometry`), 글꼴 크기, 테마 관련 값
- `global.ini`의 `InstallGUID`, `LastVersion`
- `basic.ini`의 YouTube 채널 이름 `노네임`

---

## 11. 검증 결과

- [x] 장면 JSON 4개(`NONAME_햄스터_V3.json`, `.bak`, `제목_없음.json`, `.bak`) 파싱 성공
- [x] 활성 장면 컬렉션의 소스 15개, 장면 2개 유지
- [x] 복원 스크립트를 임시 폴더에서 실행해 경로 재작성 확인
- [x] 다른 사용자 프로필 경로(`...\Users\UserB`)로 치환했을 때 중복 없이 변경됨
- [x] 자산 5개가 새 경로에 실제로 존재함
- [x] `basic.ini`의 녹화/방송 경로가 새 `%USERPROFILE%\Videos`로 변경됨
- [x] `cognition.sqlite3` 무결성 검사 `ok`, WAL 체크포인트 완료
- [x] ZIP 압축: 99개 엔트리, 약 99.8 MB, `testzip` 정상
- [x] ZIP 압축 해제 후 `verify_checksums.ps1` 실행: 98/98 정상
- [x] 압축 해제본에서 다른 사용자 프로필 경로로 복원 테스트: JSON 15개 소스 유지, 자산 5개 존재

---

## 12. 가정 / 한계

1. 새 PC에 OBS 33.0.3이 표준 경로로 설치된다고 가정했습니다.
   다른 버전이면 win-spout 호환성을 확인해야 합니다.
2. 새 PC의 Windows 사용자 이름이 `a`가 아니어도 되도록
   복원 스크립트가 경로를 자동 변경합니다.
3. ZEPETO LIVE의 Spout 송출 이름이 `#1` 기준이라고 가정했습니다.
   실제 이름이 다르면 OBS에서 다시 선택해야 합니다.
4. 새 PC의 데스크탑 오디오 장치 이름이 달라질 수 있습니다.
   OBS에서 기본 출력 장치를 다시 확인하세요.
5. 오버레이 venv는 원본 PC의 Python 경로를 담고 있어
   새 PC에서 재생성이 필요할 수 있습니다.
6. ZEPETO LIVE 설치 파일과 `new-chat` 런타임은 크기 때문에
   패키지에 포함하지 않았습니다.
7. 스트림 키는 만료되어 제거했습니다. 새 키가 필요합니다.
8. 이 폴더는 Git 저장소가 아니며, 어떤 파일도 커밋/푸시하지 않았습니다.
