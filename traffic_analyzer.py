import cv2
import numpy as np
import time
import math

from picamera2 import Picamera2


# ==========================================
# CONFIGURATION
# ==========================================

WIDTH = 640
HEIGHT = 480

MIN_AREA = 250

EDGE_ZONE = 50
CORE_DISTANCE = 75

MAX_DISTANCE = 65
MAX_DISAPPEARED = 12

# ==========================================
# TRAFFIC STATISTICS
# ==========================================

directions = ["N", "S", "E", "W"]

movement_data = {
    "N": {"left": 0, "straight": 0, "right": 0},
    "S": {"left": 0, "straight": 0, "right": 0},
    "E": {"left": 0, "straight": 0, "right": 0},
    "W": {"left": 0, "straight": 0, "right": 0}
}

destination_map = {
    "N": {"left": "E", "straight": "S", "right": "W"},
    "S": {"left": "W", "straight": "N", "right": "E"},
    "E": {"left": "N", "straight": "W", "right": "S"},
    "W": {"left": "S", "straight": "E", "right": "N"}
}


# ==========================================
# CAMERA
# ==========================================

picam2 = Picamera2()

config = picam2.create_video_configuration(
    main={
        "size": (WIDTH, HEIGHT),
        "format": "RGB888"
    }
)

picam2.configure(config)
picam2.start()

time.sleep(3)


# ==========================================
# BACKGROUND SUBTRACTION
# ==========================================

bg = cv2.createBackgroundSubtractorMOG2(
    history=500,
    varThreshold=35,
    detectShadows=False
)

# ==========================================
# TRACKING
# ==========================================

tracks = {}
next_id = 1


def get_side(x, y):

    distances = {
        "N": y,
        "S": HEIGHT - y,
        "W": x,
        "E": WIDTH - x
    }

    side = min(distances, key=distances.get)

    if distances[side] <= EDGE_ZONE:
        return side

    return None


def inside_core(entry, x, y):

    if entry == "N":
        return y > EDGE_ZONE + CORE_DISTANCE

    if entry == "S":
        return y < HEIGHT - EDGE_ZONE - CORE_DISTANCE

    if entry == "W":
        return x > EDGE_ZONE + CORE_DISTANCE

    if entry == "E":
        return x < WIDTH - EDGE_ZONE - CORE_DISTANCE

    return False


def record_movement(entry, exit_side):

    if entry == exit_side:
        return

    for movement, destination in destination_map[entry].items():

        if destination == exit_side:

            movement_data[entry][movement] += 1

            print(
                f"[VEHICLE] {entry} -> {exit_side} "
                f"({movement})"
            )

            return


def update_tracker(detections):

    global next_id

    # Match detections with existing vehicles.

    pairs = []

    for track_id, track in tracks.items():

        tx, ty = track["position"]

        for index, (x, y) in enumerate(detections):

            distance = math.hypot(x - tx, y - ty)

            if distance < MAX_DISTANCE:
                pairs.append((distance, track_id, index))

    pairs.sort()

    used_tracks = set()
    used_detections = set()

    for distance, track_id, index in pairs:

        if track_id in used_tracks:
            continue

        if index in used_detections:
            continue

        x, y = detections[index]

        track = tracks[track_id]

        track["position"] = (x, y)
        track["missing"] = 0

        used_tracks.add(track_id)
        used_detections.add(index)

        # Vehicle must travel into the intersection first.

        if inside_core(track["entry"], x, y):
            track["entered_core"] = True

        # Check whether it has exited through another side.

        exit_side = get_side(x, y)

        if (
            track["entered_core"]
            and exit_side is not None
            and exit_side != track["entry"]
        ):

            record_movement(track["entry"], exit_side)

            del tracks[track_id]

    # Update missing tracks.

    for track_id in list(tracks.keys()):

        if track_id not in used_tracks:

            tracks[track_id]["missing"] += 1

            if tracks[track_id]["missing"] > MAX_DISAPPEARED:
                del tracks[track_id]

    # Register new vehicles entering from the edges.

    for index, (x, y) in enumerate(detections):

        if index in used_detections:
            continue

        entry = get_side(x, y)

        if entry is not None:

            tracks[next_id] = {
                "position": (x, y),
                "entry": entry,
                "entered_core": False,
                "missing": 0
            }

            next_id += 1


