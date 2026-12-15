#!/usr/bin/env python3
"""Camera-only tracking demonstration. Remove laser physically and disconnect power."""
import argparse
import csv
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .camera_settings import exposure_controls
    from .pid_controller import PIDAxis
else:
    from camera_settings import exposure_controls
    from pid_controller import PIDAxis

WIDTH, HEIGHT, FPS = 640, 480, 30
HEADER = 124
DEADBAND = 12
MAX_RATE = 150.0
MANUAL_STEP_US = 20
LOWER_HSV = np.array([20, 90, 100], dtype=np.uint8)
UPPER_HSV = np.array([45, 255, 255], dtype=np.uint8)
KERNEL = np.ones((5, 5), np.uint8)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def detect_candidates(frame, min_radius=10.0, min_circularity=0.68, min_fill=0.65):
    hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, LOWER_HSV, UPPER_HSV)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, KERNEL)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, KERNEL)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for contour in contours:
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        if area < 30 or perimeter <= 0:
            continue
        (x, y), radius = cv2.minEnclosingCircle(contour)
        if radius < min_radius:
            continue
        circularity = 4 * math.pi * area / (perimeter * perimeter)
        fill = area / (math.pi * radius * radius)
        if circularity < min_circularity or fill < min_fill:
            continue
        candidates.append(dict(x=int(round(x)), y=int(round(y)), radius=float(radius),
                               area=float(area), circularity=float(circularity), fill=float(fill)))
    return candidates, mask


def distance(a, b):
    return math.hypot(a['x'] - b['x'], a['y'] - b['y'])


def compatible(a, b):
    ratio = a['radius'] / max(b['radius'], 1e-6)
    return 0.55 <= ratio <= 1.8 and distance(a, b) <= min(100.0, max(30.0, 1.5*b['radius']))


class TargetGate:
    """Manual acquisition; no unattended reacquisition after a sustained loss."""
    def __init__(self, confirm_frames=5, lost_frames=5):
        self.confirm_frames = confirm_frames
        self.lost_frames = lost_frames
        self.reset()

    def reset(self):
        self.armed = False
        self.previous = None
        self.proposal = None
        self.streak = 0
        self.misses = 0

    def observe(self, candidates):
        self.proposal = None
        if self.armed:
            matches = [c for c in candidates if compatible(c, self.previous)]
            if matches:
                self.proposal = min(matches, key=lambda c: distance(c, self.previous))
                self.previous = self.proposal
                self.misses = 0
                return self.proposal, 'TRACKING'
            self.misses += 1
            if self.misses >= self.lost_frames:
                self.reset()
                return None, 'LOST / DISARMED'
            return None, 'LOST / HOLD'
        center = dict(x=WIDTH/2, y=HEIGHT/2)
        # In preview, prefer the object nearest the center. The operator verifies it.
        if not candidates:
            self.previous = None
            self.streak = 0
            return None, 'NO CANDIDATE / HOLD'
        self.proposal = min(candidates, key=lambda c: distance(c, center))
        self.streak = self.streak + 1 if self.previous and compatible(self.proposal, self.previous) else 1
        self.previous = self.proposal
        return None, ('READY / SPACE TO LOCK' if self.streak >= self.confirm_frames else 'CHECKING / HOLD')

    def arm(self):
        if self.proposal is not None and self.streak >= self.confirm_frames:
            self.armed = True
            self.previous = self.proposal
            self.misses = 0
            return True
        return False


class CameraServo:
    def __init__(self, bounds):
        from smbus2 import SMBus
        self.bus = SMBus(1)
        self.bounds = bounds
        self.address = 0x40
        self.last = {}

    def disable(self, ch):
        self.bus.write_byte_data(self.address, 0x09 + 4*ch, 0x10)
        self.last.pop(ch, None)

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

    def close(self):
        try:
            for ch in (14, 15):
                try:
                    self.disable(ch)
                except OSError as exc:
                    print(f'WARNING: disable CH{ch} failed: {exc}', file=sys.stderr)
        finally:
            self.bus.close()


