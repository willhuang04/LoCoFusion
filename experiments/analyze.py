"""
LoCoFusion offline analysis: re-scores every detector from the logged trial CSVs, so thresholds can be
changed without re-recording.

Usage:
  python3 analyze.py results_20261109_231352
  python3 analyze.py results_A results_B --dark 30 --rmin 80 --rmax 250
  python3 analyze.py results_A results_B --train results_A      # tune on A, report on B
  python3 analyze.py results_A --moving-only                     # radar counts moving targets only
  python3 analyze.py results_A results_B --min-energy 40          # ignore radar targets weaker than 40
  python3 analyze.py results_A results_B --lr-smooth 1/1          # logistic regression without smoothing
  python3 analyze.py results_A results_B --camera device          # use the on-device TFLM score instead of YOLO
  python3 analyze.py results_A results_B --release-quiet 2         # camera must be quiet 2 s before the light-only release

Writes the report to analysis.md (change with --out) and prints it.
"""
import argparse, csv, glob, itertools, os, statistics
from datetime import datetime

CONDITIONS = {"T1": "Empty", "T2": "Walk", "T3": "Still", "T4": "Dark", "T5": "Partial", "T6": "Object", "T7": "Step-in", "T8": "Dry run"}

ap = argparse.ArgumentParser()
ap.add_argument("folders", nargs="+", help="results_* folders to report on")
ap.add_argument("--train", nargs="*", default=[], help="folders used only to tune thresholds")
ap.add_argument("--cam-strong", type=float, default=0.6)
ap.add_argument("--cam-weak", type=float, default=0.3)
ap.add_argument("--rmin", type=float, default=60)
ap.add_argument("--rmax", type=float, default=300)
ap.add_argument("--dark", type=float, default=40, help="brightness below this counts as dark")
ap.add_argument("--moving-only", action="store_true", help="radar counts moving targets only (new logs)")
ap.add_argument("--min-energy", type=float, default=0, help="radar targets weaker than this (0-100) are ignored (new logs)")
ap.add_argument("--guard", type=float, default=0, help="also leave this many seconds after each cue unscored")
ap.add_argument("--max-radar-age", type=float, default=1000, help="skip frames whose radar reading is older (ms)")
ap.add_argument("--max-frame-age", type=float, default=1000, help="skip frames whose camera picture is older (ms)")
ap.add_argument("--lr-smooth", default="7/10", help="K/N: logistic regression says person only if K of its last N frames do (1/1 = off)")
ap.add_argument("--wake-hold", type=float, default=2, help="seconds YOLO stays on after the radar last saw a target")
ap.add_argument("--release-quiet", type=float, default=1.0, help="seconds the camera must stay quiet in the light before the fast-release model lets go")
ap.add_argument("--camera", choices=["yolo", "device"], default="yolo", help="camera score: laptop YOLO or on-device TFLM (camera_radar_tflm logs)")
ap.add_argument("--target-fa", type=float, help="false-alarm rate for the matched comparison (default: camera only)")
ap.add_argument("--out", default="analysis.md")
args = ap.parse_args()


