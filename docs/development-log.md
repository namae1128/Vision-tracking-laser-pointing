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