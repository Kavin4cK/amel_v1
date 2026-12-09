```python
import time
import cv2
import numpy as np
from picamera2 import Picamera2

WIDTH, HEIGHT = 640, 480

MIN_AREA = 250
MAX_AREA = 10000

MAX_DISTANCE = 65
MAX_DISAPPEARED = 12

class ObjectTracker:

    def __init__(self):
        self.objects = {}
        self.disappeared = {}
        self.next_id = 1

    def register(self, centroid):
        self.objects[self.next_id] = centroid
        self.disappeared[self.next_id] = 0
        self.next_id += 1

    def deregister(self, object_id):
        del self.objects[object_id]
        del self.disappeared[object_id]

    def update(self, detections):

        if len(detections) == 0:
            for object_id in list(self.disappeared):
                self.disappeared[object_id] += 1

                if self.disappeared[object_id] > MAX_DISAPPEARED:
                    self.deregister(object_id)

            return self.objects

        if len(self.objects) == 0:
            for point in detections:
                self.register(point)

            return self.objects

        object_ids = list(self.objects.keys())
        old_points = list(self.objects.values())

        distances = np.zeros((len(old_points), len(detections)))

        for i, old in enumerate(old_points):
            for j, new in enumerate(detections):
                distances[i, j] = np.linalg.norm(
                    np.array(old) - np.array(new)
                )

        used_old = set()
        used_new = set()

        pairs = []

        for i in range(len(old_points)):
            for j in range(len(detections)):
                pairs.append((distances[i, j], i, j))

        pairs.sort()

        for distance, i, j in pairs:

            if distance > MAX_DISTANCE:
                continue

            if i in used_old or j in used_new:
                continue

            object_id = object_ids[i]

            self.objects[object_id] = detections[j]
            self.disappeared[object_id] = 0

            used_old.add(i)
            used_new.add(j)

        for i, object_id in enumerate(object_ids):

            if i not in used_old:
                self.disappeared[object_id] += 1

                if self.disappeared[object_id] > MAX_DISAPPEARED:
                    self.deregister(object_id)

        for j, point in enumerate(detections):

            if j not in used_new:
                self.register(point)

        return self.objects


def main():

    camera = Picamera2()

    config = camera.create_video_configuration(
        main={"size": (WIDTH, HEIGHT), "format": "RGB888"}
    )

    camera.configure(config)
    camera.start()

    time.sleep(2)

    subtractor = cv2.createBackgroundSubtractorMOG2(
        history=300,
        varThreshold=40,
        detectShadows=False
    )

    kernel = np.ones((3, 3), np.uint8)

    tracker = ObjectTracker()

    print("Learning background. Keep the scene empty.")

    for _ in range(60):
        frame = camera.capture_array()
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        subtractor.apply(frame, learningRate=0.05)

    print("Detection started.")

    try:

        while True:

            rgb = camera.capture_array()
            frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

            mask = subtractor.apply(
                frame,
                learningRate=0.001
            )

            mask = cv2.morphologyEx(
                mask,
                cv2.MORPH_OPEN,
                kernel
            )

            mask = cv2.morphologyEx(
                mask,
                cv2.MORPH_CLOSE,
                np.ones((7, 7), np.uint8)
            )

            contours, _ = cv2.findContours(
                mask,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )

            detections = []
            boxes = []

            for contour in contours:

                area = cv2.contourArea(contour)

                if area < MIN_AREA or area > MAX_AREA:
                    continue

                x, y, w, h = cv2.boundingRect(contour)

                if w > WIDTH * 0.65 or h > HEIGHT * 0.65:
                    continue

                if w < 12 or h < 10:
                    continue

                aspect = w / float(h)

                if aspect < 0.35 or aspect > 3.5:
                    continue

                cx = x + w // 2
                cy = y + h // 2

                detections.append((cx, cy))
                boxes.append((x, y, w, h))

            tracked = tracker.update(detections)

            for object_id, centroid in tracked.items():

                cx, cy = centroid

                cv2.circle(
                    frame,
                    (cx, cy),
                    4,
                    (0, 255, 255),
                    -1
                )

                cv2.putText(
                    frame,
                    f"Object {object_id}",
                    (cx + 8, cy - 8),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 255, 0),
                    1
                )

            for x, y, w, h in boxes:

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 220, 80),
                    2
                )

            cv2.putText(
                frame,
                f"Tracked objects: {len(tracked)}",
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )

            cv2.imshow("Traffic Object Detection", frame)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

    finally:

        camera.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
```