def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def load(folder):
    trials = []
    for path in sorted(glob.glob(os.path.join(folder, "T*.csv"))):
        tid = os.path.basename(path)[:-4]
        if tid not in CONDITIONS: continue
        with open(path) as f:
            rows = [dict(t=float(r["t_s"]), phase=int(r["phase"]), label=r["label"], conf=float(r["cam_conf"]),
                         cm=num(r["radar_cm"]), mov=num(r.get("mov_cm")), still=num(r.get("still_cm")), bright=num(r.get("brightness")),
                         me=num(r.get("mov_energy")), se=num(r.get("still_energy")),
                         infer=num(r.get("infer_ms")), age=num(r.get("radar_age_ms")), fage=num(r.get("frame_age_ms")),
                         dev=num(r.get("dev_conf")), dev_ms=num(r.get("dev_ms")), dage=num(r.get("dev_age_ms"))) for r in csv.DictReader(f)]
        if args.camera == "device":
            if all(r["dev"] is None for r in rows): raise SystemExit(f"{folder} {tid}: no on-device score (dev_conf); record with camera_radar_tflm")
            gone = 0
            for r in rows:
                if r["dev"] is None or r["dage"] is None or r["dage"] > args.max_frame_age:
                    gone += r["label"] != "none"; r["label"] = "none"; r["conf"] = 0.0
                else: r["conf"] = r["dev"]
            if gone: print(f"Note: {folder} {tid}: skipped {gone} scored frames with no recent on-device score")
        stale = sum(1 for r in rows if r["age"] is not None and r["age"] > args.max_radar_age and r["label"] != "none")
        for r in rows:
            if r["age"] is not None and r["age"] > args.max_radar_age: r["label"] = "none"
        if stale: print(f"Note: {folder} {tid}: skipped {stale} scored frames with radar data older than {args.max_radar_age:.0f} ms")
        frozen = sum(1 for r in rows if r["fage"] is not None and r["fage"] > args.max_frame_age and r["label"] != "none")
        for r in rows:
            if r["fage"] is not None and r["fage"] > args.max_frame_age: r["label"] = "none"
        if frozen: print(f"Note: {folder} {tid}: skipped {frozen} scored frames with a frozen camera picture")
        if args.guard:
            start = {}
            for r in rows:
                start.setdefault(r["phase"], r["t"])
                if r["t"] - start[r["phase"]] < args.guard: r["label"] = "none"
        if rows: trials.append((folder, tid, rows))
    if not trials: raise SystemExit(f"No trial CSVs (T1-T8) found in {folder}")
    return trials


# ---------- detectors (same rules as run_trials.py, with adjustable thresholds) ----------
def targets(r, p):
    # (distance, strength) of the radar targets that may count; old logs have one distance and no strength
    if r["mov"] is None: return [(r["cm"], None)]
    return [(r["mov"], r["me"])] if p["moving_only"] else [(r["mov"], r["me"]), (r["still"], r["se"])]

def radar_hit(r, p):
    # a moving or still target in range counts (the back wall is a still target beyond range); weak targets,
    # such as the fading reading the LD2410C holds for a few seconds after someone leaves, can be ignored
    return any(d is not None and p["rmin"] <= d <= p["rmax"] and (e is None or e >= p["energy"]) for d, e in targets(r, p))

def camera(r, p): return r["conf"] > p["strong"]
def radar(r, p): return radar_hit(r, p)
def fusion(r, p): return r["conf"] > p["strong"] or (radar_hit(r, p) and r["conf"] > p["weak"])
def dark_rule(r, p):
    if r["bright"] is None: return None
    return r["conf"] > p["strong"] or (radar_hit(r, p) and (r["conf"] > p["weak"] or r["bright"] < p["dark"]))

def gated(r, p):
    # the radar must agree: camera alone never decides, so things that only look like people are rejected
    if r["bright"] is None: return None
    return radar_hit(r, p) and (r["conf"] > p["weak"] or r["bright"] < p["dark"])

DETECTORS = [("Camera only", camera), ("Radar only", radar), ("Rule fusion", fusion), ("Dark rule", dark_rule),
             ("Radar-gated", gated)]

ENERGY = [0, 20, 40, 60]
GRID = {
    "Camera only": dict(strong=[0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]),
    "Radar only": dict(rmin=[30, 60, 90, 120], rmax=[150, 200, 250, 300, 400], energy=ENERGY),
    "Rule fusion": dict(strong=[0.5, 0.6, 0.7, 0.8], weak=[0.1, 0.2, 0.3, 0.4], rmin=[60, 90],
                        rmax=[200, 250, 300], energy=ENERGY),
    "Dark rule": dict(strong=[0.5, 0.6, 0.7, 0.8], weak=[0.1, 0.2, 0.3, 0.4], rmin=[60, 90],
                      rmax=[200, 250, 300], dark=[30, 40, 60], energy=ENERGY),
    "Radar-gated": dict(weak=[0.05, 0.1, 0.2, 0.3, 0.4], rmin=[60, 90], rmax=[200, 250, 300], dark=[30, 40, 60],
                        energy=ENERGY),
}


# ---------- metrics ----------
def counts(rows, det, p):
    tp = fn = fp = tn = 0
    for r in rows:
        if r["label"] not in ("person", "empty"): continue
        y = det(r, p)
        if y is None: return None
        if r["label"] == "person":
            if y: tp += 1
            else: fn += 1
        elif y: fp += 1
        else: tn += 1
    return tp, fn, fp, tn

