#!/usr/bin/env python3
"""Camera-only ball tracking demo. Physically remove the laser before use."""
import argparse
import csv
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
from picamera2 import Picamera2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.detector import detect_ball

WIDTH, HEIGHT, FPS = 640, 480, 30
PAN_CENTER_US, TILT_CENTER_US = 1525, 1540  # provisional offsets, verify on camera-only mount
MIN_US, MAX_US = 1450, 1550  # only the previously tested interval
MANUAL_STEP_US = 5
DEADBAND = 12
MAX_RATE = 70.0  # commanded us/s


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


class CameraServo:
    """PCA9685 channels 14 and 15, camera mount only."""
    def __init__(self):
        from smbus2 import SMBus
        self.bus = SMBus(1)
        self.address = 0x40
        self.last = {}

    def initialize(self):
        for ch in (14, 15):
            self.disable(ch)
        self.bus.write_byte_data(self.address, 0x00, 0x10)
        self.bus.write_byte_data(self.address, 0x01, 0x04)
        self.bus.write_byte_data(self.address, 0xFE, 121)
        self.bus.write_byte_data(self.address, 0x00, 0x20)
        time.sleep(0.01)
        self.bus.write_byte_data(self.address, 0x00, 0xA0)

    def set(self, ch, pulse):
        pulse = clamp(pulse, MIN_US, MAX_US)
        ticks = round(pulse * 25_000_000 / (122 * 1_000_000))
        if self.last.get(ch) != ticks:
            self.bus.write_i2c_block_data(self.address, 0x06 + 4*ch,
                                          [0, 0, ticks & 255, (ticks >> 8) & 15])
            self.last[ch] = ticks

    def disable(self, ch):
        self.bus.write_byte_data(self.address, 0x09 + 4*ch, 0x10)
        self.last.pop(ch, None)

    def close(self):
        try:
            for ch in (14, 15):
                try:
                    self.disable(ch)
                except OSError as exc:
                    print(f'WARNING: PWM disable CH{ch} failed: {exc}', file=sys.stderr)
        finally:
            self.bus.close()


def axis_step(pulse, error, half_size, direction, kp, dt):
    # P on normalized image error, interpreted as command velocity.
    e = 0.0 if abs(error) <= DEADBAND else error / half_size
    velocity = clamp(direction * kp * e, -MAX_RATE, MAX_RATE)
    return clamp(pulse + velocity * dt, MIN_US, MAX_US)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--motion', action='store_true', help='Enable camera-only servo motion after local safety checks')
    p.add_argument('--pan-center', type=int, default=PAN_CENTER_US, help='Initial pan pulse (us)')
    p.add_argument('--tilt-center', type=int, default=TILT_CENTER_US, help='Initial tilt pulse (us)')
    p.add_argument('--center-only', action='store_true', help='Camera-only manual centering; disables automatic tracking motion')
    p.add_argument('--pan-sign', type=int, choices=(-1, 1))
    p.add_argument('--tilt-sign', type=int, choices=(-1, 1))
    p.add_argument('--kp', type=float, default=120.0, help='P velocity gain in us/s per normalized error')
    p.add_argument('--duration', type=float, default=0, help='Seconds; 0 = until Q')
    p.add_argument('--no-gui', action='store_true')
    args = p.parse_args()
    if not all(MIN_US <= value <= MAX_US for value in (args.pan_center, args.tilt_center)):
        p.error(f'Center pulses must be within the tested {MIN_US}..{MAX_US} us range')
    if args.center_only and not args.motion:
        p.error('--center-only requires --motion')
    if args.motion and not args.center_only and (args.pan_sign is None or args.tilt_sign is None):
        p.error('--motion requires explicit --pan-sign and --tilt-sign')