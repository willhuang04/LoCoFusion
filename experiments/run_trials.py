"""
LoCoFusion midterm experiments: runs every trial automatically, speaks each instruction out loud
(macOS `say`), labels ground truth from the schedule, logs camera + radar + fusion, and prints results.

Install once:   pip3 install ultralytics opencv-python pyserial
Run all:        python3 run_trials.py --ip 192.168.1.157 --port /dev/cu.usbmodem101
Run some:       python3 run_trials.py --ip ... --port ... --trials T1,T2
Short trials:   add --short (fewer passes, shorter holds, 6 s walk-in guard; about a third of the time, for filming)
Walk-in guard:  --guard 10 (seconds after each cue left unscored)   One at a time: --pause (SPACE before each trial)
Show video:     add --show
Dry run:        --trials T8   (lights on, then off; checks logging and the dark threshold)
Save frames:    every 3rd frame by default; --save-every N, or 0 to turn off

Output folder:  results_<date_time>/  with one CSV per trial, a snapshot per trial, frames/<trial>/, and summary.md
"""
import argparse, csv, os, statistics, subprocess, sys, threading, time
from datetime import datetime
import cv2, serial
from ultralytics import YOLO

RADAR_MIN, RADAR_MAX = 60, 300     # cm: radar counts a person only in this range (the test room's back wall reads ~530 cm)
CAM_STRONG, CAM_WEAK = 0.6, 0.3    # camera confidence thresholds for the fusion rule
_pre = argparse.ArgumentParser(add_help=False)   # read before the main parser because the trial table below depends on these
_pre.add_argument("--short", action="store_true"); _pre.add_argument("--guard", type=int)
_early, _ = _pre.parse_known_args()
SHORT = _early.short
GUARD_S = _early.guard if _early.guard is not None else (6 if SHORT else 10)   # seconds after each cue left unlabeled (person moving into place)
DARK_LUMA = 40                     # mean gray level (0-255) below which the frame counts as dark

COLS = ["t_s", "phase", "label", "cam_conf", "radar_cm", "radar_age_ms", "cam_pred", "radar_pred", "fused_pred", "infer_ms",
        "brightness", "dark", "dark_pred", "radar_state", "mov_cm", "mov_energy", "still_cm", "still_energy", "frame_file", "frame_age_ms",
        "dev_conf", "dev_ms", "dev_age_ms"]
DARK_COL = COLS.index("dark_pred")

# Each phase: (label, seconds, spoken instruction). label: person / empty / none (not scored) / d100 etc.
# Steps where someone moves last G + the seconds actually recorded, so changing GUARD_S keeps the recorded time.
G = GUARD_S
TO_WAIT = "Leave the camera view. Go to the waiting spot."
# --short: same trials and order, fewer repetitions and shorter holds
N_WALK, N_DARK, N_STILL, N_EDGE, N_STEP = (4, 3, 2, 3, 5) if SHORT else (10, 5, 3, 5, 10)
HOLD_D, HOLD_STILL, HOLD_EDGE, T_EMPTY, T_OBJECT = (5, 10, 6, 20, 15) if SHORT else (10, 20, 10, 60, 30)
def walk(n, hold=5, gap=5):
    p = []
    for i in range(n):
        p += [("person", G + hold, f"Pass {i+1}. Walk in and kneel on the 2 meter mark."), ("empty", G + gap, TO_WAIT)]
    return p