def rates(c):
    if c is None: return None
    tp, fn, fp, tn = c
    return dict(rec=tp / (tp + fn) if tp + fn else None, fa=fp / (fp + tn) if fp + tn else None, n_p=tp + fn, n_e=fp + tn)

def score(trials, det, p):
    total = [0, 0, 0, 0]
    for _, _, rows in trials:
        c = counts(rows, det, p)
        if c is None: return None
        total = [a + b for a, b in zip(total, c)]
    return rates(total)

def passes(trials, det, p):
    # a pass (one "person" step of the script) is caught if the detector says person on at least half its frames
    caught = n = 0
    for _, _, rows in trials:
        groups = {}
        for r in rows:
            if r["label"] == "person": groups.setdefault(r["phase"], []).append(det(r, p))
        for g in groups.values():
            if None in g: return None
            n += 1
            caught += sum(g) >= len(g) / 2
    return (caught, n) if n else None

def delays(trials, det, p):
    # seconds from the spoken cue (first frame of the step) to the first frame the detector says person
    out = []
    for _, _, rows in trials:
        phases = {}
        for r in rows: phases.setdefault(r["phase"], []).append(r)
        for ph in phases.values():
            if not any(r["label"] == "person" for r in ph): continue
            if det(ph[0], p) is None: return None
            hits = [r["t"] for r in ph if det(r, p)]
            out.append(hits[0] - ph[0]["t"] if hits else None)
    return out

def tune(trials, name, det, base, target):
    keys = list(GRID[name])
    best = None
    for combo in itertools.product(*(GRID[name][k] for k in keys)):
        p = dict(base, **dict(zip(keys, combo)))
        if "weak" in keys and "strong" in keys and p["weak"] >= p["strong"]: continue
        m = score(trials, det, p)
        if m is None: return None
        if m["fa"] is None or m["rec"] is None or m["fa"] > target: continue
        if best is None or (m["rec"], -m["fa"]) > (best[1]["rec"], -best[1]["fa"]):
            best = (p, m)
    return best


def pct(x): return "n/a" if x is None else f"{x:.0%}"
def cell(m): return "n/a" if m is None else f"{pct(m['rec'])} / {pct(m['fa'])}"


# ---------- report ----------
train_set = set(args.train)
report_folders = [f for f in args.folders if f not in train_set]
if not report_folders: raise SystemExit("Every folder is in --train; nothing left to report on.")
report = [t for f in report_folders for t in load(f)]
tuning = [t for f in args.train for t in load(f)] if args.train else report

base = dict(strong=args.cam_strong, weak=args.cam_weak, rmin=args.rmin, rmax=args.rmax, dark=args.dark,
            moving_only=args.moving_only, energy=args.min_energy)
if args.moving_only and all(r["mov"] is None for _, _, rows in report for r in rows):
    print("Note: these logs have no moving-target column; --moving-only falls back to radar_cm.")

out = ["# LoCoFusion offline analysis", "",
       f"Generated {datetime.now():%Y-%m-%d %H:%M}. Report on: {', '.join(report_folders)}"
       + (f". Tuned on: {', '.join(args.train)}" if args.train else ""), "",
       f"Settings: {'camera score from the on-device TFLM model; ' if args.camera == 'device' else ''}camera > {args.cam_strong}; weak camera > {args.cam_weak}; radar {args.rmin:.0f}-{args.rmax:.0f} cm"
       f"{' (moving targets only)' if args.moving_only else ''}"
       + (f", strength at least {args.min_energy:.0f}" if args.min_energy else "") + f"; dark = brightness < {args.dark:.0f}"
       + (f"; extra {args.guard:.0f} s unscored after each cue" if args.guard else ""), "",
       "Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).", ""]

# ---------- learned fusion: logistic regression on camera, radar and brightness ----------
def features(r):
    inr = [(d, e) for d, e in ((r["mov"], r["me"]), (r["still"], r["se"])) if d and args.rmin <= d <= args.rmax]
    radar_in = 1.0 if inr else 0.0
    strength = max((e or 0) for _, e in inr) / 100 if inr else 0.0
    moving = 1.0 if r["mov"] and args.rmin <= r["mov"] <= args.rmax else 0.0
    dark = 1.0 if r["bright"] < args.dark else 0.0
    return [r["conf"], radar_in, strength, moving, dark, radar_in * dark, r["conf"] * radar_in]
