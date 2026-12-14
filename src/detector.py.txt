
import cv2
import numpy as np
import math


LOWER_HSV = np.array([20, 90, 100], dtype=np.uint8)
UPPER_HSV = np.array([45, 255, 255], dtype=np.uint8)

MIN_AREA = 30
MIN_CIRCULARITY = 0.55

KERNEL = np.ones((5, 5), np.uint8)


def detect_ball(frame):
    """Detect a fluorescent yellow ball."""

    blurred = cv2.GaussianBlur(frame, (5, 5), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    mask = cv2.inRange(hsv, LOWER_HSV, UPPER_HSV)

    mask = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, KERNEL
    )

    mask = cv2.morphologyEx(
        mask, cv2.MORPH_CLOSE, KERNEL
    )

    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    candidates = []

    for contour in contours:
        area = cv2.contourArea(contour)

        if area < MIN_AREA:
            continue

        perimeter = cv2.arcLength(contour, True)

        if perimeter <= 0:
            continue

        circularity = (
            4 * math.pi * area / (perimeter ** 2)
        )

        if circularity < MIN_CIRCULARITY:
            continue

        (x, y), radius = cv2.minEnclosingCircle(
            contour
        )

        circle_area = math.pi * radius ** 2

        if circle_area <= 0:
            continue

        fill_ratio = area / circle_area

        if fill_ratio < 0.55:
            continue

        candidates.append({
            "x": int(x),
            "y": int(y),
            "radius": float(radius),
            "area": float(area),
            "circularity": float(circularity),
            "fill_ratio": float(fill_ratio),
            "score": area * circularity * fill_ratio
        })

    if not candidates:
        return None, mask

    ball = max(
        candidates,
        key=lambda item: item["score"]
    )

    return ball, mask


def draw_detection(frame, ball, fps=0):
    """Draw detection results on the image."""

    output = frame.copy()

    if ball is not None:
        x = ball["x"]
        y = ball["y"]
        radius = int(ball["radius"])

        cv2.circle(
            output, (x, y), radius, (0, 255, 0), 2
        )

        cv2.circle(
            output, (x, y), 4, (0, 0, 255), -1
        )

        cv2.putText(
            output,
            f"BALL ({x}, {y})",
            (max(0, x - radius), max(20, y - radius - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            2
        )

    status = "DETECTED" if ball else "NOT DETECTED"
    color = (0, 255, 0) if ball else (0, 0, 255)

    cv2.putText(
        output, status, (10, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6, color, 2
    )

    cv2.putText(
        output, f"FPS: {fps:.1f}", (10, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6, (255, 255, 255), 2
    )

    return output