TRIALS = {
    "T0": ("Radar distance check", "One person. Tape marks at 1, 2 and 3 meters straight in front of the sensor.",
           [("empty", G + 5, TO_WAIT),
            ("d100", G + HOLD_D, "Kneel still on the 1 meter mark."),
            ("d200", G + HOLD_D, "Kneel still on the 2 meter mark."),
            ("d300", G + HOLD_D, "Kneel still on the 3 meter mark."),
            ("empty", G + 5, TO_WAIT)]),
    "T1": ("Empty scene", "Nobody in view. Lights on.",
           [("empty", T_EMPTY, f"Everyone stay out of view and still for {T_EMPTY} seconds.")]),
    "T2": ("Walk through", "One person, normal pace, lights on.", walk(N_WALK)),
    "T3": ("Hold still", "One person kneeling as still as possible on the 2 meter mark.",
           [("empty", G + 5, "Start at the waiting spot.")] +
           sum([[("person", G + HOLD_STILL, f"Round {i+1}. Walk in and kneel completely still on the 2 meter mark."),
                 ("empty", G + 5, TO_WAIT)] for i in range(N_STILL)], [])),
    "T4": ("Lights off", "Same as walk through, but with the room lights off.",
           [("none", 8, "Turn the lights off now. Friend at the waiting spot.")] + walk(N_DARK) +
           [("none", 3, "You can turn the lights back on.")]),
    "T5": ("Partly visible", "Person kneels at the edge of the camera view, about half their body out of frame.",
           sum([[("person", G + HOLD_EDGE, f"Round {i+1}. Kneel 2 meters out at the edge of the view, half your body out of frame."),
                 ("empty", G + 5, TO_WAIT)] for i in range(N_EDGE)], [])),
    "T6": ("Moving object, no person", "Something moves in view while the person stays out of view.",
           [("empty", T_OBJECT, f"Stay out of view and swing a bag or jacket on a broom handle near the 2 meter mark for {T_OBJECT} seconds.")]),
    "T7": ("Sync check", "Step quickly onto the 2 meter mark and kneel on each Now cue, then leave.",
           sum([[("person", G + 3, "Now!"), ("empty", G + 5, "Out.")] for _ in range(N_STEP)], [])),
    "T8": ("Dry run", "One person. Lights on for the first half, off for the second.",
           [("empty", G + 5, "Lights on. " + TO_WAIT),
            ("person", G + 7, "Walk in and kneel on the 2 meter mark."),
            ("none", 6, "Turn the lights off now."),
            ("empty", G + 5, TO_WAIT),
            ("person", G + 7, "Walk in and kneel on the 2 meter mark."),
            ("none", 3, "You can turn the lights back on.")]),
}

LIGHTS_OFF = {"T4": (1, 2 * N_DARK), "T8": (3, 4)}   # first and last step with the lights off

def guide(tid, pi, label):
    """Where the subject should be and what the lights should be for one step."""
    if label.startswith("d"): where = f"ON CAMERA: kneel still on the {int(label[1:]) // 100} m mark"
    elif label == "person": where = ("ON CAMERA: kneel 2 m out (middle tape) at the edge of view, half out of frame" if tid == "T5" else
                                   "ON CAMERA: kneel on the 2 m mark (middle tape), whole body in frame")
    elif label == "empty":
        where = "OFF CAMERA: out of view, swing the object near the 2 m mark" if tid == "T6" else (
                "OFF CAMERA: nobody in view" if tid == "T1" else "OFF CAMERA: waiting spot, out of view and beyond 3 m")
    else: where = "OFF CAMERA: waiting spot, out of view and beyond 3 m" if pi == 0 else "Stay where you are"
    lights = "ON"
    if tid in LIGHTS_OFF:
        first, last = LIGHTS_OFF[tid]
        if pi == first - 1: lights = "SWITCH OFF NOW"
        elif first <= pi <= last: lights = "OFF"
        elif pi == last + 1: lights = "SWITCH ON NOW"
    return where, lights

ap = argparse.ArgumentParser()
ap.add_argument("--ip", required=True)
ap.add_argument("--port", required=True)
ap.add_argument("--short", action="store_true", help="shorter trials for filming (fewer passes, shorter holds, 6 s guard)")
ap.add_argument("--guard", type=int, help="seconds after each cue left unscored while the person moves into place (default 10, or 6 with --short)")
ap.add_argument("--pause", action="store_true", help="wait for SPACE before each trial instead of going straight into the next one")
ap.add_argument("--trials", default=",".join(t for t in TRIALS if t != "T8"))
ap.add_argument("--show", action="store_true", help="(kept for compatibility; the panel always shows video)")
ap.add_argument("--no-panel", action="store_true", help="run without the on-screen instruction panel")
ap.add_argument("--no-wait", action="store_true", help="start immediately instead of waiting for SPACE")
ap.add_argument("--countdown", type=int, default=10, help="seconds before each trial starts")
ap.add_argument("--save-every", type=int, default=3, help="save every Nth raw camera frame as JPEG (0 = off)")
args = ap.parse_args()

