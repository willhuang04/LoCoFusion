# Reproducing LoCoFusion

There are two ways to check the work:

- **A. Replay (no hardware):** recompute every table in the report from the logged CSVs in `data/`. This takes about 5 minutes from a fresh clone.
- **B. Physical device:** build the sensor, flash the board, and record new trials. This needs the hardware below and about an hour.

Everything in the report's Results section comes from replaying logs (path A). That includes the "radar wakes the camera" table, which re-scores logged frames as if YOLO had been asleep. The logs themselves were recorded on the physical device (path B).

## Tested environment

| Item | Version |
| --- | --- |
| OS | macOS 26.5 on an Apple M2 Pro (YOLO runs on the CPU) |
| Python | 3.13.6 (replay also checked from a fresh clone with 3.14.4) |
| Python packages | `requirements.txt` (live trials), `requirements-analysis.txt` (replay only) |
| Arduino toolchain | Arduino IDE 2.3.11 with its bundled arduino-cli 1.6.0 |
| ESP32 board package | `esp32` by Espressif, 3.3.12 |
| Radar library | `ld2410` by Nick Reynolds, 0.2.2 |

- **Untested:** Linux and Windows. Replay should work anywhere Python and scikit-learn do. Live trials use macOS `say` for spoken cues.
- **Requirements:** no paid services or accounts. The only credentials are your own Wi-Fi name and password, kept in a gitignored file.

## A. Replay: reproduce the results without hardware

```bash
git clone https://github.com/willhuang04/LoCoFusion.git
cd LoCoFusion
python3 -m venv .venv
.venv/bin/pip install -r requirements-analysis.txt
cd experiments
../.venv/bin/python analyze.py ../data/subject1_room1_20261205 ../data/subject2_room2_20261206 --min-energy 60 --out ../results/analysis_two_subjects.md
```

The main analysis takes about 40 s on an M2 Pro; most of that is the threshold search for the matched false-alarm table. It prints the report and writes it to `--out`. Compare it with the committed `results/analysis_two_subjects.md`: only the "Generated" timestamp line should differ.

`results/README.md` lists the exact command for every other results file and which section of the website it backs. To regenerate all of them:

```bash
cd experiments
PY=../.venv/bin/python; S1=../data/subject1_room1_20261205; S2=../data/subject2_room2_20261206
$PY analyze.py $S1 $S2 --min-energy 60 --out ../results/analysis_two_subjects.md
$PY analyze.py $S1 $S2 --out ../results/analysis_no_strength_filter.md
$PY analyze.py $S2 --train $S1 --min-energy 60 --out ../results/cross_room_tuned_on_room1.md
$PY analyze.py $S1 --train $S2 --min-energy 60 --out ../results/cross_room_tuned_on_room2.md
$PY analyze.py ../data/midterm_20261109 --out ../results/analysis_midterm.md
$PY check_distance_posture.py --out ../results/distance_and_posture.md
```

**Splits and randomness:**
- **Logistic regression:** always scored on a subject it was not trained on.
  - With two folders, each subject is scored by a model trained on the other (leave one subject out).
  - With `--train`, the model is trained on the `--train` folders and scored on the rest.
- **Determinism:** the solver is deterministic (scikit-learn `lbfgs`, `class_weight="balanced"`), so there is no seed. Repeated runs give identical tables.

## B. Physical device

### Hardware

- Freenove ESP32-S3 WROOM CAM board (ESP32-S3, 16 MB flash, 8 MB octal PSRAM, OV3660 camera)
- HLK-LD2410C 24 GHz mmWave radar, 4 jumper wires
- A USB-C data cable and a laptop on the same 2.4 GHz Wi-Fi network as the board
- For the trials: tape measure, floor tape, a room at least 4.5 m deep with lights you can switch off, and one test subject

### Wiring (LD2410C → ESP32-S3)

| LD2410C | ESP32-S3 |
| --- | --- |
| TX | GPIO14 (Serial1 RX) |
| RX | GPIO21 (Serial1 TX) |
| VCC | 5V |
| GND | GND |

The radar talks at 256000 baud. Mount the board and radar together facing the room, about 1 m off the floor.

### Build and flash

1. Install the Arduino IDE (2.3.11 tested). In the IDE:
   - Boards Manager: install **esp32 by Espressif** (3.3.12).
   - Library Manager: install **ld2410 by Nick Reynolds** (0.2.2).
