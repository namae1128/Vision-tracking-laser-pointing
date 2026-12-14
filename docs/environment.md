# Hardware and Software Environment

Last Updated: 2026-12-15

## 1. Hardware Configuration

| Component | Specification |
|---|---|
| Main Board | Raspberry Pi 4 Model B Rev 1.4 |
| Memory | 4 GB (3.7 GiB usable) |
| Storage | microSD (29 GiB root filesystem) |
| Camera | Raspberry Pi Camera Module 3 (IMX708) |
| PWM Controller | PCA9685, 16-channel PWM |
| Actuator | Servo Motor × 2 |
| Mechanical Structure | 2-axis Pan/Tilt Mount |
| Pointing Device | Laser Module |
| Power Supply | Independent Raspberry Pi and servo power supplies |
| Development Target | Fluorescent Yellow Golf Ball |

## 2. Operating System

| Item | Version |
|---|---|
| OS | Debian GNU/Linux 13.8 (Trixie) |
| Kernel | 6.18.65+rpt-rpi-v8 |
| Kernel Architecture | aarch64 |
| User Space Architecture | arm64 (64-bit) |
| Python | 3.13.5 |
| pip | 25.1.1 |

기존 32비트 사용자 공간(armhf)에서 64비트 OS(arm64)로 재설치한 환경을 사용한다.

## 3. Software Libraries

| Package | Version |
|---|---|
| NumPy | 2.2.4 |
| Picamera2 | 0.3.39 |
| libcamera | 0.8.0+rpt20261104-1 |
| rpicam-apps | 1.15.0-1 |
| OpenCV | 4.10.0 |
| gpiozero | 2.0.1 |
| lgpio | 0.2.2.0 |
| smbus2 | 0.4.3 |
| PyYAML | 6.0.2 |
| i2c-tools | 4.4-2 |
| v4l-utils | 1.30.1-1 |

기존 시스템 Python 및 APT 패키지를 활용하여 개발 환경을 구성하였다.

### Python Module Import Validation

| Module | Result |
|---|---|
| cv2 | PASS |
| numpy | PASS |
| picamera2 | PASS |
| libcamera | PASS |
| smbus2 | PASS |
| gpiozero | PASS |
| lgpio | PASS |
| yaml | PASS |

프로젝트 개발에 필요한 모든 기본 Python 모듈의 import 검증을 완료하였다.

## 4. Camera Configuration

| Item | Value |
|---|---|
| Image Sensor | Sony IMX708 |
| Maximum Resolution | 4608 × 2592 |
| Interface | CSI |
| Camera API | Picamera2 / libcamera |
| Capture Format | RGB888 (BGR array for OpenCV) |
| Processing Resolution | 640 × 480 |
| Target FPS | 30 FPS |

### 4.1. Still Image Capture Test

| Item | Result |
|---|---|
| Capture Tool | rpicam-still |
| Image Resolution | 1280 × 720 |
| Image Capture | PASS |

rpicam 기반 실제 이미지 촬영을 통해 카메라 동작을 확인하였다. 촬영된 이미지에서 형광 노란색 골프공이 정상적으로 확인되었다.

### 4.2. Python Camera Streaming Test

| Item | Result |
|---|---|
| Test Script | tests/test_camera.py |
| Image Resolution | 640 × 480 |
| Target FPS | 30 FPS |
| Test Duration | 10.004 s |
| Captured Frames | 302 |
| Measured Average FPS | 30.19 FPS |
| Average Frame Interval | 33.12 ms |
| Image File Save | PASS |
| Overall Result | PASS |

Picamera2를 이용한 Python 기반 연속 영상 수신 시험을 완료하였다.

640 × 480 해상도에서 평균 30.19 FPS의 영상 수신 성능을 확인하여 목표 프레임 속도를 충족하였다.

해당 결과는 객체 검출 및 제어 알고리즘을 포함하지 않은 영상 수신 성능이며, 전체 시스템의 처리 FPS는 이후 별도로 측정한다.

## 5. Hardware Interface

### 5.1. GPIO and I2C Configuration

| Item | Value |
|---|---|
| GPIO Header I2C | Enabled |
| I2C Bus | 1 |
| I2C Device | /dev/i2c-1 |
| SDA | GPIO 2 (Physical Pin 3) |
| SCL | GPIO 3 (Physical Pin 5) |
| User Access Groups | i2c, gpio, video |