speech = None

def say(text, max_wait=8):
    """Speak without talking over the previous line: wait for it to finish (cut it off after max_wait s)."""
    global speech
    print(f"  >> {text}")
    if speech is not None:
        end = time.time() + max_wait
        while speech.poll() is None and time.time() < end:
            time.sleep(0.05)
        if speech.poll() is None: speech.terminate()
    try: speech = subprocess.Popen(["say", text])
    except FileNotFoundError: speech = None

radar_cm, radar_t = 0, 0.0
radar_ext = ("", "", "", "")   # moving cm, moving energy, still cm, still energy
dev_conf, dev_ms, dev_t = "", "", 0.0   # on-device person score (camera_radar_tflm firmware only)
def read_radar():
    global radar_cm, radar_t, radar_ext, dev_conf, dev_ms, dev_t
    ser = serial.Serial(args.port, 115200, timeout=1)
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if line.startswith("R,"):
            try:
                v = [int(x) for x in line[2:].split(",")]   # R,cm,mov_cm,mov_en,still_cm,still_en (old firmware: R,cm)
                ext = tuple(v[1:5]) if len(v) >= 5 else ("", "", "", "")
                radar_cm, radar_ext, radar_t = v[0], ext, time.time()
            except ValueError: pass
        elif line.startswith("P,"):
            try:
                v = [int(x) for x in line[2:].split(",")]   # P,score x1000,invoke ms,frame-to-score ms
                dev_conf, dev_ms, dev_t = v[0] / 1000, v[1], time.time()
            except (ValueError, IndexError): pass
threading.Thread(target=read_radar, daemon=True).start()

model = YOLO("yolov8n.pt")

class Stream:  # always hands back the newest frame so slow inference doesn't build a backlog
    # One thread owns the capture. Reads time out after 2 s, and a stalled MJPEG connection is reopened.
    def __init__(self, url):
        self.url = url
        self.cap = self.open()
        if not self.cap.isOpened():
            raise SystemExit("Could not open the camera stream. Is the Mac on the same Wi-Fi as the board?")
        self.frame, self.t = None, time.time()
        self.reconnects = 0
        threading.Thread(target=self.loop, daemon=True).start()
    def open(self):
        return cv2.VideoCapture(self.url, cv2.CAP_FFMPEG,
                                [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 3000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 2000])
    def loop(self):
        while True:
            ok, f = self.cap.read()
            if ok:
                self.frame, self.t = f, time.time()
            elif time.time() - self.t > 2:
                self.cap.release()
                self.cap = self.open()
                self.reconnects += 1
                time.sleep(0.2)
            else:
                time.sleep(0.05)
    def read(self):
        return self.frame
    def age_ms(self):
        return (time.time() - self.t) * 1000
stream = Stream(f"http://{args.ip}:81/stream")
while stream.read() is None: time.sleep(0.1)


# ---------- on-screen instruction panel ----------
import numpy as np
W, H = 1400, 800
WHITE, YELLOW, GREEN, RED, GRAY = (255, 255, 255), (0, 220, 255), (80, 220, 80), (80, 80, 255), (170, 170, 170)

def wrap(text, scale, thick, width):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)[0][0] > width and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def put(img, text, x, y, scale, color, thick=2, width=None):
    lines = wrap(text, scale, thick, width) if width else [text]
    h = int(42 * scale) + 8
    for i, ln in enumerate(lines):
        cv2.putText(img, ln, (x, y + i * h), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)
    return y + len(lines) * h

last_q = 0.0