2. Add your Wi-Fi credentials. `secrets.h` is gitignored; never commit it.
   ```bash
   cp firmware/camera_radar/secrets.example.h firmware/camera_radar/secrets.h   # then edit the SSID and password
   ```
3. Compile and upload with the IDE's bundled command-line tool. If you have `arduino-cli` installed, use that instead.
   ```bash
   CLI="/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli"
   FQBN="esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CDCOnBoot=cdc"
   "$CLI" compile --fqbn "$FQBN" firmware/camera_radar
   "$CLI" upload  --fqbn "$FQBN" -p /dev/cu.usbmodem101 firmware/camera_radar
   ```
   In the IDE the same settings are: board "ESP32S3 Dev Module", PSRAM "OPI PSRAM", Flash Size "16MB", Partition Scheme "3MB APP / 9.9MB FATFS", USB CDC On Boot "Enabled". The serial port name differs between machines; find it with `"$CLI" board list`.

### Smoke tests (before any experiment)

1. **Serial:** open the Serial Monitor at 115200 baud. Expect the board's IP address (`Camera Ready! Use 'http://<ip>' to connect`), then lines like `R,215,215,64,0,0` five times a second: distance, moving cm, moving strength, still cm, still strength. Close the Serial Monitor afterwards; only one program can hold the port.
2. **Camera:** open `http://<ip>:81/stream` in a browser and expect live video. Close the tab afterwards; the stream accepts only one client at a time.
3. **Radar only (optional):** flash `firmware/radar_test` instead; it prints the distance once a second.
4. **Python setup:**
   ```bash
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   cd experiments
   ../.venv/bin/python calibrate.py --port /dev/cu.usbmodem101 --ip <board-ip>
   ```
   This shows the live radar distance over the camera picture. Walk in front of the sensor and check the reading follows you. Press `q` to quit.

`yolov8n.pt` (6 MB) downloads automatically the first time `run_trials.py` runs, so the laptop needs internet once.

### Room setup

- **Floor marks:** put marks about 1, 2 and 3 m straight out from the sensor. Tape-measure their true distances from the board; `calibrate.py` shows what the radar reads at each.
- **Waiting spot:** it must read beyond 3 m (outside the counted range) and out of the camera's view.
- **Kneeling:** subjects kneel on the marks, because the camera cannot fit a standing adult at 2 m.
- **Lighting:** "lights off" must be truly dark. Frame brightness should drop below 40; ours read about 24.

### Run the trials

```bash
cd experiments
../.venv/bin/python -u run_trials.py --ip <board-ip> --port /dev/cu.usbmodem101
```

- **What happens:** a window shows the camera, the current instruction, and a countdown. Press SPACE to start. Each step is read aloud, and every step begins with a 10 s grace period that is not scored.
- **Default trials:** T0 to T7, in order (about 25 minutes including countdowns):
  - distance check
  - empty room
  - walk through
  - hold still
  - lights off
  - partly visible
  - moving object
  - step-in
- **Partial runs:** `--trials T4` runs one trial. `--trials T8` is a 73-second dry run with the lights on, then off.
- **Quitting:** press `q` twice to stop.
- **Warning banners:**
  - **"RADAR DATA STOPPED":** unplug and replug the board, then redo that trial.
  - **"CAMERA FROZE":** the script reconnects by itself.
- **Output:** a new `experiments/results_<timestamp>/` folder (gitignored) containing:
  - one CSV per trial (format in `data/README.md`)
  - `summary*.md` files with live scores
  - a snapshot per trial
  - every third frame in `frames/`
- **Live scores vs. the report:** the live summary uses the simpler rules built into the runner (no radar strength filter, no logistic regression). The report's numbers come from `analyze.py`.

Analyze new runs the same way as in path A, pointing `analyze.py` at the new folders. A folder can hold any subset of T1 to T7.

### Known issues

- **No video:** a browser tab or another script still has the stream open.
- **Radar data stops** (the banner appears, or `radar_age_ms` grows): the board's serial output stalled. Replug the board. `analyze.py` skips frames whose radar reading is older than 1 s, or whose picture is older than 1 s.
- **Wi-Fi:** the board needs 2.4 GHz Wi-Fi; 5 GHz-only networks will not work.
- **Radar ghost after leaving:** the radar keeps reporting a fading target for several seconds after someone leaves. This is why there is a grace period, and why the strength filter matters.