GPIO 헤더 I2C 활성화 및 장치 파일 생성을 확인하였다. 일반 사용자 권한으로 I2C 장치에 접근할 수 있음을 검증하였다.

### 5.2. PCA9685 Configuration

| Item | Value |
|---|---|
| Controller | PCA9685 |
| PWM Channels | 16 |
| I2C Address | 0x40 |
| MODE1 Register | 0x11 (Initial State) |
| I2C Device Detection | PASS |
| Register Read Test | PASS |
| PWM Frequency | TBD |
| PWM Output Validation | Pending |

i2cdetect를 이용하여 I2C Bus 1에서 PCA9685의 주소 0x40을 확인하였다.

i2cget을 이용한 MODE1 레지스터 읽기 시험에서 0x11을 반환하여 정상적인 I2C 통신을 확인하였다.

실제 PWM 출력 및 서보 구동은 이후 단계에서 검증한다.

### 5.3. Servo Configuration

| Item | Value |
|---|---|
| Number of Servos | 2 |
| Servo Model | TBD |
| Pan Servo Channel | TBD |
| Tilt Servo Channel | TBD |
| Pan Rotation Direction | TBD |
| Tilt Rotation Direction | TBD |
| Pan Angle Limits | TBD |
| Tilt Angle Limits | TBD |
| Servo Supply Voltage | TBD |
| External Power Supply | Independent |
| Common Ground | To be verified |
| Software Control Validation | Pending |

Pan/Tilt 기구부 조립을 완료하였으며, 각 서보의 연결 채널, 회전 방향 및 기구적 구동 범위는 개별 제어 시험을 통해 확인할 예정이다.

### 5.4. Laser Module

| Item | Value |
|---|---|
| Module Model | TBD |
| Safety Class | TBD |
| Mounting | Adjacent to camera |
| Safety Validation | Pending |

안전 조건 확인 전까지 레이저 전원을 물리적으로 분리하고, 객체 검출 및 추적 기능은 영상상의 가상 표시점을 이용하여 검증한다.

## 6. Development Environment

| Item | Configuration |
|---|---|
| Development Machine | Windows Laptop |
| Development Tool | VS Code |
| Target Machine | Raspberry Pi 4 |
| Remote Access | SSH |
| File Transfer | SCP |
| Version Control | Git |
| Source Distribution | GitHub |
| Programming Language | Python |
| Python Environment | System Python |
| Package Management | APT |
| AI Assistance | ChatGPT |

노트북에서 소스 코드를 작성하고 GitHub에 반영한 후, Raspberry Pi에서 git clone 또는 git pull을 통해 소스 코드를 받아 실행한다.

GitHub Repository는 소스 코드 배포, 개발 기록 및 최종 보고서 작성에 필요한 산출물 보관 목적으로 활용한다.

## 7. Validation Status

### System and Software

- [x] 64-bit OS installation
- [x] OS and kernel verification
- [x] Python environment verification
- [x] Required package installation
- [x] Python module import verification

### Camera

- [x] Camera sensor detection
- [x] Camera still image capture
- [x] Python camera streaming verification
- [x] Camera capture FPS measurement
- [x] Captured image file save verification

### GPIO and PWM Controller

- [x] GPIO header I2C activation
- [x] I2C device and user permission verification
- [x] PCA9685 I2C address detection
- [x] PCA9685 register read verification
- [ ] PCA9685 PWM output verification

### Servo and Safety

- [ ] Servo model and channel verification
- [ ] Servo power supply verification
- [ ] Common ground verification
- [ ] Individual servo software control verification
- [ ] Servo direction and mechanical limit verification
- [ ] Laser safety verification

## 8. Environment and Validation Records

### Initial Environment

- [Initial Environment Summary](../logs/environment/2026-12-14-rpi4-baseline.md)
- [Initial Environment Raw Log](../logs/environment/2026-12-14-rpi4-baseline.txt)

### Hardware and Software Validation

- [GPIO I2C Activation Log](../logs/environment/2026-12-14-i2c-enabled.txt)
- [Camera Still Image Test](../assets/screenshots/01-camera-capture-test.jpg)
- [Python Camera Test Script](../tests/test_camera.py)
- [Python Camera Test Result](../logs/camera/camera-test-result.txt)
- [Python Camera Captured Image](../logs/camera/python-camera-test.jpg)

추가적인 환경 변경 및 하드웨어 검증 결과는 본 문서에 반영하며, 원본 로그 및 시험 결과는 logs/ 디렉터리에 보관한다.