FEATURES = ["camera conf", "radar target in range", "radar strength", "moving target in range", "dark",
            "radar x dark", "camera x radar"]

def has_features(trials):
    return all(r["bright"] is not None and r["mov"] is not None for _, _, rows in trials for r in rows)

def fit(trials):
    from sklearn.linear_model import LogisticRegression
    X = [features(r) for _, _, rows in trials for r in rows if r["label"] in ("person", "empty")]
    y = [r["label"] == "person" for _, _, rows in trials for r in rows if r["label"] in ("person", "empty")]
    return LogisticRegression(class_weight="balanced", max_iter=1000).fit(X, y)

def predict(model, trials, key="lr", awake=None):
    # awake: row key that says whether YOLO ran on this frame; when it did not, the camera confidence is 0
    for _, _, rows in trials:
        X = [features(dict(r, conf=0.0) if awake and not r[awake] else r) for r in rows]
        probs = model.predict_proba(X)[:, 1]
        for r, pr in zip(rows, probs): r[key] = bool(pr >= 0.5)

lr_note, lr_models, lr_for = None, [], {}
if has_features(report) and (not args.train or has_features(tuning)):
    if args.train:
        m = fit(tuning); predict(m, report); lr_models.append(("tuning folders", m))
        lr_for = {f: m for f in report_folders}
        lr_note = f"Trained on {', '.join(args.train)}, scored on the report folders."
    elif len(report_folders) >= 2:
        for f in report_folders:   # leave one folder (one subject) out: never scored on data it was trained on
            m = fit([t for t in report if t[0] != f]); predict(m, [t for t in report if t[0] == f])
            lr_models.append((f"all but {os.path.basename(f.rstrip('/'))}", m))
            lr_for[f] = m
        lr_note = "Each folder is scored by a model trained only on the other folders (leave one subject out)."
if lr_note:
    DETECTORS.append(("Logistic regression", lambda r, p: r["lr"]))


# ---------- smoothing: person only if at least k of the last n frames said person ----------
def smoothed(name, det, p, k, n):
    key = f"sm:{name}:{k}/{n}"
    for _, _, rows in report:
        win = []
        for r in rows:   # every frame in time order, including unscored ones, as a live system would see them
            y = det(r, p)
            if y is None: return lambda r, p: None
            win.append(bool(y))
            if len(win) > n: win.pop(0)
            r[key] = sum(win) >= k
    return lambda r, p, key=key: r[key]

RAW = list(DETECTORS)
LR_K, LR_N = (int(x) for x in args.lr_smooth.split("/"))
if lr_note and LR_N > 1:   # only the learned model is smoothed: it removes its short flickers; the rules gain nothing
    DETECTORS = [(name, d if name != "Logistic regression" else smoothed(name, d, base, LR_K, LR_N)) for name, d in RAW]
    out[4] += f"; logistic regression smoothed: person only if {LR_K} of its last {LR_N} frames say so"

# ---------- fast release: logistic regression, but in the light the camera can end a detection ----------
def fast_release(det, p, quiet, need_seen=True):
    # the radar keeps a fading target for seconds after someone leaves, which holds the model on; in the light,
    # once the camera has lost the person for `quiet` seconds, say empty. With need_seen, only a person the camera
    # saw during this detection can be released this way, so a person the camera never sees is still detected.
    key = f"fr:{quiet}:{need_seen}"
    for _, _, rows in report:
        last_cam, seen, on = None, False, False
        for r in rows:
            y = bool(det(r, p))
            if not y: seen, on = False, False
            elif not on: on, seen = True, False
            if r["conf"] > p["weak"]: last_cam, seen = r["t"], seen or y
            lit = r["bright"] >= p["dark"]
            quiet_now = last_cam is None or r["t"] - last_cam >= quiet
            r[key] = y and not (lit and quiet_now and (seen or not need_seen))
    return lambda r, p, key=key: r[key]

if lr_note:
    lr_det = dict(DETECTORS)["Logistic regression"]
    DETECTORS.append(("LR, camera release", fast_release(lr_det, base, args.release_quiet)))


out += ["## By condition", "", "| Trial | Condition | Frames (person / empty) | " + " | ".join(n for n, _ in DETECTORS) + " |",
        "| --- | --- | --- | " + " | ".join("---" for _ in DETECTORS) + " |"]
