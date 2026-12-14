# Hardware and Software Environment

Last Updated: 2026-12-14

## 1. Hardware Configuration

| Component | Specification |
|---|---|
| Main Board | Raspberry Pi 4 Model B Rev 1.4 |
| Memory | 4 GB (3.7 GiB usable) |
| Storage | 32 GB microSD |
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

기존 32비트 사용자 공간에서 64비트 OS로 재설치한 환경을 사용한다.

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

기존 시스템 Python 및 APT 패키지를 활용하여 개발한다. 패키지 버전은 설치 및 import 검증 후 갱신한다.

## 4. Camera Configuration

| Item | Value |
|---|---|
| Image Sensor | Sony IMX708 |
| Maximum Resolution | 4608 × 2592 |
| Interface | CSI |
| Camera API | Picamera2 / libcamera |
| Still Image Test | 1280 × 720, Passed |
| Planned Processing Resolution | 640 × 480 |
| Target Processing FPS | 30 FPS |

rpicam 기반 실제 이미지 촬영을 통해 카메라 동작을 확인하였다. 촬영된 이미지에서 형광 노란색 골프공을 확인하였다.

Python 기반 연속 프레임 수신 및 실제 처리 FPS는 추가 검증 예정이다.

## 5. Hardware Interface

| Item | Value |
|---|---|
| GPIO Header I2C | Enabled |
| I2C Bus | 1 |
| I2C Device | /dev/i2c-1 |
| SDA | GPIO 2 (Physical Pin 3) |
| SCL | GPIO 3 (Physical Pin 5) |
| PCA9685 Address | 0x40 |
| PCA9685 MODE1	| 0x11 (Initial State) |
| Python Camera Streaming |	Passed |
| Processing Resolution | 640 × 480 |
| Camera Capture FPS | 30.19 FPS |
| Python Library Import	| All Passed |
| PCA9685 Communication | Passed |
| Pan Servo Channel | TBD |
| Tilt Servo Channel | TBD |
| Servo Supply Voltage | TBD |
| Common Ground | To be verified |

GPIO 헤더 I2C 활성화 및 장치 파일 생성을 확인하였다. 현재 사용자는 i2c, gpio, video 그룹에 포함되어 있다.

## 6. Development Environment

- Development Machine: Windows Laptop
- Development Tool: VS Code
- Remote Access: SSH
- File Transfer: SCP
- Source Distribution: GitHub
- Programming Language: Python
- AI Assistance: ChatGPT

## 7. Validation Status

- [x] 64-bit OS installation
- [x] OS and kernel verification
- [x] Python environment verification
- [x] Camera sensor detection
- [x] Camera still image capture
- [x] GPIO header I2C activation
- [x] I2C device and user