#!/usr/bin/env bash
set -Eeuo pipefail

# Launch the camera window and the separate dashboard together.
# Run this from the Raspberry Pi desktop terminal (not a headless SSH session).

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="/usr/bin/python3"

if [[ ! -x "$PYTHON" ]]; then
    echo "ERROR: $PYTHON was not found. This script is intended for Raspberry Pi OS."
    exit 1
fi

cd "$SCRIPT_DIR"

# Install the Raspberry Pi OS packages only if one or more imports are missing.
if ! "$PYTHON" -c 'import picamera2, cv2, numpy, pygame' >/dev/null 2>&1; then
    echo "Some Python packages are missing. Installing required Raspberry Pi OS packages..."
    sudo apt-get update
    sudo apt-get install -y python3-picamera2 python3-opencv python3-numpy python3-pygame rpicam-apps
fi

# Verify dependencies after installation.
if ! "$PYTHON" -c 'import picamera2, cv2, numpy, pygame' >/dev/null 2>&1; then
    echo "ERROR: Required Python packages are still unavailable. Check the installation above."
    exit 1
fi

# Both programs need the graphical desktop session.
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
    echo "ERROR: No graphical display session detected. Open a terminal on the Raspberry Pi desktop and run this script there."
    exit 1
fi

camera_pid=""
dashboard_pid=""
cleanup() {
    echo
    echo "Stopping Traffic Pattern Analyzer..."
    [[ -n "$camera_pid" ]] && kill "$camera_pid" 2>/dev/null || true
    [[ -n "$dashboard_pid" ]] && kill "$dashboard_pid" 2>/dev/null || true
    wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting camera detection window..."
"$PYTHON" "$SCRIPT_DIR/traffic_analyzer.py" &
camera_pid=$!

sleep 2

echo "Starting traffic statistics dashboard..."
"$PYTHON" "$SCRIPT_DIR/demo_dashboard.py" &
dashboard_pid=$!

echo
echo "Both applications are running. Press Q in either application or Ctrl+C here to stop."

# Keep the launcher alive while both windows are running. If either app exits,
# stop the other so the launcher does not leave orphaned windows/processes.
while kill -0 "$camera_pid" 2>/dev/null && kill -0 "$dashboard_pid" 2>/dev/null; do
    sleep 1
done
