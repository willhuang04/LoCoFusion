# LoCoFusion
**Project 12. Low-cost camera and radar fusion for doorway presence detection.**
UCLA EC ENGR M202A (Embedded Systems), Fall 2026.

- **Team:** William Huang, Mukesh Saravanan
- **Website (final report):** https://willhuang04.github.io/LoCoFusion/
- **Repository:** https://github.com/willhuang04/LoCoFusion

## Problem

Lighting, HVAC and security systems need to know whether someone is present. A cheap camera with a person detector works well in good light, but it is blind in the dark and misses people who are only partly in view. A low-cost 24 GHz radar works in the dark, but it reports only distance and signal strength. It also keeps reporting a fading target for several seconds after a person leaves.

We asked whether fusing the two detects a person more reliably than the camera alone, especially in the dark, without more false alarms, at 10 or more frames per second.

## Main findings

Measured with two subjects in two rooms over eight scripted trials (19,032 scored frames):

| Approach | Recall | False alarms | Recall in the dark |
| --- | --- | --- | --- |
| Camera only | 76% | 1% | 0% |
| Radar only (strength 60+) | 100% | 1% | 100% |
| Rule fusion | 78% | 1% | 0% |
| Dark rule | 90% | 1% | 100% |
| Radar-gated | 89% | 0% | 100% |
| Logistic regression (learned fusion) | 100% | 0% | 100% |

- **Darkness:** learned fusion caught every person frame in the dark; the camera caught none. It ran at 17 to 22 frames per second.
- **Strength filter:** ignoring weak radar targets cut radar false alarms from 10% to 1%. This mattered more than any fusion rule, and with it radar alone almost matches the fusion.
- **Release time:** after a person leaves, rules that let the camera veto the radar say "empty" after a median 2.4 s in the light. Radar alone takes 6.7 s.
- **Transfer between rooms:** radar range thresholds tuned in one room caught 1% of person frames in the other. The learned model kept 100% in both directions.
- **Radar wakes the camera:** in a replay of the logs, running YOLO only while the radar sees a target lost no accuracy.
- **Scoring:** false-alarm rates leave out a 10 s grace period after each spoken cue.

## What is implemented and tested

- **Firmware (ESP32-S3):** streams 320×240 MJPEG over Wi-Fi and prints LD2410C readings over USB serial 5 times a second. Tested on the Freenove ESP32-S3 WROOM CAM (OV3660).
- **Trial runner (laptop):** speaks each step, labels every frame from the script, runs YOLOv8n, and logs both sensors. Tested on macOS.
- **Offline analysis:** six decision approaches, leave-one-subject-out logistic regression, reaction and release time, cross-room tuning, and radar-wakes-camera. This reproduces every table on the website from the CSVs in `data/`.

## Limitations

- Two subjects, two rooms, one person at a time.
- Subjects kneel, because the camera cannot fit a standing adult at 2 m.
- Detection and fusion run on the laptop; the board only captures and streams.
- No fans, pets or curtains were tested.
- The LD2410C gives distance only, with no angle and a single target.
- The radar strength threshold was chosen on the same data it is scored on.
- `run_trials.py` uses macOS `say`, so Linux and Windows are untested.

## Repository layout

| Path | What it holds | Entry point |
| --- | --- | --- |
| `index.html` | The project website (final report), served by GitHub Pages | |
| `firmware/camera_radar/` | Main ESP32-S3 firmware: camera stream plus LD2410C readings | `camera_radar.ino` |
| `firmware/camera_radar_tflm/` | Optional: same firmware plus on-device TensorFlow Lite Micro person detection (`P,...` serial lines); compiles, not yet tested on the board | `camera_radar_tflm.ino`, `on_device.cpp` (see its README) |
| `firmware/radar_test/` | Radar-only smoke test (prints the distance once a second) | `radar_test.ino` |
| `firmware/sketch_nov1c/` | Early radar logging test to a microSD card; not used by the final system | `sketch_nov1c.ino` |
| `experiments/` | Laptop scripts: live trials, analysis, calibration | `run_trials.py`, `analyze.py`, `calibrate.py`, `check_distance_posture.py` |
| `data/` | Logged trial CSVs (raw data) and their documentation | [`data/README.md`](data/README.md) |
| `results/` | Generated analysis reports behind every number on the website | [`results/README.md`](results/README.md) |
| `docs/slides/` | Midterm and final presentation PDFs and sources | [`docs/slides/README.md`](docs/slides/README.md) |

## Where to find things

- **Install, build, run and reproduce:** [REPRODUCING.md](REPRODUCING.md). The quickest check needs no hardware:

  ```bash
  pip install -r requirements-analysis.txt
  cd experiments && python analyze.py ../data/subject1_room1_20261205 ../data/subject2_room2_20261206 --min-energy 60
  ```
- **Who did what:** [CONTRIBUTIONS.md](CONTRIBUTIONS.md)
- **Slides:** [docs/slides/](docs/slides/)
- **Data format and splits:** [data/README.md](data/README.md)
- **Which script and command produced each result:** [results/README.md](results/README.md)

## Credits and reused components

- **Espressif CameraWebServer example** ([arduino-esp32](https://github.com/espressif/arduino-esp32), Apache-2.0): `app_httpd.cpp`, `camera_index.h`, `camera_pins.h`, `board_config.h`, `partitions.csv` and `ci.yml` in `firmware/camera_radar/` come from this example, and their license notices are kept. Our additions are the LD2410C reading, the `R,...` serial output and the Wi-Fi credentials include in `camera_radar.ino`.
- **[ld2410](https://github.com/ncmreynolds/ld2410) Arduino library** by Nick Reynolds (v0.2.2), installed separately.
- **[Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)** (AGPL-3.0): the `yolov8n.pt` weights, trained on COCO, download on first use and are not committed.
- **[scikit-learn](https://scikit-learn.org/)** for the logistic regression and **[OpenCV](https://opencv.org/)** for the video stream.