def panel(header, now_text, remaining, next_text, video=None, status="", now_color=YELLOW, where=None, lights=None,
          moving=None, alert=None):
    global last_q
    if args.no_panel: return None
    img = np.zeros((H, W, 3), np.uint8)
    vx, vw = W - 590, 560                     # right column: video, status, timer
    tw = vx - 60                              # left column width
    put(img, header, 30, 50, 1.0, GRAY, 2, tw)
    if video is not None:
        img[90:510, vx:vx + vw] = cv2.resize(video, (vw, 420))
    y = 550
    if status:
        y = put(img, status, vx, y, 0.65, WHITE, 2, vw)
    if remaining is not None:
        put(img, f"{remaining:0.0f}s", vx, max(y + 100, 720), 3.5, WHITE, 8)
    y = 100
    if alert:
        y = put(img, alert, 30, y, 0.95, RED, 3, tw)
    elif moving is not None:
        y = put(img, f"MOVE NOW - not recorded for {moving:0.0f}s" if moving > 0 else "IN POSITION - recording",
                30, y, 0.95, YELLOW if moving > 0 else GREEN, 2, tw)
    y = put(img, "NOW:", 30, y + 10, 1.0, GRAY, 2)
    y = put(img, now_text, 30, y + 20, 1.35, now_color, 3, tw)
    for label, text, color in (("WHERE: ", where, WHITE),
                               ("LIGHTS: ", lights, GREEN if lights and lights.startswith("ON") else RED),
                               ("NEXT: ", next_text, GRAY)):
        if text:
            y = put(img, label + text, 30, y + 25, 0.8, color, 2, tw)
    put(img, "q twice = quit", W - 190, H - 15, 0.6, GRAY, 1)
    cv2.imshow("LoCoFusion trials", img)
    k = cv2.waitKey(1) & 0xFF
    if k == ord("q"):
        if time.time() - last_q < 2: raise KeyboardInterrupt
        last_q = time.time()
        print("  (press q again within 2 s to quit)")
    return k


out = f"results_{datetime.now():%Y%m%d_%H%M%S}"
os.makedirs(out)