# ==========================================
# CAMERA DISPLAY
# ==========================================

def draw_camera(frame):

    # Draw intersection boundaries.

    cv2.rectangle(
        frame,
        (EDGE_ZONE, EDGE_ZONE),
        (WIDTH - EDGE_ZONE, HEIGHT - EDGE_ZONE),
        (255, 255, 0),
        1
    )

    for track_id, track in tracks.items():

        x, y = track["position"]

        # Small bounding box.

        box_size = 24

        cv2.rectangle(
            frame,
            (x - box_size, y - box_size),
            (x + box_size, y + box_size),
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"ID:{track_id} {track['entry']}",
            (x - 25, y - 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (0, 255, 0),
            1
        )

    cv2.putText(
        frame,
        "NORTH",
        (WIDTH // 2 - 30, 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 255),
        1
    )

    cv2.putText(
        frame,
        "SOUTH",
        (WIDTH // 2 - 30, HEIGHT - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 255),
        1
    )

    cv2.putText(
        frame,
        "WEST",
        (5, HEIGHT // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 255),
        1
    )

    cv2.putText(
        frame,
        "EAST",
        (WIDTH - 65, HEIGHT // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 255),
        1
    )

    return frame


# ==========================================
# STATISTICS WINDOW
# ==========================================

def draw_statistics():

    dashboard = np.zeros((480, 600, 3), dtype=np.uint8)

    dashboard[:] = (25, 30, 40)

    cv2.putText(
        dashboard,
        "TRAFFIC MOVEMENT ANALYZER",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (0, 255, 255),
        2
    )

    cv2.putText(
        dashboard,
        "LIVE VEHICLE STATISTICS",
        (20, 75),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (200, 200, 200),
        1
    )

    total = 0
    y = 125

    for direction in directions:

        data = movement_data[direction]

        count = sum(data.values())

        total += count

        cv2.putText(
            dashboard,
            f"{direction} ENTRY",
            (20, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2
        )

        y += 30

        cv2.putText(
            dashboard,
            f"Total vehicles: {count}",
            (35, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1
        )

        y += 25

        for movement in ["left", "straight", "right"]:

            probability = (
                data[movement] / count * 100
                if count > 0 else 0
            )

            text = (
                f"{movement.upper():10s} "
                f"Count: {data[movement]:3d} "
                f"Probability: {probability:5.1f}%"
            )

            cv2.putText(
                dashboard,
                text,
                (35, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.43,
                (180, 255, 180),
                1
            )

            y += 22

        y += 18

    cv2.putText(
        dashboard,
        f"TOTAL COMPLETED VEHICLES: {total}",
        (20, 455),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        2
    )

    return dashboard


# ==========================================
# MAIN LOOP
# ==========================================

print("TRAFFIC ANALYZER RUNNING")
print("Press Q to quit")

# Warm up background model before displaying detections.

for _ in range(60):

    frame = picam2.capture_array()

    bg.apply(frame, learningRate=0.05)


try:

    while True:

        frame = picam2.capture_array()

        frame = cv2.cvtColor(
            frame,
            cv2.COLOR_RGB2BGR
        )

        # Detect moving objects.

        mask = bg.apply(
            frame,
            learningRate=0.001
        )

        kernel = np.ones((3, 3), np.uint8)

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            kernel
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            np.ones((5, 5), np.uint8)
        )

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        detections = []

        for contour in contours:

            area = cv2.contourArea(contour)

            if area < MIN_AREA:
                continue

            x, y, w, h = cv2.boundingRect(contour)

            cx = x + w // 2
            cy = y + h // 2

            detections.append((cx, cy))

        update_tracker(detections)

        # Window 1: Normal camera feed with boxes.

        camera_view = draw_camera(frame.copy())

        # Window 2: Statistics.

        statistics_view = draw_statistics()

        cv2.imshow(
            "1 - LIVE CAMERA",
            camera_view
        )

        cv2.imshow(
            "2 - TRAFFIC STATISTICS",
            statistics_view
        )

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    picam2.stop()

    cv2.destroyAllWindows()

    print("Traffic Analyzer stopped.")