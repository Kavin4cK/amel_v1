
from picamera2 import Picamera2
import cv2
import time

picam2 = Picamera2()

config = picam2.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)

picam2.configure(config)
picam2.start()

time.sleep(2)

print("Camera started. Press Q to quit.")

try:
    while True:
        frame = picam2.capture_array()

        # Convert camera frame for OpenCV
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        cv2.imshow("Traffic Analyzer - Camera", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    picam2.stop()
    cv2.destroyAllWindows()
