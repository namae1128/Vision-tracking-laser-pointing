# P / PID 카메라 추적 비교 시험

작성일: 2026-12-15. 시험 절차를 정리한 문서이며, 첫 실측 분석은 [P / PID 탐색 시험 결과](p-pid-results-2026-12-15.md)에 기록한다.

레이저를 물리적으로 제거하고 전원을 분리한 카메라 전용 시험이다. Raspberry Pi의 RDP 터미널에서 학생이 직접 실행한다.

## 1. 공통 조건

- 같은 공, 흰색 배경, 조명, 장치 위치, 시작 위치와 시연 경로를 사용한다.
- 두 모드 모두 Pan/Tilt 500~2500µs, 시작 명령 Pan 1745µs / Tilt 1855µs, 방향 Pan -1 / Tilt +1, Kp=300이다.
- 해상도 640x480, 목표 30 FPS, deadband 12px, 최대 변화율 150µs/s 등 공통 설정은 유지한다.
- PID에서만 Ki=10, Kd=5를 사용한다. 첫 탐색 시험용 값이며 최적값이나 성능 향상은 검증되지 않았다.
- 시연에 사용할 영역에서 시험한다. 바닥에 둔 공을 미리 영상 중심에 정렬하는 작업은 요구하지 않는다.

## 2. Raspberry Pi 업데이트

기존 추적 프로그램을 종료한 뒤 저장소를 갱신한다.

```bash
cd "$HOME/Vision-tracking-laser-pointing"
git pull --ff-only
mkdir -p "$HOME/vision-runtime"
cd "$HOME/vision-runtime"
```

## 3. 실행 명령

P 제어:

```bash
python3 -u "$HOME/Vision-tracking-laser-pointing/src/track_camera.py" \
  --motion --controller p --kp 300 --ki 0 --kd 0 \
  --pan-min 500 --pan-max 2500 \
  --tilt-min 500 --tilt-max 2500 \
  --pan-center 1745 --tilt-center 1855 \
  --pan-sign -1 --tilt-sign 1 \
  --duration 0
```

PID 제어:

```bash
python3 -u "$HOME/Vision-tracking-laser-pointing/src/track_camera.py" \
  --motion --controller pid --kp 300 --ki 10 --kd 5 \
  --pan-min 500 --pan-max 2500 \
  --tilt-min 500 --tilt-max 2500 \
  --pan-center 1745 --tilt-center 1855 \
  --pan-sign -1 --tilt-sign 1 \
  --duration 0
```

두 모드 모두 `CAMERA ONLY` 입력 후 영상 창을 클릭한다.

## 4. 같은 시연 경로

1. 공을 같은 시작 위치에 놓고 실제 공에 후보 원이 표시되는지 확인한다.
2. Space를 한 번 눌러 `TRACKING`을 확인한다. 이 시점을 시험 시간 0초로 잡는다.
3. 정지 10초 → 좌우 왕복 20초 → 상하 왕복 20초 → 정지 10초를 수행한다.
4. 두 시험에서 같은 끝 위치와 이동 속도를 사용한다. 좌우·상하 끝 위치를 미리 정하면 반복하기 쉽다.
5. 마지막 정지 구간에서 `s`로 저장하고 약 60초에 `q`로 종료한다. 종료 시 Tilt를 받칠 준비를 한다.
6. 중간에 lock이 풀리면 시점과 상황을 기록하고, 공이 다시 검출되었을 때 Space로 재lock한다. 시험 시간은 계속 진행하고 실패 기록도 보존한다.

`--duration 0`이므로 자동 종료되지 않는다. 처음에는 P 1회와 PID 1회를 탐색 시험으로 진행하고, 조건을 고정한 확증 비교는 가능하면 P → PID 순서로 각 3회 반복한다. 각 실행의 `Output:` 경로와 모드·회차를 메모한다.

손으로 움직이는 경로는 정확히 동일한 입력이 아니므로 이 비교는 수동 시연 조건의 근사 비교이다. 차이가 작으면 반복 편차를 함께 보고 우열을 단정하지 않는다.

## 5. 로그 비교 항목

원본은 각 실행의 `~/vision-runtime/logs/tracking/실험폴더/`에 자동 저장된다. 폴더를 통째로 보존하고 SFTP로 가져올 수 있다.

| 비교 항목 | 원본 필드 | 해석 |
|---|---|---|
| 조건 일치 | config.json | 제어기·Ki·Kd 외 공통 설정이 같은지 확인 |
| 추적 오차 | error_x_px, error_y_px, error_norm_px | 같은 이동 구간의 RMS와 마지막 정지 구간의 잔류 오차·흔들림 비교 |
| 추적 유지 | accepted, armed, state | lock 이후 유효 추적 비율과 LOST / DISARMED 발생 횟수·상실 시간 비교 |
| 구동 한계 | pan_cmd_us, tilt_cmd_us, state의 LIMIT | 500 또는 2500µs에 머문 비율 비교. 명령값이며 실제 각도 측정값은 아님 |
| 처리 성능 | fps, proc_ms | FPS 저하와 검출 처리 시간 증가 여부 확인 |
| 반복 간격 | t_s의 인접 행 차이 | 지연·간격 변동 확인. control_dt_ms는 제어에 사용한 값으로 최대 100ms 제한됨 |
| PID 작동 | pan/tilt의 p_us_s, i_us_s, d_us_s 열 | 각 보정 항과 자동 명령 변화율 확인. P 모드의 PID 항 열은 비어 있음 |

summary.json의 RMS는 accepted 프레임만 대상으로 하고 비율은 lock 대기 시간을 포함한 전체 실행 기준이다. 최종 비교는 각 실행의 첫 TRACKING 이후 같은 60초 구간을 기준으로 하며, RMS와 추적 유지 결과를 함께 판단한다. 후보 비율과 accepted 비율은 검출 정확도가 아니다.

아직 물리적 오차(mm), 실제 레이저 명중률, end-to-end latency 또는 PID 성능 향상을 측정한 것으로 기록하지 않는다.
