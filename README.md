# LoCoFusion
Low-cost camera and radar fusion for doorway presence detection.

An ESP32-S3 camera board and an HLK-LD2410C 24 GHz radar answer one question: is someone in the doorway, even with the lights off? The board streams camera frames over Wi-Fi and radar readings over USB serial. A laptop runs YOLOv8n person detection and compares six decision approaches on the same frames: camera only, radar only, three fusion rules, and a logistic regression.

Full report: [project site](https://willhuang04.github.io/LoCoFusion/) (`index.html`).

## Results

Two subjects in two rooms, eight scripted trials, 19,032 scored frames (8,911 with a person). Recall is the share of person frames caught; false alarms are the share of empty frames called a person.

| Approach | Recall | False alarms | Recall in the dark |
| --- | --- | --- | --- |
| Camera only | 76% | 1% | 0% |
| Radar only (strength 60+) | 100% | 1% | 100% |
| Rule fusion | 78% | 1% | 0% |
| Dark rule | 90% | 1% | 100% |
| Radar-gated | 89% | 0% | 100% |
| Logistic regression | 100% | 0% | 100% |

- The full pipeline runs at 17 to 22 frames per second.
- Ignoring weak radar targets (strength below 60) cut radar false alarms from 10% to 1%. This mattered more than any fusion rule.
- After a person leaves, rules that let the camera veto the radar say "empty" after a median 2.4 s in the light. Radar alone takes 6.7 s, because the LD2410C keeps reporting a fading target.
- Radar range thresholds tuned in one room did not transfer to the other: 1% recall. The logistic regression kept 100% in both directions.
- Running YOLO only while the radar sees a target lost no accuracy, and YOLO ran on 0% of frames in the empty room.

False alarms leave out a 10 s grace period after each spoken cue. See `midterm/analysis_two_subjects.md` for every table.

## Hardware

- Freenove ESP32-S3 WROOM CAM (16 MB flash, OPI PSRAM, OV3660 camera)
- HLK-LD2410C mmWave radar
- A laptop on the same Wi-Fi network, connected to the board by USB

### Wiring (LD2410C → ESP32-S3)

| LD2410C | ESP32-S3 |
| --- | --- |
| TX | GPIO14 (Serial1 RX) |
| RX | GPIO21 (Serial1 TX) |
| VCC | 5V |
| GND | GND |

The radar runs at 256000 baud.

## Repository layout

- `camera_radar/`: the main firmware. It is the Espressif CameraWebServer example plus LD2410C reading. It serves `:81/stream` (320×240 MJPEG; one client at a time) and prints `R,<distance>,<moving_cm>,<moving_strength>,<still_cm>,<still_strength>` on USB serial 5 times a second.
- `radar_test/`: radar-only smoke test that prints the distance once a second.
- `sketch_nov1c.ino`: early radar logging test; not used by the final system.
- `midterm/run_trials.py`: the trial runner. It speaks each step aloud, shows an on-screen panel, labels every frame from the script, and logs camera confidence, brightness, radar readings and predictions.
- `midterm/analyze.py`: offline analysis of one or more result folders. It covers per-condition scores, the logistic regression (scored on a subject it was not trained on), reaction and release time, smoothing, radar-wakes-camera, and speed.
- `midterm/calibrate.py`: live radar distance readout for placing the floor marks.
- `midterm/analysis_two_subjects.md`: the final analysis for both subjects.
- `midterm/results_20261109_231352/`: the midterm run (CSVs and summary). Final result folders are kept locally and not committed, because the saved frames show people.

## Build and flash

You need [arduino-cli](https://arduino.github.io/arduino-cli/), the Espressif `esp32` core and the `ld2410` library (by Nick Reynolds).

```bash
cp camera_radar/secrets.example.h camera_radar/secrets.h   # then enter your Wi-Fi SSID and password
FQBN="esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CDCOnBoot=cdc"
arduino-cli compile --fqbn "$FQBN" camera_radar
arduino-cli upload  --fqbn "$FQBN" -p /dev/cu.usbmodem101 camera_radar
```

`secrets.h` is gitignored. The board prints its IP address on serial at 115200 baud.

## Running the trials

```bash
python3 -m venv .venv
.venv/bin/pip install ultralytics opencv-python pyserial scikit-learn
cd midterm
../.venv/bin/python -u run_trials.py --ip <board-ip> --port /dev/cu.usbmodem101
```

- **Trial runner:**
  - It downloads `yolov8n.pt` on first use and runs trials T0 to T7: distance check, empty room, walk through, hold still, lights off, partly visible, moving object, and step-in.
  - Press SPACE to start. Use `--trials T3,T4` to run only some trials.
  - Spoken cues use macOS `say`.
  - Results go into a new `results_<timestamp>/` folder.
- **Calibration:** to place floor marks, run `../.venv/bin/python calibrate.py --port /dev/cu.usbmodem101 --ip <board-ip>`.
- **Protocol:** subjects kneel on a mark about 2 m from the sensor, because the camera cannot fit a standing adult at that distance. Between steps they wait more than 3 m away.

## Analysis

```bash
../.venv/bin/python analyze.py results_<subject1> results_<subject2> --min-energy 60 --out analysis_two_subjects.md
```

The logistic regression needs two or more folders, or `--train <folder>`, so that it is never scored on its own training data. Run `analyze.py --help` for the thresholds and other options.

## Decision approaches

- **Camera only:** YOLO person confidence above 0.6.
- **Radar only:** a moving or still target 60 to 300 cm away, with strength 60 or more.
- **Rule fusion:** camera above 0.6, or a radar target plus camera above 0.3.
- **Dark rule:** rule fusion, but when the frame is dark (brightness below 40) the radar alone is enough.
- **Radar-gated:** the radar must agree, plus either camera above 0.3 or a dark frame.
- **Logistic regression:** learned from camera confidence, radar range, strength, moving target and darkness. It says person only if 7 of its last 10 frames do.
