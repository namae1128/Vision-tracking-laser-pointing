
import sys
import csv
import time
import argparse
from pathlib import Path
from datetime import datetime

import cv2
from picamera2 import Picamera2

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from src.detector import detect_ball, draw_detection


parser = argparse.ArgumentParser()
parser.add_argument("--duration", type=float, default=20)
args = parser.parse_args()

WIDTH = 640
HEIGHT = 480
FPS = 30

run_id = datetime.now().strftime("%Y%m%d-%H%M%S")

output_dir = Path("logs/detection") / run_id
output_dir.mkdir(parents=True, exist_ok=True)

picam2 = Picamera2()

config = picam2.create_video_configuration(
    main={
        "size": (WIDTH, HEIGHT),
        "format": "RGB888"
    },
    controls={"FrameRate": FPS}
)

picam2.configure(config)
picam2.start()

frame_count = 0
detected_count = 0
total_proc_ms = 0
last_saved = -5

try:
    time.sleep(2)

    start_time = time.perf_counter()
    last_print = start_time

    with open(
        output_dir / "detection.csv",
        "w",
        newline=""
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "t", "frame", "detected",
            "x_px", "y_px", "radius_px",
            "area_px2", "circularity",
            "proc_ms", "fps"
        ])

        while True:
            elapsed = time.perf_counter() - start_time

            if elapsed >= args.duration:
                break

            frame = picam2.capture_array()

            proc_start = time.perf_counter()
            ball, mask = detect_ball(frame)
            proc_ms = (
                time.perf_counter() - proc_start
            ) * 1000

            frame_count += 1
            total_proc_ms += proc_ms

            now = time.perf_counter()
            elapsed = now - start_time
            fps = frame_count / elapsed

            if ball is not None:
                detected_count += 1

            writer.writerow([
                f"{elapsed:.4f}",
                frame_count,
                int(ball is not None),
                ball["x"] if ball else "",
                ball["y"] if ball else "",
                ball["radius"] if ball else "",
                ball["area"] if ball else "",
                ball["circularity"] if ball else "",
                f"{proc_ms:.3f}",
                f"{fps:.2f}"
            ])

            if elapsed - last_saved >= 5:
                prefix = f"frame-{frame_count:05d}"

                cv2.imwrite(
                    str(output_dir / f"{prefix}-raw.jpg"),
                    frame
                )

                cv2.imwrite(
                    str(output_dir / f"{prefix}-mask.png"),
                    mask
                )

                cv2.imwrite(
                    str(output_dir / f"{prefix}-detected.jpg"),
                    draw_detection(frame, ball, fps)
                )

                last_saved = elapsed

            if now - last_print >= 1:
                if ball:
                    status = (
                        f"BALL: ({ball['x']}, {ball['y']}), "
                        f"R={ball['radius']:.1f}px"
                    )
                else:
                    status = "NOT DETECTED"

                print(
                    f"[{elapsed:6.2f}s] "
                    f"FPS={fps:.1f} | "
                    f"PROC={proc_ms:.2f}ms | "
                    f"{status}",
                    flush=True
                )

                last_print = now

except KeyboardInterrupt:
    print("\nTest interrupted")

finally:
    picam2.stop()
    picam2.close()

    elapsed = time.perf_counter() - start_time

    if frame_count > 0:
        result = (
            f"Resolution: {WIDTH}x{HEIGHT}\n"
            f"Duration: {elapsed:.3f}s\n"
            f"Total Frames: {frame_count}\n"
            f"Detected Frames: {detected_count}\n"
            f"Detection Rate: "
            f"{detected_count / frame_count * 100:.2f}%\n"
            f"Average FPS: {frame_count / elapsed:.2f}\n"
            f"Average Processing Time: "
            f"{total_proc_ms / frame_count:.3f}ms\n"
        )

        (output_dir / "summary.txt").write_text(
            result, encoding="utf-8"
        )

        print("\n===== Detection Test Result =====")
        print(result)
        print("Saved to:", output_dir)
