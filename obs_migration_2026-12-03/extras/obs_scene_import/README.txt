이 폴더의 NONAME_햄스터_V3_OBS.json 은 장면 컬렉션 수동 가져오기용 백업입니다.

- 원본 PC의 장면 구성과 소스 설정을 그대로 담고 있습니다.
- 파일 안의 장면 자산 경로는 원본 PC 기준(C:/Users/a/Downloads/...)입니다.
- 일반 마이그레이션에서는 restore_obs.ps1 이 활성 장면 컬렉션과 경로를
  자동으로 복원하므로 이 파일을 직접 가져올 필요가 없습니다.
- OBS가 장면 컬렉션을 인식하지 못하는 비상 상황에서만 사용하세요.
  이 경우 OBS에서 가져온 뒤 각 이미지/영상 소스의 파일 경로를
  %USERPROFILE%\Downloads\OBS_Migration_Assets 로 다시 지정해야 합니다.
