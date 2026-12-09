"""
Live camera view + experimental motion-based object boxes.
This does NOT claim to recognize cars semantically. It detects moving foreground
blobs; tune MIN_AREA and the camera view for the physical setup.
Run with: /usr/bin/python3 traffic_analyzer.py
Press Q to quit.
"""
import time
import cv2
import numpy as np
from picamera2 import Picamera2

WIDTH, HEIGHT = 640, 480
MIN_AREA = 180
MAX_AREA = 12000

def main():
    camera = Picamera2()
    config = camera.create_video_configuration(
        main={"size": (WIDTH, HEIGHT), "format": "RGB888"}
    )
    camera.configure(config)
    camera.start()
    time.sleep(2)

    # Learn the empty scene first. Keep cars out of view during warm-up.
    subtractor = cv2.createBackgroundSubtractorMOG2(
        history=300, varThreshold=32, detectShadows=False
    )
    print("Warming up background model. Keep intersection empty for ~3 seconds.")
    for _ in range(60):
        rgb = camera.capture_array()
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        subtractor.apply(bgr, learningRate=0.05)

    kernel = np.ones((3, 3), np.uint8)
    try:
        while True:
            rgb = camera.capture_array()
            frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

            mask = subtractor.apply(frame, learningRate=0.001)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )

            shown = frame.copy()
            found = 0
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < MIN_AREA or area > MAX_AREA:
                    continue
                x, y, w, h = cv2.boundingRect(contour)
                # Reject very large, implausible blobs.
                if w > WIDTH * 0.65 or h > HEIGHT * 0.65:
                    continue
                found += 1
                cv2.rectangle(shown, (x, y), (x + w, y + h), (0, 220, 80), 2)
                cv2.putText(
                    shown, f"motion {found}", (x, max(18, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 80), 1
                )

            cv2.putText(
                shown, f"Moving blobs: {found} | Q: quit", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2
            )
            cv2.imshow("LIVE CAMERA - motion boxes (experimental)", shown)

            # Optional diagnostic mask window. Press M to toggle it.
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
    finally:
        camera.stop()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