def axis_step(pulse, error, half_size, direction, kp, dt, bounds):
    e = 0.0 if abs(error) <= DEADBAND else error / half_size
    velocity = clamp(direction * kp * e, -MAX_RATE, MAX_RATE)
    return clamp(pulse + velocity * dt, *bounds)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--motion', action='store_true', help='Enable camera-only servo commands; requires SPACE to start tracking')
    p.add_argument('--center-only', action='store_true', help='Manual camera motion only')
    p.add_argument('--pan-center', type=int, default=1745)
    p.add_argument('--tilt-center', type=int, default=1855)
    for axis in ('pan', 'tilt'):
        p.add_argument(f'--{axis}-min', type=int, default=1000)
        p.add_argument(f'--{axis}-max', type=int, default=2000)
    p.add_argument('--pan-sign', type=int, choices=(-1, 1), default=-1)
    p.add_argument('--tilt-sign', type=int, choices=(-1, 1), default=1)
    p.add_argument('--controller', choices=('p', 'pid'), default='p', help='Tracking controller; default preserves existing P control')
    p.add_argument('--kp', type=float, default=180.0)
    p.add_argument('--ki', type=float, default=0.0, help='Integral gain for --controller pid')
    p.add_argument('--kd', type=float, default=0.0, help='Derivative gain for --controller pid')
    p.add_argument('--ev', type=float, default=0.0, help='Exposure compensation in stops; negative values darken the image')
    p.add_argument('--min-radius', type=float, default=10.0)
    p.add_argument('--min-circularity', type=float, default=0.68)
    p.add_argument('--min-fill', type=float, default=0.65)
    p.add_argument('--duration', type=float, default=0)
    p.add_argument('--no-gui', action='store_true')
    args = p.parse_args()
    bounds = {14:(args.pan_min,args.pan_max),15:(args.tilt_min,args.tilt_max)}
    for name, ch, center in (('pan',14,args.pan_center),('tilt',15,args.tilt_center)):
        lo, hi = bounds[ch]
        if not (500 <= lo < hi <= 2500 and lo <= center <= hi):
            p.error(f'{name}: use interval 500..2500 us and center within bounds')
    if args.center_only and not args.motion:
        p.error('--center-only requires --motion')
    if args.motion and args.no_gui:
        p.error('Motion requires a locally supervised GUI')
    if not all(math.isfinite(v) for v in (args.kp,args.ki,args.kd,args.ev,args.min_radius,args.min_circularity,args.min_fill,args.duration)) or not (0 < args.kp <= 400 and 0 <= args.ki <= 400 and 0 <= args.kd <= 400 and -8 <= args.ev <= 8 and 5 <= args.min_radius <= 100 and 0 < args.min_circularity <= 1 and 0 < args.min_fill <= 1 and args.duration >= 0):
        p.error('Invalid gain, detection threshold or duration')
    if args.controller == 'p' and (args.ki or args.kd):
        p.error('--ki and --kd require --controller pid')
    if args.motion:
        print('Physically remove laser and disconnect its power. Check cable clearance, travel and power. Initial servo motion is possible. Support tilt when PWM is disabled.')
        if input('Type CAMERA ONLY to continue: ').strip() != 'CAMERA ONLY':
            return
    from picamera2 import Picamera2
    out = Path.home()/'vision-runtime'/'logs'/'tracking'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    gate = TargetGate()
    pan_pid = PIDAxis(args.kp,args.ki,args.kd,deadband_px=DEADBAND,max_rate_us_s=MAX_RATE)
    tilt_pid = PIDAxis(args.kp,args.ki,args.kd,deadband_px=DEADBAND,max_rate_us_s=MAX_RATE)
    (out/'config.json').write_text(json.dumps({**vars(args),'width':WIDTH,'height':HEIGHT,'target_fps':FPS,
        'deadband_px':DEADBAND,'max_rate_us_s':MAX_RATE,'confirm_frames':gate.confirm_frames,'lost_frames':gate.lost_frames,
        'hsv_lower':LOWER_HSV.tolist(),'hsv_upper':UPPER_HSV.tolist(),'manual_acquisition':True,
        'pid_derivative_tau_s':pan_pid.derivative_tau_s},indent=2))
    print('Output:',out,flush=True)
    cam = servo = None
    ev = args.ev
    exposure_events = []
    started = False
    frames = raw_hits = accepted_hits = 0
    successful_locks = target_loss_events = 0
    elapsed = proc_sum = error_sq = 0.0
    pan, tilt = float(args.pan_center),float(args.tilt_center)
    show_mask = False
    result = 'completed'
    window = 'Vision Tracking v4 - Camera Only'
    try:
        if not args.no_gui:
            cv2.namedWindow(window,cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window,WIDTH,HEIGHT+HEADER)
        cam = Picamera2()
        camera_controls = {'FrameRate':FPS}
        if ev != 0:
            camera_controls.update(exposure_controls(cam,ev))
        cam.configure(cam.create_video_configuration(main={'size':(WIDTH,HEIGHT),'format':'RGB888'},controls=camera_controls))
        cam.start()
        started = True
        time.sleep(1)
        if args.motion:
            servo = CameraServo(bounds)
            servo.initialize()
            servo.set(14,pan)
            servo.set(15,tilt)
        start = last = time.perf_counter()
        with (out/'tracking.csv').open('w',newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['t_s','frame','candidates','state','armed','accepted','candidate_x','candidate_y','candidate_radius','candidate_circularity','candidate_fill','error_x_px','error_y_px','error_norm_px','pan_cmd_us','tilt_cmd_us','proc_ms','fps',
                             'controller','control_dt_ms','pan_rate_us_s','tilt_rate_us_s','pan_p_us_s','pan_i_us_s','pan_d_us_s','tilt_p_us_s','tilt_i_us_s','tilt_d_us_s','exposure_compensation_ev'])
            while True:
                frame = cam.capture_array()
                before = time.perf_counter()
                candidates,mask = detect_candidates(frame,args.min_radius,args.min_circularity,args.min_fill)
                ball,state = gate.observe(candidates)
                if state == 'LOST / DISARMED':
                    target_loss_events += 1
                if ball is None:
                    pan_pid.reset()
                    tilt_pid.reset()
                now = time.perf_counter()
                proc_ms = (now-before)*1000
                dt = clamp(now-last,0,0.1)
                last = now
                elapsed = now-start
                frames += 1
                raw_hits += bool(candidates)
                proc_sum += proc_ms
                fps = frames/max(elapsed,0.001)
                ex = ey = err = None
                pan_rate = tilt_rate = 0.0
                if ball is not None:
                    accepted_hits += 1
                    ex,ey = ball['x']-WIDTH//2,ball['y']-HEIGHT//2
                    err = math.hypot(ex,ey)
                    error_sq += err*err
                    if servo is not None and not args.center_only:
                        previous_pan,previous_tilt = pan,tilt
                        if args.controller == 'pid':
                            pan = pan_pid.step(pan,ex,WIDTH/2,args.pan_sign,dt,bounds[14])
                            tilt = tilt_pid.step(tilt,ey,HEIGHT/2,args.tilt_sign,dt,bounds[15])
                        else:
                            pan = axis_step(pan,ex,WIDTH/2,args.pan_sign,args.kp,dt,bounds[14])
                            tilt = axis_step(tilt,ey,HEIGHT/2,args.tilt_sign,args.kp,dt,bounds[15])
                        if dt > 0:
                            pan_rate = (pan-previous_pan)/dt
                            tilt_rate = (tilt-previous_tilt)/dt
                        servo.set(14,pan)
                        servo.set(15,tilt)
                # No valid observation: no new automatic command.
                vis = frame.copy()
                cv2.drawMarker(vis,(WIDTH//2,HEIGHT//2),(255,255,255),cv2.MARKER_CROSS,28,2)
                for c in candidates:
                    cv2.circle(vis,(c['x'],c['y']),round(c['radius']),(0,130,255),1)
                proposal = gate.proposal
                if proposal is not None:
                    color = (0,255,0) if ball is not None else (0,255,255)
                    pos = (proposal['x'],proposal['y'])
                    cv2.circle(vis,pos,round(proposal['radius']),color,2)
                    cv2.circle(vis,pos,3,color,-1)
                    cv2.putText(vis,f"r={proposal['radius']:.1f} C={proposal['circularity']:.2f}",
                                (max(0,min(WIDTH-170,pos[0]-30)),max(16,pos[1]-round(proposal['radius'])-5)),cv2.FONT_HERSHEY_SIMPLEX,.45,color,1,cv2.LINE_AA)
                if ball is not None:
                    cv2.line(vis,(WIDTH//2,HEIGHT//2),(ball['x'],ball['y']),(0,255,255),1)
                if args.center_only:
                    state = 'MANUAL / AUTO OFF'
                if servo is not None and (pan in bounds[14] or tilt in bounds[15]):
                    state += ' / LIMIT'
                header = np.full((HEADER,WIDTH,3),25,dtype=np.uint8)
                error_line = f'Error: {ex:+d}, {ey:+d} px' if ex is not None else 'Error: N/A | no automatic update'
                tracking_off = not args.center_only and not gate.armed
                if tracking_off:
                    error_line = 'TRACKING OFF - show ball, then SPACE to lock'
                lines = [f'{state} | {args.controller.upper()} | {fps:.1f} FPS | {proc_ms:.1f} ms',
                         f'Candidates: {len(candidates)} | Confirm: {min(gate.streak,gate.confirm_frames)}/{gate.confirm_frames} | Miss: {gate.misses}',
                         error_line,
                         (f'PAN {pan:.0f} us | TILT {tilt:.0f} us' if servo is not None else 'PREVIEW ONLY - PWM OFF') + f' | EV {ev:+.1f}',
                         'J/L: pan -/+ | I/K: tilt -/+ | [ ]: EV | Q: quit' if args.center_only else 'SPACE: lock/hold | X: clear | [ ]: EV | M: mask | S: save | Q: quit']
                for i,line in enumerate(lines):
                    color = (0,210,255) if i == 2 and tracking_off else (230,230,230)
                    cv2.putText(header,line,(8,20+24*i),cv2.FONT_HERSHEY_SIMPLEX,.48,color,1,cv2.LINE_AA)
                display = cv2.vconcat([header,vis])
                pid_terms = [round(term,4) for controller in (pan_pid,tilt_pid)
                             for term in (controller.p_term,controller.i_term,controller.d_term)] if args.controller == 'pid' else ['']*6
                writer.writerow([f'{elapsed:.4f}',frames,len(candidates),state,int(gate.armed),int(ball is not None),
                                 proposal['x'] if proposal else '',proposal['y'] if proposal else '',
                                 proposal['radius'] if proposal else '',proposal['circularity'] if proposal else '',proposal['fill'] if proposal else '',ex,ey,err,
                                 round(pan,2) if servo is not None else '',round(tilt,2) if servo is not None else '',f'{proc_ms:.3f}',f'{fps:.2f}',
                                 args.controller,f'{dt*1000:.3f}',round(pan_rate,4),round(tilt_rate,4),*pid_terms,ev])
                if frames == 1 or frames % 30 == 0:
                    f.flush()
                if frames == 1:
                    cv2.imwrite(str(out/'first-frame.jpg'),display)
                if not args.no_gui:
                    if show_mask:
                        mask_panel = cv2.copyMakeBorder(cv2.cvtColor(mask,cv2.COLOR_GRAY2BGR),HEADER,0,0,0,cv2.BORDER_CONSTANT,value=(25,25,25))
                        cv2.imshow(window,cv2.hconcat([display,mask_panel]))
                    else:
                        cv2.imshow(window,display)
                    key = cv2.waitKey(1)&255
                    if key in (ord('q'),27):
                        break
                    if key in (ord('['),ord(']')):
                        gate.reset()
                        pan_pid.reset()
                        tilt_pid.reset()
                        requested_ev = clamp(ev + (-0.5 if key == ord('[') else 0.5),-8.0,8.0)
                        try:
                            cam.set_controls(exposure_controls(cam,requested_ev))
                            ev = requested_ev
                            exposure_events.append({'t_s':round(elapsed,4),'frame':frames,'ev':ev})
                            print(f'EXPOSURE {ev:+.1f} EV: check image, then SPACE to lock',flush=True)
                        except (ValueError,RuntimeError,OSError) as exc:
                            exposure_events.append({'t_s':round(elapsed,4),'frame':frames,'requested_ev':requested_ev,'error':str(exc)})
                            print(f'Exposure change failed: {exc}; tracking is held',file=sys.stderr,flush=True)
                    if key == ord('x'):
                        gate.reset()
                        pan_pid.reset()
                        tilt_pid.reset()
                    if key == 32 and not args.center_only:
                        if gate.armed:
                            gate.reset()
                            pan_pid.reset()
                            tilt_pid.reset()
                            print('HOLD: operator stopped tracking',flush=True)
                        elif gate.arm():
                            successful_locks += 1
                            pan_pid.reset()
                            tilt_pid.reset()
                            print('LOCK: operator confirmed camera target',flush=True)
                        else:
                            print('No stable candidate to lock',flush=True)
                    if args.center_only and servo is not None and key in (ord('j'),ord('l'),ord('i'),ord('k')):
                        if key in (ord('j'),ord('l')):
                            pan = clamp(pan + (MANUAL_STEP_US if key == ord('l') else -MANUAL_STEP_US),*bounds[14])
                            servo.set(14,pan)
                        else:
                            tilt = clamp(tilt + (MANUAL_STEP_US if key == ord('k') else -MANUAL_STEP_US),*bounds[15])
                            servo.set(15,tilt)
                        print(f'PAN={pan:.0f} us TILT={tilt:.0f} us',flush=True)
                    if key == ord('m'):
                        show_mask = not show_mask
                    if key == ord('s'):
                        prefix = out/f'frame-{frames:06d}'
                        cv2.imwrite(str(prefix)+'-display.jpg',display)
                        cv2.imwrite(str(prefix)+'-raw.jpg',frame)
                        cv2.imwrite(str(prefix)+'-mask.png',mask)
                    if cv2.getWindowProperty(window,cv2.WND_PROP_VISIBLE)<1:
                        break
                if args.duration and elapsed >= args.duration:
                    break
            if frames:
                cv2.imwrite(str(out/'last-frame.jpg'),display)
    except KeyboardInterrupt:
        result = 'interrupted'
    except Exception:
        result = 'error'
        raise
    finally:
        try:
            if servo is not None:
                servo.close()
        finally:
            if cam is not None:
                try:
                    if started:
                        cam.stop()
                finally:
                    cam.close()
            if not args.no_gui:
                cv2.destroyAllWindows()
            summary = {'status':result,'motion_enabled':args.motion,'controller':args.controller,'frames':frames,'candidate_frames':raw_hits,'accepted_frames':accepted_hits,
                       'successful_locks':successful_locks,'target_loss_events':target_loss_events,
                       'exposure_compensation_ev':ev,'exposure_events':exposure_events,
                       'duration_s':round(elapsed,4),'fps':round(frames/elapsed,2) if elapsed else None,
                       'candidate_rate_pct':round(100*raw_hits/frames,2) if frames else None,
                       'accepted_rate_pct':round(100*accepted_hits/frames,2) if frames else None,
                       'rms_image_center_error_px':round(math.sqrt(error_sq/accepted_hits),2) if accepted_hits else None,
                       'mean_detection_ms':round(proc_sum/frames,3) if frames else None,
                       'final_pan_cmd_us':round(pan,2) if args.motion else None,'final_tilt_cmd_us':round(tilt,2) if args.motion else None}
            (out/'summary.json').write_text(json.dumps(summary,indent=2))
            print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
