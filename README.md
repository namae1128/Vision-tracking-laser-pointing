# Vision Tracking & Laser Pointing System

## 1. Project Overview

본 프로젝트는 실시간 카메라 영상에서 움직이는 공을 검출하고, Pan/Tilt 2축 서보 모터를 제어하여 객체를 추적하는 임베디드 비전 시스템을 구현하는 것을 목표로 한다.

OpenCV 기반 객체 검출과 PID 기반 서보 제어를 적용하여 안정적이고 부드러운 추적 성능을 확보하고, 추적 오차 및 영상 처리 성능을 정량적으로 분석한다.

레이저 포인팅 기능은 과목에서 허용하는 안전 조건을 충족하는 경우에만 검증하며, 초기 개발 및 시험은 레이저를 비활성화한 상태에서 수행한다.

- **Course:** Embedded System Design
- **Semester:** 2026-2
- **Difficulty:** Expert
- **Target:** Tennis Ball / Fluorescent Yellow Golf Ball

## 2. Project Objectives

- OpenCV 기반 실시간 객체 검출
- Pan/Tilt 2축 서보 모터 제어
- PID 기반 폐루프 객체 추적
- 추적 안정성 및 응답 성능 개선
- 추적 오차와 영상 처리 성능 측정
- ROS 2 및 Machine Learning 적용 검토

## 3. Hardware Configuration

| Component | Description |
|---|---|
| Raspberry Pi 4 | Main computing and control platform |
| Raspberry Pi Camera Module 3 | Real-time image acquisition |
| PCA9685 | I2C-based PWM controller |
| Servo Motor × 2 | Pan/Tilt motion control |
| Pan/Tilt Mount | Two-axis mechanical structure |
| Laser Module | Visual pointing module |
| Breadboard & GPIO Extension | Hardware interface |
| External Power Supply | Independent servo power supply |
| Fluorescent Yellow Golf Ball | Tracking target for development |

### Hardware Prototype

![Overall Hardware Configuration](assets/hardware/01-system-overview.jpg)

![GPIO and Power Configuration](assets/hardware/02-gpio-power.jpg)

![PWM Controller and Pan-Tilt Assembly](assets/hardware/03-pca9685-pan-tilt.jpg)

![Camera and Pointing Module](assets/hardware/04-camera-laser-mount.jpg)

## 4. System Architecture

    Camera
       ↓
    Image Acquisition
       ↓
    OpenCV Object Detection
       ↓
    Tracking Error Estimation
       ↓
    PID Controller
       ↓
    PCA9685 PWM Controller
       ↓
    Pan/Tilt Servo Motors

## 5. Software Environment

- Debian 13
- Python 3
- OpenCV
- NumPy
- I2C / PCA9685 Interface
- ROS 2 (Planned)
- Machine Learning Framework (Optional)

실제 운영체제 및 라이브러리 버전은 환경 검증 이후 기록한다.

## 6. Performance Evaluation

| Metric | Unit |
|---|---|
| Tracking Error RMS | px |
| Physical Tracking Error RMS | mm |
| Hit Rate | % |
| Processing FPS | FPS |
| Processing Time | ms |
| End-to-End Latency | ms |
| Detection Failure Rate | % |
| Control Loop Interval | ms |

측정 가능한 지표부터 단계적으로 검증하며, 실제 측정값과 원본 로그를 보관한다.

## 7. Development Progress

- [x] Hardware assembly
- [x] GitHub repository initialization
- [ ] Hardware and software environment validation
- [ ] Camera image acquisition
- [ ] Pan/Tilt servo validation
- [ ] OpenCV object detection
- [ ] Baseline tracking control
- [ ] PID control implementation
- [ ] Performance evaluation
- [ ] ROS 2 integration (Optional)
- [ ] Machine learning integration (Optional)
- [ ] Final demonstration

## 8. Repository Structure

    src/                 Application source code
    hw/                  Hardware interface and safety
    config/              Configuration files
    tests/               Validation and test scripts
    tools/               Log validation and analysis
    logs/                Experimental results
    docs/                Development documentation
    assets/              Images and visualization
    AGENTS.md            Development guidelines
    handoff.md           Current status and next steps

## 9. Development Documentation

- [Development Guidelines](AGENTS.md)
- [Current Development Status](handoff.md)
- [Development Log](docs/development-log.md)
- [AI Usage Log](docs/ai-usage.md)
- [Hardware and Software Environment](docs/environment.md)
- [P / PID Tracking Comparison](docs/tracking-comparison.md)
- [Meeting Notes](docs/meeting-notes/)
- [Retrospective](docs/retrospective.md)

## 10. References

- [ESD 2026 Agent Workflow](https://yongsoojoo.github.io/esd2026-agent-workflow/)
- [Vision Tracking Project Guidelines](https://yongsoojoo.github.io/esd2026-agent-workflow/topics.html)
- [OpenCV Documentation](https://docs.opencv.org/)
- [Raspberry Pi Documentation](https://www.raspberrypi.com/documentation/)

## 11. Project Status

Under development.

Implementation details, execution instructions, and experimental results will be updated as development progresses.
