# Contributions

Project 12, LoCoFusion. Each line points to the commits where the work is visible.

## William Huang: radar and firmware

- **Radar integration:** integrated the HLK-LD2410C radar with the ESP32-S3.
  - Wrote the first radar logging test (`firmware/sketch_nov1c/`, commit 4a9c56f).
  - Wrote the radar smoke test (`firmware/radar_test/`, commit dc61499).
- **Firmware:** built the combined camera and radar firmware (`firmware/camera_radar/`, commit dc61499). It adds LD2410C reading and serial output to Espressif's CameraWebServer example.
- **Midterm experiment:** wrote the first trial runner (`experiments/run_trials.py`, commit dc61499). It defined the T0 to T7 trials, spoken cues, the on-screen panel, and camera only, radar only and the first fusion rule. Ran the midterm experiment (`data/midterm_20261109/`).
- **Learned fusion with camera release:** added the "LR, camera release" approach and `--release-quiet` to `experiments/analyze.py` (`results/analysis_fast_release.md`).
- **On-device detection:** wrote the TensorFlow Lite Micro firmware (`firmware/camera_radar_tflm/`), the on-device score logging in `experiments/run_trials.py`, and `--camera device` in `experiments/analyze.py` (`results/on_device_build.md`).
- **Third session:** added the shortened protocol (`--short`, `--guard`, `--pause`) to `experiments/run_trials.py`, the live view (`experiments/live_view.py`), and recorded the third session (`data/session3_20261208/`, `results/analysis_session3_*.md`).
- **Repository:** created the repository (commit 2f30fc5) and merged the website and the early sketch with the midterm code (commit ae85ce0).

## Mukesh Saravanan: fusion and evaluation

- **Firmware:** extended it to report the radar's moving and still targets with their signal strengths (commit 814830b).
- **Trial runner:** extended `experiments/run_trials.py` (commits 814830b, 113b794):
  - brightness logging and the dark rule
  - the T8 dry run
  - a longer grace period (1.5 s to 10 s)
  - voice and panel layout fixes
  - safe camera reconnects
  - stale-data warnings
- **Calibration tool:** wrote `experiments/calibrate.py` for placing the floor marks (commit 113b794).
- **Analysis:** wrote `experiments/analyze.py` (commits 0f90f5d, 103b212, 00e93d7, bfe862a):
  - **Rules:** the dark rule, radar-gated rule and radar strength filter
  - **Learned fusion:** the leave-one-subject-out logistic regression and its smoothing
  - **Timing:** reaction and release time
  - **Comparisons:** matched false-alarm comparison, cross-room tuning, and the radar-wakes-camera replay
  - **Checks:** stale-frame handling, plus the distance and posture checks (`experiments/check_distance_posture.py`)
- **Final experiments:** revised the protocol for the final runs: kneeling subjects, a waiting spot beyond the radar's range, tape-measured marks, and two rooms. Ran the final two-subject experiments (`data/subject1_room1_20261205/`, `data/subject2_room2_20261206/`, and the T8 dry runs).
