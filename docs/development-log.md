# Development Log

## STEP 0. Project Initialization

- Date: 2026-12-14
- Status: In Progress

### 작업 내용
- Raspberry Pi 4 기반 하드웨어 조립
- Camera Module 3 및 Pan/Tilt 구조 장착
- PCA9685 및 별도 서보 전원 구성
- GitHub Repository 생성
- 노트북 로컬 Repository Clone
- 프로젝트 개발 요구사항 정의

### 검증 결과
- 하드웨어 조립 완료
- 서보 하드웨어 동작 확인
- 소프트웨어 기반 카메라 및 서보 제어 검증 필요

### 산출물
- assets/hardware/
- README.md
- AGENTS.md

### 다음 작업
- Raspberry Pi HW/SW 환경 확인
- 카메라 영상 입력 검증
- PCA9685 및 I2C 통신 검증

---

## STEP 1. Hardware and Software Validation

- Date: 2026-12-14 ~ 2026-12-15
- Status: Software Environment Validated

### 작업 내용

- 64비트 Debian 13 기반 개발 환경 구성
- OpenCV 및 필수 Python 라이브러리 설치
- Camera Module 3 이미지 촬영 시험
- GPIO 헤더 I2C 활성화
- PCA9685 I2C 통신 검증
- Picamera2 기반 연속 영상 수신 및 FPS 측정

### 검증 결과

| 검증 항목 | 결과 | 판정 |
|---|---|---|
| Python 모듈 import | 모든 필수 모듈 정상 | PASS |
| 카메라 이미지 촬영 | 1280 × 720 | PASS |
| GPIO I2C 장치 | /dev/i2c-1 | PASS |
| PCA9685 I2C Address | 0x40 | PASS |
| PCA9685 MODE1 | 0x11 | PASS |
| Python 영상 해상도 | 640 × 480 | PASS |
| 영상 수신 시간 | 10.004 s | PASS |
| 수신 프레임 수 | 302 | PASS |
| 평균 영상 수신 FPS | 30.19 FPS | PASS |

### 결과 분석

Raspberry Pi 4에서 Picamera2를 이용하여 목표 해상도 640 × 480 및 목표 프레임 속도 30 FPS를 충족하는 영상 입력 환경을 확인하였다.

PCA9685는 I2C Bus 1의 주소 0x40에서 정상 응답하였으며, MODE1 레지스터 읽기를 통해 통신 가능 여부를 확인하였다.

실제 서보 구동 및 객체 검출을 포함한 처리 성능은 이후 단계에서 검증한다.

### 산출물

- tests/test_camera.py
- logs/camera/camera-test-result.txt
- logs/camera/python-camera-test.jpg

### 다음 작업

- OpenCV 기반 형광 노란색 공 검출
- HSV Threshold 및 원형도 기반 후보 객체 필터링
- 영상 처리 성능 측정
- 서보 모터 개별 제어 검증

---

## STEP 2. OpenCV-Based Ball Detection

- Date: 2026-12-15
- Status: Baseline Implemented and Tested

### 작업 내용

- OpenCV 기반 형광 노란색 골프공 검출 알고리즘 구현
- Gaussian Blur를 이용한 영상 노이즈 감소
- BGR-to-HSV 색 공간 변환
- HSV Thresholding을 이용한 대상 색상 분리
- Morphological Opening 및 Closing 적용
- Contour Area, Circularity 및 Fill Ratio 기반 후보 필터링
- Minimum Enclosing Circle 기반 객체 중심 및 반경 계산
- 프레임별 검출 결과 및 처리 시간 CSV 기록

### 알고리즘 설정

| Parameter | Value |
|---|---|
| Resolution | 640 × 480 |
| Target FPS | 30 |
| HSV Lower | (20, 90, 100) |
| HSV Upper | (45, 255, 255) |
| Gaussian Blur | 5 × 5 |
| Morphology Kernel | 5 × 5 |
| Minimum Area | 30 px² |
| Minimum Circularity | 0.55 |
| Minimum Fill Ratio | 0.55 |

