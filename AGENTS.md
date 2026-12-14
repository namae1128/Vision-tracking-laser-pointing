# Vision Tracking & Laser Pointing System

## 1. Project Objective

- 실시간 카메라 영상에서 형광 노란색 공을 검출하고 추적한다.
- Pan/Tilt 2축 서보 모터를 PID 방식으로 제어한다.
- 안정적이고 부드러운 객체 추적을 구현한다.
- 기본 기능 완성 이후 ROS 2 및 Machine Learning 적용을 검토한다.

## 2. Hardware Environment

- Raspberry Pi 4
- Debian 13
- Raspberry Pi Camera Module v3
- PCA9685 PWM Controller
- Pan/Tilt Servo Motors
- Independent Servo Power Supply
- Laser Pointer Module
- Fluorescent Yellow Golf Ball

## 3. Development Principles

- 하드웨어와 소프트웨어 기능을 단계별로 검증한다.
- 정상 동작이 확인된 버전은 Git으로 관리한다.
- 한 번에 하나의 주요 변수만 변경하여 시험한다.
- 설정값과 실제 측정 결과를 구분한다.
- 보정 및 좌표 변환 로직을 한 모듈에서 관리한다.
- 확인하지 않은 결과를 성공으로 기록하지 않는다.
- 최종 기술적 의사결정과 검증은 학생 본인이 수행한다.

## 4. Safety

- 구동 명령은 학생이 장치 옆에서 직접 실행한다.
- 서보의 각도 및 이동 한계를 설정한다.
- 개발 중 레이저 전원을 분리하고 LED 또는 가상 표시점으로 시험한다.
- 레이저 사용은 과목 안전 공지에서 허용한 장치와 통제된 환경으로 제한한다.
- 안전 조건을 확인할 수 없는 상태에서는 레이저를 사용하지 않는다.

## 5. Measurement

다음 지표를 측정하고 원본 데이터를 보관한다.

- Tracking Error RMS (px)
- Physical Tracking Error RMS (mm)
- Hit Rate (%)
- Processing FPS
- Processing Time (ms)
- End-to-End Latency (ms)
- Detection Failure Rate (%)
- Control Loop Interval (ms)

성능 비교는 동일한 입력 및 공통 설정에서 수행한다. 탐색 실험과 확증 실험을 구분하며, 확증 실험은 가능한 경우 3회 이상 반복한다.

## 6. Documentation

- 개발 단계별 작업 내용과 검증 결과를 기록한다.
- 실험 CSV 원본, 설정 파일, 사진, 실행 화면 및 영상을 보관한다.
- AI에 요청한 작업과 학생이 직접 검증한 내용을 기록한다.
- 오류가 발생한 시험도 원인과 함께 보존한다.
- 보고서의 모든 정량적 결과는 원본 로그로 확인할 수 있어야 한다.

## 7. Development Priority

1. Camera and Servo Validation
2. Object Detection
3. Closed-loop Tracking
4. PID Control
5. Performance Measurement
6. ROS 2 Integration
7. Machine Learning
8. Final Demonstration and Report