for tid, cond in CONDITIONS.items():
    sub = [t for t in report if t[1] == tid]
    if not sub: continue
    ms = [score(sub, d, base) for _, d in DETECTORS]
    m0 = ms[0]
    out.append(f"| {tid} | {cond} | {m0['n_p']} / {m0['n_e']} | " + " | ".join(cell(m) for m in ms) + " |")

out += ["", "## All trials combined", "", "| Approach | Recall | False-alarm rate | Passes caught |", "| --- | --- | --- | --- |"]
for name, d in DETECTORS:
    m, ps = score(report, d, base), passes(report, d, base)
    if m is None: out.append(f"| {name} | n/a | n/a | n/a |"); continue
    out.append(f"| {name} | {pct(m['rec'])} | {pct(m['fa'])} | " + (f"{ps[0]} of {ps[1]}" if ps else "n/a") + " |")

cam_tune = score(tuning, camera, base)
target = args.target_fa if args.target_fa is not None else cam_tune["fa"]
out += ["", f"## Recall at matched false-alarm rate (at most {pct(target)})", "",
        "Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate"
        + (" on the tuning folders, then scored on the report folders." if args.train else
           ". Tuned and scored on the same data, so these numbers are optimistic; use --train for a fair split."), "",
        "| Approach | Chosen settings | Recall | False-alarm rate |", "| --- | --- | --- | --- |"]
for name, d in RAW:
    if name not in GRID:
        m = score(report, dict(DETECTORS)[name], base)
        out.append(f"| {name} | learned (no thresholds to search) | {pct(m['rec'])} | {pct(m['fa'])} |"); continue
    if score(tuning, d, base) is None:
        out.append(f"| {name} | n/a (no brightness column in these logs) | n/a | n/a |"); continue
    best = tune(tuning, name, d, base, target)
    if best is None:
        out.append(f"| {name} | no setting stays within the target | n/a | n/a |"); continue
    p = best[0]
    m = score(report, d, p)
    chosen = ", ".join(f"{k}={p[k]}" for k in GRID[name])
    out.append(f"| {name} | {chosen} | {pct(m['rec'])} | {pct(m['fa'])} |")

step = [t for t in report if t[1] == "T7"]
if step:
    out += ["", "## Detection delay (T7 step-ins)", "", "Seconds from the spoken cue to the first person decision.", "",
            "| Approach | Median (s) | Mean (s) | Missed |", "| --- | --- | --- | --- |"]
    for name, d in DETECTORS:
        ds = delays(step, d, base)
        if ds is None: out.append(f"| {name} | n/a | n/a | n/a |"); continue
        hit = [x for x in ds if x is not None]
        med = f"{statistics.median(hit):.2f}" if hit else "n/a"
        mean = f"{statistics.mean(hit):.2f}" if hit else "n/a"
        out.append(f"| {name} | {med} | {mean} | {len(ds) - len(hit)} of {len(ds)} |")

# ---------- release time: how long an approach keeps saying person after the person is told to leave ----------
LIT, DARK = ("T2", "T3", "T5", "T7"), ("T4",)
def releases(trials, det, p, quiet=1.0):
    # for each empty step that follows a person step: seconds from the leave cue until the detector says empty
    # and stays empty for at least `quiet` seconds (None if that never happens before the next step)
    out = []
    for _, _, rows in trials:
        phases = {}
        for r in rows: phases.setdefault(r["phase"], []).append(r)
        for ph, rs in phases.items():
            prev = phases.get(ph - 1)
            if not prev or not any(r["label"] == "empty" for r in rs) or not any(r["label"] == "person" for r in prev):
                continue
            if det(rs[0], p) is None: return None
            cue, start, rel = rs[0]["t"], None, None
            for r in rs:
                if det(r, p): start = None
                elif start is None: start = r["t"]
                if start is not None and r["t"] - start >= quiet: rel = start - cue; break
            out.append(rel)
    return out

def spread(xs):
    hit = sorted(x for x in xs if x is not None)
    if not hit: return "n/a", "n/a"
    return f"{statistics.median(hit):.1f}", f"{hit[min(len(hit) - 1, int(0.9 * len(hit)))]:.1f}"

