# Data

Raw logs recorded by `experiments/run_trials.py` on the physical device, one CSV per trial. These are the inputs to every result in the report. Generated reports live in `../results/`.

| Folder | What it is | Trials | Used for |
| --- | --- | --- | --- |
| `subject1_room1_20261205/` | Subject 1, room 1 (back wall at 5.3 m), Dec 5 2026 | T0 to T7 | Final results |
| `subject2_room2_20261206/` | Subject 2, room 2 (back wall at 4.5 m), Dec 6 2026 | T0 to T7 | Final results |
| `dryrun_standing_20261205/` | Dry run with the subject standing | T8 | Kneeling vs standing |
| `dryrun_kneeling_20261205/` | Dry run with the subject kneeling | T8 | Kneeling vs standing |
| `session3_20261208/` | One subject, room 3, Dec 8 2026, shortened protocol, logged with the on-device firmware (`dev_conf`, `dev_ms`, `dev_age_ms` columns) | T2 to T7 | Extensions |
| `midterm_20261109/` | Midterm run (older format, see below) with its `summary.md` | T0 to T7 | Midterm checkpoint |

## How the data was collected

- **Setup:** one subject, an ESP32-S3 camera, and an LD2410C radar about 1 m off the floor, facing into the room.
- **Labels:** the script reads each step aloud, and every frame is labelled from the step it falls in.
- **Grace period:** each step starts with 10 s that is left unscored, while the subject moves into place or leaves.
- **Kneeling:** subjects kneel on a mark at about 2 m, because the camera cannot fit a standing adult at that distance.
- **Waiting spot:** between steps the subject waits beyond 3 m, out of the camera's view.

Floor marks, tape-measured from the board:

| Room | 1 m mark | 2 m mark | 3 m mark |
| --- | --- | --- | --- |
| Room 1 | 1.07 m | 2.24 m | 3.18 m |
| Room 2 | 0.90 m | 2.12 m | 3.08 m |

## Trials

| Trial | Condition | What the subject does |
| --- | --- | --- |
| T0 | Distance check | Kneels on the 1, 2 and 3 m marks in turn |
| T1 | Empty room | Stays out of view for one minute |
| T2 | Walk through | 10 passes: walk in, kneel on the 2 m mark for 5 s, leave |
| T3 | Hold still | 3 rounds of kneeling as still as possible for 20 s |
| T4 | Lights off | 5 passes in a fully dark room |
| T5 | Partly visible | 5 rounds kneeling at the edge of the view, about half out of frame |
| T6 | Moving object | Swings a bag or jacket on a broom handle near the 2 m mark while staying out of range |
| T7 | Step-in | 10 quick step-ins on a spoken "Now!", then "Out." |
| T8 | Dry run | One pass with the lights on, then one with them off |

**T6 objects:** the two subjects swung different objects. Subject 2 used a hooded jacket, which YOLO mistook for a person on 27% of frames.

## CSV format (one row per processed camera frame)

| Column | Meaning | Units / values |
| --- | --- | --- |
| `t_s` | Time since the trial started | seconds |
| `phase` | Index of the scripted step | 0, 1, 2, ... |
| `label` | Ground truth for scoring | `person`, `empty`, `none` (not scored: grace period or setup), or `d100`/`d200`/`d300` (T0 marks) |
| `cam_conf` | Highest YOLOv8n person-class confidence in the frame | 0 to 1 (0 = no person box) |
| `radar_cm` | Radar distance: the still target if there is one, else the moving target | cm (0 = no target) |
| `radar_age_ms` | Age of the latest radar reading when the frame was processed | ms |
| `cam_pred`, `radar_pred`, `fused_pred`, `dark_pred` | Live decisions of the runner's built-in rules (no strength filter) | 0 / 1 |
| `infer_ms` | YOLO inference time for the frame | ms |
| `brightness` | Mean gray level of the frame | 0 to 255 |
| `dark` | `brightness` < 40 | 0 / 1 |
| `radar_state` | Which radar targets are present | 0 none, 1 moving, 2 still, 3 both |
| `mov_cm`, `mov_energy` | Moving target distance and strength | cm, 0 to 100 (0 = none) |
| `still_cm`, `still_energy` | Still target distance and strength | cm, 0 to 100 (0 = none) |
| `frame_file` | Saved frame for this row, if any (frames are not included, see below) | path |
| `frame_age_ms` | Age of the camera picture when it was processed | ms |

**Midterm format:** `midterm_20261109/` uses an older format with only the first ten columns (no brightness and no separate moving and still targets). The dark rule, radar strength filter and logistic regression therefore cannot be computed for it.

## Processing and splits

- **Scored frames:** `analyze.py` scores only frames labelled `person` or `empty`. It skips frames whose radar reading or camera picture is older than 1 s (a stalled sensor).
- **Thresholds:** fixed in the scripts (camera 0.6 / 0.3, radar 60 to 300 cm, strength 60, dark below 40). The matched-false-alarm table searches them on the same data unless `--train` is given.
- **Logistic regression split:** the model is trained on one subject and tested on the other (leave one subject out). Cross-room results use `--train` with the other room.
- **Partial runs not included:**
  - Trials that were interrupted and redone.
  - The subject 1 T2 run that was cut short (it was redone in full).
  - Runs where the subject started in the wrong place.

## What is not included

- **Camera frames** (`frames/` and the per-trial snapshots) are not shared because they show the test subjects. The CSVs keep every number derived from them: confidence, brightness and timing.
- **Results from the frames:** every result in the report can be reproduced from these CSVs. Rerunning YOLO on the frames, or changing the camera model, cannot, and would need new recordings (see `../REPRODUCING.md`, path B).