def run_trial(tid, next_tid):
    name, setup, phases = TRIALS[tid]
    print(f"\n=== {tid}: {name} ({sum(p[1] for p in phases)} s, {len(phases)} steps) ===\n  Setup: {setup}")
    say(f"Trial {tid[1:]}: {name}. {setup} Starting in {args.countdown} seconds.")
    header = f"Trial {tid[1:]} of {len(ORDER)-1}: {name}"
    cd_start = time.time()
    while time.time() - cd_start < args.countdown:
        panel(header, "GET READY. " + setup, args.countdown - (time.time() - cd_start), phases[0][2],
              stream.read(), now_color=GREEN)
        time.sleep(0.05)
    rows, cues = [], []
    t0 = time.time()
    snap_saved = False
    frame_dir = f"{out}/frames/{tid}"
    if args.save_every > 0: os.makedirs(frame_dir, exist_ok=True)
    n_frame = 0
    stale_warned = cam_warned = False
    with open(f"{out}/{tid}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for pi, (label, dur, text) in enumerate(phases):
            where, lights = guide(tid, pi, label)
            print(f"  [{tid} step {pi+1}/{len(phases)}] {dur} s | where: {where} | lights: {lights}")
            say(text)
            start = time.time()
            cues.append((start - t0, label))
            if pi + 1 < len(phases): nxt = phases[pi + 1][2]
            elif next_tid: nxt = f"Trial {next_tid[1:]}: {TRIALS[next_tid][0]}"
            else: nxt = "Finished"
            color = YELLOW if label in ("person",) or label.startswith("d") else (GRAY if label == "none" else WHITE)
            while time.time() - start < dur:
                frame, cam_age = stream.read(), stream.age_ms()
                ti = time.time()
                res = model(frame, classes=[0], verbose=False)[0]
                infer_ms = (time.time() - ti) * 1000
                conf = float(res.boxes.conf.max()) if len(res.boxes) else 0.0
                d, ext, age = radar_cm, radar_ext, (time.time() - radar_t) * 1000
                bright = float(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean())
                dark = bright < DARK_LUMA
                state = "" if ext[0] == "" else (1 if ext[0] else 0) + (2 if ext[2] else 0)   # 0 none, 1 moving, 2 still, 3 both
                cam_pred = conf > CAM_STRONG
                if ext[0] == "": radar_pred = RADAR_MIN <= d <= RADAR_MAX
                else: radar_pred = any(RADAR_MIN <= x <= RADAR_MAX for x in (ext[0], ext[2]))   # moving or still target in range
                fused = cam_pred or (radar_pred and conf > CAM_WEAK)
                dark_pred = cam_pred or (radar_pred and (conf > CAM_WEAK or dark))
                lab = label if time.time() - start >= GUARD_S else "none"
                frame_file = ""
                if args.save_every > 0 and n_frame % args.save_every == 0:
                    frame_file = f"frames/{tid}/{n_frame:06d}.jpg"
                    cv2.imwrite(f"{out}/{frame_file}", frame)
                n_frame += 1
                row = [round(time.time() - t0, 2), pi, lab, round(conf, 3), d, round(age), int(cam_pred), int(radar_pred), int(fused), round(infer_ms, 1),
                       round(bright, 1), int(dark), int(dark_pred), state, *ext, frame_file, round(cam_age),
                       dev_conf, dev_ms, round((time.time() - dev_t) * 1000) if dev_t else ""]
                w.writerow(row); rows.append(row)
                if label == "person" and not snap_saved and time.time() - start > 2:
                    cv2.imwrite(f"{out}/{tid}_snapshot.jpg", res.plot()); snap_saved = True
                dev_txt = f"   device {dev_conf:.2f}" if dev_t and time.time() - dev_t < 1 else ""
                status = (f"camera {conf:.2f}{dev_txt}   radar {d} cm   light {bright:.0f}   "
                          f"fused: {'PERSON' if fused else 'empty'}   dark rule: {'PERSON' if dark_pred else 'empty'}")
                room = "dark" if dark else "lit"
                now_where = f"{where}   (radar now: {d / 100:.1f} m)" if d else f"{where}   (radar: no target)"
                now_lights = f"{lights}   (measured: {bright:.0f}/255, {room})"
                panel(header + f"   (step {pi+1}/{len(phases)})", text, dur - (time.time() - start), nxt,
                      res.plot(), status, color, now_where, now_lights, max(0.0, GUARD_S - (time.time() - start)),
                      "RADAR DATA STOPPED - quit (q twice) and restart the board" if age > 1000 else
                      "CAMERA FROZE - reconnecting..." if cam_age > 1000 else None)
                if age > 1000 and not stale_warned:
                    print(f"  WARNING: no radar data for {age / 1000:.0f} s - restart the board and redo this trial")
                    stale_warned = True
                if cam_age > 1000 and not cam_warned:
                    print(f"  WARNING: camera picture froze - reconnecting (frozen frames are marked and skipped in analysis)")
                    cam_warned = True
                if cam_age < 500: cam_warned = False
    say(f"Trial {tid[1:]} done.")
    return rows, cues

def metrics(rows, col):
    tp = sum(1 for r in rows if r[2] == "person" and r[col]); fn = sum(1 for r in rows if r[2] == "person" and not r[col])
    fp = sum(1 for r in rows if r[2] == "empty" and r[col]);  tn = sum(1 for r in rows if r[2] == "empty" and not r[col])
    n = tp + tn + fp + fn
    if n == 0: return None
    rec = tp / (tp + fn) if tp + fn else None
    fpr = fp / (fp + tn) if fp + tn else None
    return dict(acc=(tp + tn) / n, rec=rec, fpr=fpr, n_p=tp + fn, n_e=fp + tn)

def pct(x): return "n/a" if x is None else f"{x:.0%}"

def sync_offsets(rows, cues):
    offs = []
    for (tc, lab) in cues:
        if lab != "person": continue
        win = [r for r in rows if tc <= r[0] <= tc + G + 3]
        tcam = next((r[0] for r in win if r[6]), None)
        trad = next((r[0] for r in win if r[7]), None)
        if tcam is not None and trad is not None:
            offs.append((tcam - tc, trad - tc))
    return offs

summary = ["# LoCoFusion midterm results", "", f"Run {datetime.now():%Y-%m-%d %H:%M}, camera {args.ip}, radar {args.port}",
           f"Rules: radar person = moving or still target {RADAR_MIN}-{RADAR_MAX} cm; camera person = conf > {CAM_STRONG}; "
           f"fusion = camera > {CAM_STRONG} OR (radar AND camera > {CAM_WEAK}); "
           f"dark rule = camera > {CAM_STRONG} OR (radar AND (camera > {CAM_WEAK} OR brightness < {DARK_LUMA}))", ""]
APPROACHES = (("Camera only", 6), ("Radar only", 7), ("Rule fusion", 8), ("Dark rule", DARK_COL))
all_rows = []
ORDER = [t.strip() for t in args.trials.split(",") if t.strip()]
if not args.no_panel and not args.no_wait:
    say("Ready. Press space on the laptop to start.")
    while True:
        k = panel("LoCoFusion midterm trials", "Press SPACE to start", None,
                  f"Trial {ORDER[0][1:]}: {TRIALS[ORDER[0]][0]}", stream.read(), now_color=GREEN)
        if k == ord(" "): break
        time.sleep(0.03)
say("Starting the LoCoFusion experiments.")
for i, tid in enumerate(ORDER):
    if args.pause and i > 0 and not args.no_panel:
        say(f"Trial {ORDER[i-1][1:]} done. Press space when you are ready for trial {tid[1:]}.")
        while panel("Paused between trials", "Press SPACE to start the next trial", None,
                    f"Trial {tid[1:]}: {TRIALS[tid][0]}", stream.read(), now_color=GREEN) != ord(" "):
            time.sleep(0.03)
    rows, cues = run_trial(tid, ORDER[i + 1] if i + 1 < len(ORDER) else None)
    all_rows += rows
    name = TRIALS[tid][0]
    summary += [f"## {tid}: {name}", ""]
    if tid == "T0":
        summary += ["| True distance | Radar mean (cm) | Radar std (cm) | Readings |", "| --- | --- | --- | --- |"]
        for lab in ("d100", "d200", "d300"):
            ds = [r[4] for r in rows if r[2] == lab]
            if ds:
                summary.append(f"| {lab[1:]} cm | {statistics.mean(ds):.0f} | {statistics.pstdev(ds):.0f} | {len(ds)} |")
        summary.append("")
        continue
    summary += ["| Approach | Accuracy | Recall (person caught) | False-positive rate | Frames (person / empty) |",
                "| --- | --- | --- | --- | --- |"]
    for nm, col in APPROACHES:
        m = metrics(rows, col)
        if m: summary.append(f"| {nm} | {pct(m['acc'])} | {pct(m['rec'])} | {pct(m['fpr'])} | {m['n_p']} / {m['n_e']} |")
    if len(rows) > 1:
        summary += ["", f"Frame rate: {len(rows) / (rows[-1][0] - rows[0][0]):.1f} frames/s"]
    if tid == "T8":
        summary += ["", "| Phase | Label | Mean brightness | Frames |", "| --- | --- | --- | --- |"]
        for pi in sorted({r[1] for r in rows}):
            b = [r[10] for r in rows if r[1] == pi]
            summary.append(f"| {pi} | {TRIALS['T8'][2][pi][0]} | {statistics.mean(b):.0f} | {len(b)} |")
    if tid == "T7":
        offs = sync_offsets(rows, cues)
        if offs:
            cam = [o[0] for o in offs]; rad = [o[1] for o in offs]; diff = [o[1] - o[0] for o in offs]
            summary += ["", f"Detection delay after cue ({len(offs)} of 10 step-ins detected by both): camera {statistics.mean(cam)*1000:.0f} ms, "
                        f"radar {statistics.mean(rad)*1000:.0f} ms, radar minus camera {statistics.mean(diff)*1000:+.0f} ms "
                        f"(std {statistics.pstdev(diff)*1000:.0f} ms)"]
    summary.append("")

summary += ["## All scored trials combined", "", "| Approach | Accuracy | Recall | False-positive rate |", "| --- | --- | --- | --- |"]
scored = [r for r in all_rows if r[2] in ("person", "empty")]
for nm, col in APPROACHES:
    m = metrics(scored, col)
    if m: summary.append(f"| {nm} | {pct(m['acc'])} | {pct(m['rec'])} | {pct(m['fpr'])} |")
if all_rows:
    summary += ["", f"Mean camera inference on laptop: {statistics.mean(r[9] for r in all_rows):.0f} ms/frame; "
                f"mean radar sample age: {statistics.mean(r[5] for r in all_rows):.0f} ms"]

open(f"{out}/summary.md", "w").write("\n".join(summary) + "\n")
print("\n" + "\n".join(summary))
print(f"\nSaved to {out}/")
say("All trials finished.")
