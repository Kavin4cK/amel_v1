TRAFFIC PATTERN ANALYZER — RASPBERRY PI 4B
==========================================

This bundle contains two separate programs:

1) traffic_analyzer.py
   Opens the CSI camera and draws boxes around moving foreground blobs.
   IMPORTANT: This is motion/foreground detection, not a trained car recognizer.
   It may box shadows, reflections, or merged objects. It does not yet classify
   entry/exit movements or produce camera-derived probabilities.

2) demo_dashboard.py
   Opens a separate synthetic probability dashboard. It uses fabricated sample
   counts, and calculates percentages exactly from those counts. It does not
   access the camera.

No screenshot collector is included. Neither program saves camera frames.

INSTALL (Raspberry Pi OS)
-------------------------
Run:

sudo apt update
sudo apt install -y python3-picamera2 python3-opencv python3-numpy python3-pygame rpicam-apps

RUN EVERYTHING WITH ONE COMMAND (RECOMMENDED)
---------------------------------------------
Open a terminal on the Raspberry Pi desktop, enter the extracted folder, and run:

chmod +x run_everything.sh
./run_everything.sh

The script checks dependencies and installs missing Raspberry Pi OS packages,
then launches the camera window and the separate dashboard together. Press Q
in either application, or Ctrl+C in the terminal, to stop both.

Important: run this from the Raspberry Pi graphical desktop. It will not work
from a headless SSH session without a display.

MANUAL RUN (OPTIONAL)
--------------------
Camera window:
/usr/bin/python3 traffic_analyzer.py

Synthetic dashboard:
/usr/bin/python3 demo_dashboard.py

COPYING THE ZIP TO THE PI
-------------------------
Extract the ZIP, then copy the folder to the Pi. For example, if the ZIP is in
the Pi's Downloads folder:

cd ~/Downloads
unzip traffic_pattern_analyzer.zip
cd traffic_pattern_analyzer

Or transfer the ZIP from your computer and extract it on the Pi.

DISPLAY NOTE
------------
The dashboard is configured for 800x480. If your TFT uses another resolution,
change WIDTH and HEIGHT in demo_dashboard.py to match its actual display mode.

DETECTION LIMITATION / NEXT STEP
--------------------------------
Plain toy cars viewed from above may not be reliably distinguished from the
background using motion contours alone. For proper car identification, collect
a labelled dataset and train/fine-tune a small detector on images of the actual
toy cars and intersection. This bundle intentionally does not capture images
automatically.
