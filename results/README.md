# Results

Every file here is generated from the CSVs in `../data/` by the scripts in `../experiments/`. Run the commands from `experiments/`, using `S1=../data/subject1_room1_20261205` and `S2=../data/subject2_room2_20261206`. `../REPRODUCING.md` (path A) gives the full setup.

| File | Command | Website section it backs |
| --- | --- | --- |
| `analysis_two_subjects.md` | `python analyze.py $S1 $S2 --min-energy 60 --out ../results/analysis_two_subjects.md` | Top-of-page table, Abstract, Recall by condition, All trials combined (recall, false alarms, passes, reaction, release), By condition, Radar wakes the camera, Speed, Discussion |
| `analysis_no_strength_filter.md` | `python analyze.py $S1 $S2 --out ../results/analysis_no_strength_filter.md` | The radar strength filter ("any strength" row) |
| `cross_room_tuned_on_room1.md` | `python analyze.py $S2 --train $S1 --min-energy 60 --out ../results/cross_room_tuned_on_room1.md` | Tuning in one room, testing in the other (row "Room 1 → Room 2"; see its "Recall at matched false-alarm rate" table) |
| `cross_room_tuned_on_room2.md` | `python analyze.py $S1 --train $S2 --min-energy 60 --out ../results/cross_room_tuned_on_room2.md` | Tuning in one room, testing in the other (row "Room 2 → Room 1") |
| `distance_and_posture.md` | `python check_distance_posture.py --out ../results/distance_and_posture.md` | Radar distance accuracy (T0); kneeling vs standing in Protocol and scoring |
| `analysis_midterm.md` | `python analyze.py ../data/midterm_20261109 --out ../results/analysis_midterm.md` | Midterm checkpoint data, re-scored with the final scripts (the older log format only supports camera only, radar only and rule fusion) |

## Where each number sits in `analysis_two_subjects.md`

- **Recall and false alarms per approach:** "All trials combined" and "By condition".
- **Reaction time:** "Detection delay (T7 step-ins)". Release time: "Release time (after the leave cue)".
- **Radar wakes the camera:** the section of the same name. It is a replay: it re-scores the logged frames as if YOLO had been asleep whenever the radar saw nothing.
- **Logistic regression weights** (one model per held-out subject): "Logistic regression".
- **Frames per second and YOLO time:** "Speed".
- **Effect of smoothing on every approach:** "Smoothing". The report uses 7-of-10 smoothing for the logistic regression only.

## Settings behind the numbers

- **Camera:** person if YOLOv8n confidence > 0.6. The weak threshold used by the fusion rules is 0.3.
- **Radar:** a moving or still target 60 to 300 cm away, with strength 60 or more (`--min-energy 60`).
- **Dark:** mean frame brightness below 40.
- **Scoring:**
  - A 10 s grace period after each cue is unscored.
  - Frames with radar data or a camera picture older than 1 s are skipped.
  - The logistic regression is always scored on a subject it was not trained on.
