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
FPS = 20

MIN_AREA = 180

# Distance for matching objects between frames
MAX_DISTANCE = 65

# Number of frames before an unconfirmed track is removed
MAX_DISAPPEARED = 15

# Width of entry/exit zones
EDGE_ZONE = 45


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


# Destination mapping

destination_map = {
    "N": {
        "left": "E",
        "straight": "S",
        "right": "W"
    },

    "S": {
        "left": "W",
        "straight": "N",
        "right": "E"
    },

    "E": {
        "left": "N",
        "straight": "W",
        "right": "S"
    },

    "W": {
        "left": "S",
        "straight": "E",
        "right": "N"
    }
}


# ==========================================
# CAMERA INITIALIZATION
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

time.sleep(2)


# ==========================================
# BACKGROUND SUBTRACTION
# ==========================================

background = cv2.createBackgroundSubtractorMOG2(
    history=1000,
    varThreshold=35,
    detectShadows=False
)


# ==========================================
# VEHICLE TRACKER
# ==========================================

tracks = {}

next_id = 0


def get_entry_direction(x, y):

    distances = {
        "N": y,
        "S": HEIGHT - y,
        "W": x,
        "E": WIDTH - x
    }

    direction = min(distances, key=distances.get)

    if distances[direction] < EDGE_ZONE:
        return direction

    return None


def get_exit_direction(x, y):

    return get_entry_direction(x, y)


def register_vehicle(entry, exit_direction):

    if entry is None or exit_direction is None:
        return

    if entry == exit_direction:
        return

    for movement, destination in destination_map[entry].items():

        if destination == exit_direction:

            movement_data[entry][movement] += 1

            print(
                f"Vehicle: {entry} -> {exit_direction} "
                f"({movement})"
            )

            return


# ==========================================
# TRACKING FUNCTION
# ==========================================

def update_tracks(detections):

    global next_id

    # Update existing tracks

    for track_id in list(tracks.keys()):

        track = tracks[track_id]

        track["disappeared"] += 1

    unmatched_detections = set(range(len(detections)))

    # Match existing tracks to detections

    for track_id, track in list(tracks.items()):

        old_x, old_y = track["position"]

        best_index = None
        best_distance = MAX_DISTANCE

        for i in unmatched_detections:

            x, y = detections[i]

            distance = math.sqrt(
                (x - old_x) ** 2 +
                (y - old_y) ** 2
            )

            if distance < best_distance:

                best_distance = distance
                best_index = i

        if best_index is not None:

            x, y = detections[best_index]

            unmatched_detections.remove(best_index)

            track["position"] = (x, y)
            track["disappeared"] = 0

            # Record exit when vehicle reaches an edge

            exit_direction = get_exit_direction(x, y)

            if exit_direction is not None:

                register_vehicle(
                    track["entry"],
                    exit_direction
                )

                del tracks[track_id]

    # Remove disappeared tracks

    for track_id in list(tracks.keys()):

        if tracks[track_id]["disappeared"] > MAX_DISAPPEARED:

            del tracks[track_id]

    # Register new vehicles

    for i in unmatched_detections:

        x, y = detections[i]

        entry = get_entry_direction(x, y)

        if entry is not None:

            tracks[next_id] = {
                "position": (x, y),
                "entry": entry,
                "disappeared": 0
            }

            next_id += 1


# ==========================================
# DRAW PROBABILITY DASHBOARD
# ==========================================

def draw_dashboard(frame):

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (5, 5),
        (230, 205),
        (20, 20, 20),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.8,
        frame,
        0.2,
        0,
        frame
    )

    y = 30

    cv2.putText(
        frame,
        "TRAFFIC ANALYZER",
        (15, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 255),
        2
    )

    y += 30

    total = 0

    for direction in directions:

        movements = movement_data[direction]

        count = sum(movements.values())

        total += count

        cv2.putText(
            frame,
            f"{direction}: L {movements['left']} "
            f"S {movements['straight']} "
            f"R {movements['right']}",
            (15, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.43,
            (255, 255, 255),
            1
        )

        y += 25

    cv2.putText(
        frame,
        f"Completed vehicles: {total}",
        (15, y + 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (0, 255, 0),
        1
    )

    return frame


# ==========================================
# MAIN APPLICATION
# ==========================================

print("TRAFFIC ANALYZER STARTED")
print("Press Q to quit")

try:

    while True:

        # Capture camera frame

        frame = picam2.capture_array()

        frame = cv2.cvtColor(
            frame,
            cv2.COLOR_RGB2BGR
        )

        # Background subtraction

        mask = background.apply(
            frame,
            learningRate=0.001
        )

        # Remove noise

        kernel = np.ones((5, 5), np.uint8)

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            kernel
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            kernel
        )

        # Find contours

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

        # Update tracking

        update_tracks(detections)

        # Draw detected vehicles

        for track_id, track in tracks.items():

            x, y = track["position"]

            cv2.circle(
                frame,
                (x, y),
                8,
                (0, 255, 0),
                -1
            )

            cv2.putText(
                frame,
                f"ID {track_id} {track['entry']}",
                (x + 10, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 255, 0),
                1
            )

        # Draw entry/exit boundaries

        cv2.line(
            frame,
            (0, EDGE_ZONE),
            (WIDTH, EDGE_ZONE),
            (255, 0, 0),
            1
        )

        cv2.line(
            frame,
            (0, HEIGHT - EDGE_ZONE),
            (WIDTH, HEIGHT - EDGE_ZONE),
            (255, 0, 0),
            1
        )

        cv2.line(
            frame,
            (EDGE_ZONE, 0),
            (EDGE_ZONE, HEIGHT),
            (255, 0, 0),
            1
        )

        cv2.line(
            frame,
            (WIDTH - EDGE_ZONE, 0),
            (WIDTH - EDGE_ZONE, HEIGHT),
            (255, 0, 0),
            1
        )

        # Dashboard

        frame = draw_dashboard(frame)

        cv2.imshow(
            "Four Way Traffic Analyzer",
            frame
        )

        cv2.imshow(
            "Vehicle Detection Mask",
            mask
        )

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    picam2.stop()

    cv2.destroyAllWindows()