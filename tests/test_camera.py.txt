import time
from pathlib import Path

import cv2
from picamera2 import Picamera2

WIDTH = 640
HEIGHT = 480
FPS = 30
DURATION = 10

OUTPUT_DIR = Path("logs/camera")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

picam2 = Picamera2()

config = picam2.create_video_configuration(
    main={
        "size": (WIDTH, HEIGHT),
        "format": "RGB888",
    },
    controls={
        "FrameRate": FPS,
    },
)

picam2.configure(config)
picam2.start()

try:
    time.sleep(2)

    print("Camera streaming started")
    print(f"Resolution: {WIDTH}x{HEIGHT}")
    print(f"Target FPS: {FPS}")

    frame_count = 0
    start_time = time.perf_counter()
    last_print = start_time

    while time.perf_counter() - start_time < DURATION:
        frame = picam2.capture_array()

        frame_count += 1
        now = time.perf_counter()
        elapsed = now - start_time

        if frame_count == 1:
            print("Frame shape:", frame.shape)

        if now - last_print >= 1:
            print(
                f"Elapsed: {elapsed:.2f}s, "
                f"Frames: {frame_count}, "
                f"Avg FPS: {frame_count / elapsed:.2f}"
            )
            last_print = now

    elapsed = time.perf_counter() - start_time
    measured_fps = frame_count / elapsed

    output_path = OUTPUT_DIR / "python-camera-test.jpg"

    if not cv2.imwrite(str(output_path), frame):
        raise RuntimeError("Failed to save image")

    result = (
        f"Resolution: {WIDTH}x{HEIGHT}\n"
        f"Target FPS: {FPS}\n"
        f"Duration: {elapsed:.3f}s\n"
        f"Frames: {frame_count}\n"
        f"Measured FPS: {measured_fps:.2f}\n"
        f"Image: {output_path}\n"
    )

    (OUTPUT_DIR / "camera-test-result.txt").write_text(
        result, encoding="utf-8"
    )

    print("\n===== Camera Test Result =====")
    print(result)

finally:
    picam2.stop()
    picam2.close()