### 실험 결과

| Metric | Result |
|---|---|
| Test Duration | 20.454 s |
| Total Frames | 602 |
| Detected Frames | 432 |
| Undetected Frames | 170 |
| Detection Rate | 71.76% |
| Average FPS | 29.43 |
| Average Detection Processing Time | 8.339 ms |
| Average Circularity | 0.8043 |

### 결과 분석

제공된 검출 결과 이미지에서 형광 노란색 골프공의 외곽선 및 중심 좌표를 정상적으로 추출하였으며, 배경에 포함된 일부 유사 색상 물체는 형태 기반 필터링으로 제외하였다.

Raspberry Pi 4에서 평균 29.43 FPS의 영상 처리 성능과 8.339 ms의 평균 객체 검출 처리 시간을 확인하였다.

전체 프레임 대비 검출 프레임 비율은 71.76%로 측정되었다. 시험 중 카메라 시야 범위를 정확히 파악하지 못한 상태에서 객체를 이동시켰으므로 객체가 시야 밖으로 벗어났을 가능성이 있다. 다만 미검출 구간의 전체 영상이 없어 정확한 원인을 확정하지 못하였다.

따라서 해당 검출률은 객체 검출 정확도와 구분하며, 추후 객체가 시야 내에 존재하는 조건에서 추가 검증이 필요하다.

### 산출물

- src/detector.py
- tests/test_detection.py
- detection.csv
- summary.txt
- Original captured images
- HSV mask images
- Object detection result images

### 다음 작업

- PCA9685 기반 서보 개별 구동 검증
- 서보 회전 방향 및 기구부 안전 범위 확인
- 카메라 기반 추적 시스템 구현 검토

---

## STEP 3. PCA9685-Based Servo Control

- Date: 2026-12-15
- Status: In Progress

### 작업 내용

- smbus2 기반 PCA9685 레지스터 직접 제어 구현
- PWM 주파수 50Hz 설정
- Pan Servo: Channel 14
- Tilt Servo: Channel 15
- 1450~1550µs 펄스 폭 기반 개별 서보 제어 시험

### 발생한 문제

Python 프로그램이 오류 없이 실행되었으나 두 서보 모터 모두 동작하지 않는 문제가 발생하였다.

### 원인 분석

PCA9685의 주요 레지스터를 읽어 소프트웨어 설정 상태를 검증하였다.

| Register | Value | Result |
|---|---|---|
| MODE1 | 0x20 | Normal |
| MODE2 | 0x04 | Normal |
| PRE_SCALE | 0x79 | Normal |
| CH14 OFF_L | 0x33 | Normal |
| CH14 OFF_H | 0x10 | Normal |
| CH15 OFF_L | 0x33 | Normal |
| CH15 OFF_H | 0x10 | Normal |

I2C 통신 및 PWM 관련 레지스터 설정에서 이상이 확인되지 않아 하드웨어 전원 공급 경로를 점검하였다.

### 문제 원인 및 해결

MB102 전원 모듈의 출력 극성과 브레드보드 전원 레일의 +, - 표시가 반대로 연결되어 있음을 확인하였다.

전원 모듈의 장착 방향 및 전원 배선을 수정하여 서보 미동작 문제를 해결하였다.

기존 Python 제어 코드는 변경하지 않았다.

### 추가 검증 예정

- Pan/Tilt 개별 구동 검증
- 펄스 폭에 따른 회전 방향 확인
- 기구부 간섭 및 전원 안정성 확인

### 산출물

- tests/test_servo.py
- PCA9685 register read results

---

## STEP 4. Configurable Servo Range and Optional PID Tracking

- Date: 2026-12-15
- Status: Software Implemented; Raspberry Pi Validation Pending

### 작업 내용

