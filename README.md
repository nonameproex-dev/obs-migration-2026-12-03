# OBS 33.0.3 햄스터 방송 마이그레이션

이 저장소는 OBS 방송 세팅 전체를 새 Windows PC에서 **AI가 그대로 재현**할 수 있도록 만든 비공개 마이그레이션 패키지입니다.

- 원본 OBS: **33.0.3 (64-bit)**
- 프로파일: `제목 없음`
- 장면 컬렉션: `NONAME 햄스터 V3`
- 현재 장면: `게임`
- 해상도: **720 x 1280 (9:16), 30 fps**
- 플러그인: **win-spout 1.15.0**
- 외부 앱: ZEPETO LIVE 0.4.36, Roblox, 햄스터 말풍선 오버레이

## AI / 사람 빠른 시작

1. 이 저장소를 새 PC에 clone 또는 ZIP 다운로드합니다.
2. [`AI_SETUP.md`](AI_SETUP.md)를 위에서부터 그대로 실행합니다.
3. 기계용 작업 명세는 [`AI_TASK.json`](AI_TASK.json)입니다.
4. 복원 후 [`verify_setup.ps1`](verify_setup.ps1)로 자동 검증합니다.

```powershell
# OBS를 완전히 종료한 뒤, 관리자 PowerShell에서
cd "<저장소 경로>"
powershell -NoProfile -ExecutionPolicy Bypass -File .\obs_migration_2026-12-03\restore_obs.ps1

# 검증 (오버레이 앱이 아직 꺼져 있으면 -SkipRuntime)
powershell -NoProfile -ExecutionPolicy Bypass -File .\verify_setup.ps1 -SkipRuntime
```

## 저장소 구성

| 경로 | 내용 |
|---|---|
| `obs_migration_2026-12-03/` | OBS 설정·장면·자산·플러그인·오버레이 소스 패키지 (99개 파일, 약 101.7 MB) |
| `obs_migration_2026-12-03/config/obs-studio/` | OBS 설정 전체 (`%APPDATA%\obs-studio`로 복원) |
| `obs_migration_2026-12-03/assets/` | 장면 자산 5개 (약 95.6 MB, `hologram_transparent.webm` 포함) |
| `obs_migration_2026-12-03/plugins/win-spout/` | win-spout 1.15.0 |
| `obs_migration_2026-12-03/overlay_app/ZepetoChatBubble/` | 햄스터 오버레이 앱 소스 + Live2D 모델 + 대화 기억 DB |
| `obs_migration_2026-12-03/restore_obs.ps1` | 설정 복원 + 경로 자동 재작성 |
| `obs_migration_2026-12-03/verify_checksums.ps1` | 패키지 무결성 검사 |
| `AI_SETUP.md` | AI/사람용 전체 재현 절차 |
| `AI_TASK.json` | 단계·명령·검증 항목의 기계 판독 명세 |
| `verify_setup.ps1` | 복원 결과 자동 검증 |

## 저장소에 없는 것 (의도적 제외)

| 항목 | 크기 | 이유 / 대체 |
|---|---:|---|
| `(Windows)ZEPETO_LIVE_v0.4.36.000.0.zip` | 408 MB | ZEPETO 계정 로그인 후 공식 사이트에서 다운로드 |
| `new-chat/work/zepeto` 런타임 | 9.8 GB | USB로 복사하거나 `AI_SETUP.md` 5단계로 재구성 |
| OBS 브라우저 캐시 | 152 MB | 새 PC에서 자동 재생성 |
| ZIP 아카이브 | 99.8 MB | GitHub Release `v2026.12.03`에 첨부됨 |

## 보안

- ZEPETO **스트림 키는 제거**되어 있습니다. 새 PC에서 새로 발급하세요.
- OBS WebSocket 비밀번호도 제거되어 있고 서버는 비활성입니다.
- `overlay_app/ZepetoChatBubble/data/cognition.sqlite3`에는 개인 대화 기억이 들어 있습니다. 필요 없으면 삭제해도 앱은 새로 시작합니다.
- 이 저장소는 **비공개**로 유지하세요. 공개로 바꾸면 개인 자산과 대화 기억이 노출됩니다.

## 무결성

- 패키지 ZIP: `104,662,110` bytes
- SHA-256: `83e94394d9a808ccd4c635fa8c979eafd8135013231490ec44fa50535339fced`
- 패키지 내부 체크섬: `obs_migration_2026-12-03/checksums.txt` (98개 파일)