lit_trials = [t for t in report if t[1] in LIT]
dark_t = [t for t in report if t[1] in DARK]
if lit_trials or dark_t:
    out += ["", "## Release time (after the leave cue)", "",
            "Seconds from the spoken \"leave\" cue until the approach says empty and stays empty for at least 1 s. "
            "Includes the time the person takes to walk out, so compare approaches against each other: the camera "
            "lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds "
            "after they leave. Lit = T2, T3, T5, T7; dark = T4.", "",
            "| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |",
            "| --- | --- | --- | --- | --- | --- |"]
    rel_rows = list(DETECTORS)
    if args.min_energy:
        rel_rows.insert(2, ("Radar only, no strength filter", lambda r, p: radar(r, dict(p, energy=0))))
    for name, d in rel_rows:
        rl, rd = releases(lit_trials, d, base), releases(dark_t, d, base)
        if rl is None or rd is None: out.append(f"| {name} | n/a | n/a | n/a | n/a | n/a |"); continue
        never = sum(x is None for x in rl + rd)
        out.append(f"| {name} | {' | '.join(spread(rl))} | {' | '.join(spread(rd))} | {never} of {len(rl) + len(rd)} |")

WINDOWS = [(1, 1), (3, 5), (7, 10), (14, 20)]
dark_trials = [t for t in report if t[1] == "T4"]
out += ["", "## Smoothing", "",
        "Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). "
        "Fewer false alarms from one-frame blips, at the cost of reacting a little later. "
        f"The other tables smooth only the logistic regression ({LR_K} of {LR_N}); the rules are left unsmoothed.", "",
        "| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |",
        "| --- | --- | --- | --- | --- | --- |"]
for name, d in RAW:
    for k, n in WINDOWS:
        sd = smoothed(name, d, base, k, n)
        m = score(report, sd, base)
        if m is None: out.append(f"| {name} | {k} of {n} | n/a | n/a | n/a | n/a |"); continue
        md = score(dark_trials, sd, base) if dark_trials else None
        ds = delays(step, sd, base) if step else None
        hit = [x for x in ds if x is not None] if ds else []
        win = "off" if n == 1 else f"{k} of {n}"
        out.append(f"| {name} | {win} | {pct(m['rec'])} | {pct(m['fa'])} | " + (pct(md["fa"]) if md else "n/a")
                   + " | " + (f"{statistics.median(hit):.2f}" if hit else "n/a") + " |")

# ---------- radar wakes the camera: YOLO runs only while the radar sees something ----------
def mark_awake(key, p, hold):
    for _, _, rows in report:
        last = None
        for r in rows:
            if radar_hit(r, p): last = r["t"]
            r[key] = last is not None and r["t"] - last <= hold
    return key

def duty(trials, key):
    rows = [r for _, _, rs in trials for r in rs]
    return sum(r[key] for r in rows) / len(rows) if rows else None

H = args.wake_hold
wakes = [(f"any radar target in range, held {H:g} s", mark_awake("awake_any", dict(base, energy=0), H))]
if args.min_energy:
    wakes.append((f"radar target with strength {args.min_energy:.0f}+, held {H:g} s", mark_awake("awake_strong", base, H)))
mark_awake("awake_gated", base, 0)

def wake_row(label, det, key):
    m = score(report, det, base)
    if m is None: return f"| {label} | n/a | n/a | n/a | n/a | n/a |"
    md = score(dark_trials, det, base) if dark_trials else None
    ds = delays(step, det, base) if step else None
    hit = [x for x in ds if x is not None] if ds else []
    yolo = "100%" if key is None else pct(duty(report, key))
    return (f"| {label} | {yolo} | {pct(m['rec'])} | {pct(m['fa'])} | " + (pct(md["rec"]) if md else "n/a")
            + " | " + (f"{statistics.median(hit):.2f}" if hit else "n/a") + " |")

out += ["", "## Radar wakes the camera", "",
        "The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target "
        f"in range and for {H:g} s after. While YOLO is asleep the camera confidence counts as 0. "
        "Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the "
        "same decisions.", "",
        "| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |",
        "| --- | --- | --- | --- | --- | --- |"]
if lr_note:
    out.append(wake_row("Logistic regression, YOLO always on", dict(DETECTORS)["Logistic regression"], None))
    for i, (label, key) in enumerate(wakes):
        for f, m in lr_for.items(): predict(m, [t for t in report if t[0] == f], key=f"lr_{key}", awake=key)
        d = lambda r, p, k=f"lr_{key}": r[k]
        if LR_N > 1: d = smoothed(f"LR {key}", d, base, LR_K, LR_N)
        out.append(wake_row(f"Logistic regression, YOLO woken by {label}", d, key))
