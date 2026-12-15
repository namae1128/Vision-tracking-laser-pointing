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
PAN_CENTER_US, TILT_CENTER_US = 1500, 1500  # middle of previously tested interval
MIN_US, MAX_US = 1450, 1550  # conservative defaults, not motor specifications
ABS_MIN_US, ABS_MAX_US = 500, 2500  # input validation only, NOT verified safe travel
MANUAL_STEP_US = 5
DEADBAND = 12
MAX_RATE = 70.0  # commanded us/s


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


class CameraServo:
    """PCA9685 channels 14 and 15, camera mount only."""
    def __init__(self, bounds):
        self.bounds = bounds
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
        pulse = clamp(pulse, *self.bounds[ch])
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


def axis_step(pulse, error, half_size, direction, kp, dt, bounds):
    # P on normalized image error, interpreted as command velocity.
    e = 0.0 if abs(error) <= DEADBAND else error / half_size
    velocity = clamp(direction * kp * e, -MAX_RATE, MAX_RATE)
    return clamp(pulse + velocity * dt, *bounds)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--motion', action='store_true', help='Enable camera-only servo motion after local safety checks')
    p.add_argument('--pan-center', type=int, default=PAN_CENTER_US, help='Initial pan pulse (us)')
    p.add_argument('--tilt-center', type=int, default=TILT_CENTER_US, help='Initial tilt pulse (us)')
    for axis in ('pan', 'tilt'):
        p.add_argument(f'--{axis}-min', type=int, default=MIN_US, help='Verified lower pulse limit (us)')
        p.add_argument(f'--{axis}-max', type=int, default=MAX_US, help='Verified upper pulse limit (us)')
    p.add_argument('--center-only', action='store_true', help='Camera-only manual centering; disables automatic tracking motion')
    p.add_argument('--pan-sign', type=int, choices=(-1, 1))
    p.add_argument('--tilt-sign', type=int, choices=(-1, 1))
    p.add_argument('--kp', type=float, default=120.0, help='P velocity gain in us/s per normalized error')
    p.add_argument('--duration', type=float, default=0, help='Seconds; 0 = until Q')
    p.add_argument('--no-gui', action='store_true')
    args = p.parse_args()
    bounds = {14: (args.pan_min, args.pan_max), 15: (args.tilt_min, args.tilt_max)}
    for name, channel, center in (('pan', 14, args.pan_center), ('tilt', 15, args.tilt_center)):
        lo, hi = bounds[channel]
        if not (ABS_MIN_US <= lo < hi <= ABS_MAX_US and lo <= center <= hi):
            p.error(f'{name}: require {ABS_MIN_US} <= min < max <= {ABS_MAX_US}, and min <= center <= max')
    if args.center_only and not args.motion:
        p.error('--center-only requires --motion')
    if args.motion and not args.center_only and (args.pan_sign is None or args.tilt_sign is None):
        p.error('--motion requires explicit --pan-sign and --tilt-sign')
    if not math.isfinite(args.kp) or not 0 < args.kp <= 200 or not math.isfinite(args.duration) or args.duration < 0:
        p.error('Use 0 < kp <= 200 and duration >= 0')
    if args.motion:
        if args.no_gui:
            p.error('Motion bench test requires GUI')
        print('Remove laser physically and disconnect its power; verify cable clearance, safe servo travel and local supervision.')
        print(f'Configured pulse limits: PAN {bounds[14]} / TILT {bounds[15]} us. Only use independently verified mechanical limits.')
        print(f'Initial pulses: PAN {args.pan_center} us / TILT {args.tilt_center} us. Sudden motion possible. Support the tilt assembly when PWM is disabled.')
        if input('Type CAMERA ONLY to continue: ').strip() != 'CAMERA ONLY':
            return

    out = Path.home() / 'vision-runtime' / 'logs' / 'tracking' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    (out/'config.json').write_text(json.dumps({**vars(args), 'width': WIDTH, 'height': HEIGHT, 'target_fps': FPS,
        'pulse_bounds_us': {'pan': bounds[14], 'tilt': bounds[15]}, 'deadband_px': DEADBAND, 'max_rate_us_s': MAX_RATE}, indent=2))
    print('Output:', out)
    cam = None
    servo = None
    started = False
    start = None
    last = None
    frames = hits = 0
    error_sq = proc_sum = elapsed = 0.0
    pan, tilt = float(args.pan_center), float(args.tilt_center)
    show_mask = False
    window = 'Vision Tracking - Camera Only'
    result = 'completed'
    try:
        if not args.no_gui:
            cv2.namedWindow(window, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window, WIDTH, HEIGHT)
        cam = Picamera2()
        cam.configure(cam.create_video_configuration(main={'size': (WIDTH, HEIGHT), 'format': 'RGB888'}, controls={'FrameRate': FPS}))
        cam.start()
        started = True
        time.sleep(1)
        if args.motion:
            servo = CameraServo(bounds)
            servo.initialize()
            servo.set(14, pan)
            servo.set(15, tilt)
        start = last = time.perf_counter()
        with (out/'tracking.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['t_s','frame','detected','x_px','y_px','error_x_px','error_y_px','error_norm_px',
                             'pan_cmd_us','tilt_cmd_us','proc_ms','fps','motion_enabled'])
            while True:
                frame = cam.capture_array()
                before = time.perf_counter()
                ball, mask = detect_ball(frame)
                proc_ms = (time.perf_counter() - before)*1000
                now = time.perf_counter()
                elapsed = now-start
                dt = clamp(now-last, 0, 0.1)
                last = now
                frames += 1
                proc_sum += proc_ms
                fps = frames / max(elapsed, 0.001)
                ex = ey = err = None
                vis = frame.copy()
                cx, cy = WIDTH//2, HEIGHT//2
                cv2.drawMarker(vis,(cx,cy),(255,255,255),cv2.MARKER_CROSS,28,2)
                if ball is not None:
                    hits += 1
                    x,y = ball['x'],ball['y']
                    ex,ey = x-cx,y-cy
                    err = math.hypot(ex,ey)
                    error_sq += err*err
                    cv2.circle(vis,(x,y),max(1,round(ball['radius'])),(0,255,0),2)
                    cv2.circle(vis,(x,y),3,(0,0,255),-1)
                    cv2.line(vis,(cx,cy),(x,y),(0,255,255),1)
                    if servo is not None and not args.center_only:
                        pan = axis_step(pan,ex,cx,args.pan_sign,args.kp,dt,bounds[14])
                        tilt = axis_step(tilt,ey,cy,args.tilt_sign,args.kp,dt,bounds[15])
                        servo.set(14,pan)
                        servo.set(15,tilt)
                else:
                    x = y = ''  # No search motion: hold last command.
                state = 'DETECTED' if ball is not None else 'LOST / HOLD'
                if servo is not None and (pan in bounds[14] or tilt in bounds[15]):
                    state += ' / LIMIT'
                lines = [f'{state} | {fps:.1f} FPS | {proc_ms:.1f} ms',
                         f'Error: {ex:+d}, {ey:+d} px' if ex is not None else 'Error: N/A',
                         f'PAN {pan:.0f} us | TILT {tilt:.0f} us' if servo else 'PREVIEW ONLY - PWM OFF',
                         'J/L: pan -/+ | I/K: tilt -/+ | Q: quit' if args.center_only else 'Q: quit | S: save | M: mask']
                cv2.rectangle(vis,(0,0),(WIDTH,104),(25,25,25),-1)
                for i,line in enumerate(lines):
                    cv2.putText(vis,line,(8,20+i*24),cv2.FONT_HERSHEY_SIMPLEX,.52,(230,230,230),1,cv2.LINE_AA)
                writer.writerow([f'{elapsed:.4f}',frames,int(ball is not None),x,y,ex,ey,err,
                                 round(pan,2) if servo else '',round(tilt,2) if servo else '',f'{proc_ms:.3f}',f'{fps:.2f}',int(servo is not None)])
                if frames==1 or frames%30==0:
                    f.flush()
                if frames==1:
                    cv2.imwrite(str(out/'first-frame.jpg'),vis)
                if not args.no_gui:
                    display = cv2.hconcat([vis, cv2.cvtColor(mask,cv2.COLOR_GRAY2BGR)]) if show_mask else vis
                    cv2.imshow(window, display)
                    key = cv2.waitKey(1)&255
                    if key in (ord('q'),27):
                        break
                    if args.center_only and servo is not None and key in (ord('j'), ord('l'), ord('i'), ord('k')):
                        if key in (ord('j'), ord('l')):
                            pan = clamp(pan + (MANUAL_STEP_US if key == ord('l') else -MANUAL_STEP_US), *bounds[14])
                            servo.set(14, pan)
                        else:
                            tilt = clamp(tilt + (MANUAL_STEP_US if key == ord('k') else -MANUAL_STEP_US), *bounds[15])
                            servo.set(15, tilt)
                        print(f'PAN={pan:.0f} us, TILT={tilt:.0f} us', flush=True)
                    if key == ord('m'):
                        show_mask = not show_mask
                    if key == ord('s'):
                        cv2.imwrite(str(out/f'frame-{frames:06d}.jpg'),vis)
                        cv2.imwrite(str(out/f'frame-{frames:06d}-mask.png'),mask)
                    if cv2.getWindowProperty(window,cv2.WND_PROP_VISIBLE)<1:
                        break
                if args.duration and elapsed >= args.duration:
                    break
            if frames:
                cv2.imwrite(str(out/'last-frame.jpg'),vis)
    except KeyboardInterrupt:
        result = 'interrupted'
    except Exception:
        result = 'error'
        raise
    finally:
        if servo is not None:
            servo.close()
        if cam is not None:
            try:
                if started:
                    cam.stop()
            finally:
                cam.close()
        if not args.no_gui:
            cv2.destroyAllWindows()
        summary = {'status':result, 'motion_enabled':args.motion,'center_only':args.center_only,
                   'pan_bounds_us': bounds[14], 'tilt_bounds_us': bounds[15],
                   'final_pan_cmd_us':round(pan,2) if args.motion else None, 'final_tilt_cmd_us':round(tilt,2) if args.motion else None,
                   'frames':frames,'detected_frames':hits,
                   'duration_s':round(elapsed,4),'fps':round(frames/elapsed,2) if elapsed else None,
                   'detection_rate_pct':round(100*hits/frames,2) if frames else None,
                   'rms_image_center_error_px':round(math.sqrt(error_sq/hits),2) if hits else None,
                   'mean_detection_ms':round(proc_sum/frames,3) if frames else None}
        (out/'summary.json').write_text(json.dumps(summary,indent=2))
        print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