- 사용자 요청으로 Pan/Tilt 범위 인자가 500~2500µs 안에서 설정되도록 제한을 확대하였다. 기본 범위 1000~2000µs와 중심값은 유지한다.
- 기존 P 제어를 기본으로 유지하고 `--controller pid --kp ... --ki ... --kd ...` 선택 기능을 추가하였다.
- PID는 영상 중심의 정규화 오차로 PWM 변화율을 계산하며, 기존 펄스 누적 방식·12px deadband·150µs/s 변화율 제한을 유지한다.
- 축별 독립 상태, D 항 필터(시정수 0.1초), 변화율/구동 한계에서 I 항 누적 제한, 미검출·수동 해제·재lock 시 상태 초기화를 적용하였다.
- 기존 CSV 열 뒤에 제어기 모드, 제어에 사용한 dt, 자동 명령 변화율과 P/I/D 항을 추가하고 설정 및 요약에도 모드를 기록한다.
- Pi 배포 시 `src/track_camera.py`와 새 파일 `src/pid_controller.py`를 함께 전송해야 한다.

### 검증 결과

- Windows Python 3.14.3에서 하드웨어 없이 문법 검사와 PID 단위 테스트 10개를 통과하였다.
- CLI 정상 입력 9개·거부 입력 17개를 확인하고, Ki=Kd=0인 PID와 기존 P의 출력 2,400회를 비교하여 일치를 확인하였다.
- 모의 카메라·GUI·I2C 통합 시험에서 기존 P 로그의 기존 열/요약값 일치, PID lock/hold/재lock/clear, 5프레임 상실 후 해제, 자동 재lock 없음, 수동 모드와 범위 제한을 확인하였다.
- Raspberry Pi에서 확장 범위 및 PID 실구동은 아직 시험하지 않았다. PID 성능 향상이나 최적 게인은 확인되지 않았다.

### 다음 작업

- 학생이 레이저를 제거한 상태에서 시연 영역의 확장 범위 P 동작을 확인한 뒤, 같은 조건에서 PID를 비교한다.
- 첫 PID 탐색 시험 예시는 Kp=300, Ki=10, Kd=5이며, 검증된 최적값이 아니다. 원본 결과는 `~/vision-runtime/logs/tracking/`에 보존한다.
- [P / PID 비교 시험 절차](tracking-comparison.md)에 공통 설정, 실행 명령, lock 이후 60초 경로와 로그 판정 기준을 정리하였다. 실제 비교 결과는 미측정이다.
- 이후 학생의 P/PID 시험 로그를 [탐색 시험 결과](p-pid-results-2026-12-15.md)에 분석하였다. RMS 68.86/78.36px, 상실 1/0회, LIMIT 0/0회, FPS 30.02/30.02이며 이동 구간이 달라 PID 개선은 확정하지 않았다.
- 시연 준비로 제어기·게인은 유지하고, 추적 해제 안내를 강조하며 요약에 성공한 lock/상실 횟수를 추가하였다. 해당 화면·기록 수정본의 Pi 실기 검증은 미수행이다.
- 수정본의 단위 테스트 10개·구문 검사·전체 루프 모의 검사를 통과했으며, 모의 실행의 기존 CSV/요약값이 수정 전과 일치함을 확인하였다.
- 학생이 시연장의 밝은 조명에서 공의 빛 번짐을 손으로 줄이자 검출이 개선됨을 관찰하였다. 반사·과노출 영향 가능성을 기록하며 정량 효과와 정확한 광학 원인은 미확정이다. 준비하던 초점 기능은 배포하지 않고 되돌렸으며, 기존 시연 코드와 차광 조건을 유지한다.
- 이후 공 이동에 따라 반사 위치가 바뀌어 손 차광이 실용적이지 않다는 보고에 따라 [선택형 노출 보정](lighting-adjustment.md)을 추가하였다. --ev 및 [ / ] 키로 카메라 ExposureValue만 바꾸며 기존 기본값·검출·PID는 유지한다. 설정 시 추적을 해제하고 Space로 재lock한다. 실기 개선 효과는 미검증이다.
- 노출 설정 검사 4개와 기존 PID 검사 10개 및 통합 모의 검사를 통과하였다. 기본 카메라 설정·기존 로그값 일치와 실행 중 EV 조절 후 명령 보류·재lock을 확인하였다.

---