out.append(wake_row("Radar-gated, YOLO only when the radar sees a target", dict(DETECTORS)["Radar-gated"], "awake_gated"))

keys = [("awake_gated", "Radar-gated (no hold)")] + [(k, f"Woken by {lab}") for lab, k in wakes]
out += ["", "Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; "
        "an empty room needs YOLO only when the radar sees something):", "",
        "| Trial | Condition | " + " | ".join(n for _, n in keys) + " |", "| --- | --- | " + " | ".join("---" for _ in keys) + " |"]
for tid, cond in CONDITIONS.items():
    sub = [t for t in report if t[1] == tid]
    if sub: out.append(f"| {tid} | {cond} | " + " | ".join(pct(duty(sub, k)) for k, _ in keys) + " |")

if lr_note:
    out += ["", "## Logistic regression", "", lr_note + " Weights (larger = more evidence of a person):", "",
            "| Trained on | " + " | ".join(FEATURES) + " | intercept |", "| --- | " + " | ".join("---" for _ in FEATURES) + " | --- |"]
    for who, m in lr_models:
        out.append(f"| {who} | " + " | ".join(f"{w:+.2f}" for w in m.coef_[0]) + f" | {m.intercept_[0]:+.2f} |")
elif len(report_folders) < 2 and not args.train:
    out += ["", "## Logistic regression", "", "Needs two or more folders (or --train) so it is never scored on its own training data."]

# steps where what the sensors saw does not match what the script asked for
flags = []
for folder, tid, rows in report:
    steps = {}
    for r in rows:
        if r["label"] in ("person", "empty"): steps.setdefault(r["phase"], []).append(r)
    for ph, rs in sorted(steps.items()):
        cam = sum(camera(r, base) for r in rs) / len(rs)
        rad = sum(radar(r, base) for r in rs) / len(rs)
        strong = sum(radar(r, dict(base, energy=60)) for r in rs) / len(rs) if rs[0]["mov"] is not None else 0
        lab = rs[0]["label"]
        note = None
        if lab == "person" and cam < 0.5 and rad < 0.5: note = "neither sensor saw the person: in position?"
        elif lab == "empty" and cam > 0.2 and tid != "T6": note = "camera saw a person in an empty step: still in view?"
        elif lab == "empty" and strong > 0.3: note = "person-strength radar target in range: waiting spot too close?"
        if note: flags.append(f"| {os.path.basename(folder.rstrip('/'))} | {tid} | {ph + 1} | {lab} | {pct(cam)} | {pct(rad)} | {pct(strong)} | {note} |")
out += ["", "## Steps to check", "",
        "Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; "
        "anything else may mean the subject was not where the script said.", ""]
if flags:
    out += ["| Folder | Trial | Step | Label | Camera | Radar | Radar strength 60+ | Possible reason |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"] + flags
else:
    out.append("None.")

has_dev = any(r["dev_ms"] is not None for _, _, rows in report for r in rows)
out += ["", "## Speed", "", "| Folder | Trial | Frames/s | YOLO ms/frame |" + (" On-device invoke ms | On-device scores/s |" if has_dev else ""),
        "| --- | --- | --- | --- |" + (" --- | --- |" if has_dev else "")]
for folder, tid, rows in report:
    span = rows[-1]["t"] - rows[0]["t"]
    fps = len(rows) / span if span > 0 else 0
    inf = [r["infer"] for r in rows if r["infer"] is not None]
    flag = " (below 10)" if fps < 10 else ""
    line = f"| {os.path.basename(folder.rstrip('/'))} | {tid} | {fps:.1f}{flag} | {statistics.mean(inf):.0f} |"
    if has_dev:
        dm = [r["dev_ms"] for r in rows if r["dev_ms"] is not None]
        changes = sum(1 for a, b in zip(rows, rows[1:]) if b["dage"] is not None and a["dage"] is not None and b["dage"] < a["dage"])
        line += (f" {statistics.mean(dm):.0f} | {changes / span:.1f} |" if dm and span > 0 else " n/a | n/a |")
    out.append(line)

text = "\n".join(out) + "\n"
open(args.out, "w").write(text)
print(text)
print(f"Saved to {args.out}")
