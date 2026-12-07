"""
Two small checks from the report:
  1. Radar distance accuracy (T0): median radar reading at each floor mark against the tape-measured distance.
  2. Kneeling vs standing (T8 dry runs): camera recall in the lit half of each run.

Run:  python3 check_distance_posture.py --out ../results/distance_and_posture.md
"""
import argparse, csv, os, statistics

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
ROOMS = [  # folder, tape-measured distances (cm) of the 1, 2 and 3 m marks, from the board
    ("subject1_room1_20261205", (107, 224, 318)),
    ("subject2_room2_20261206", (90, 212, 308)),
]
DRY_RUNS = [("Standing", "dryrun_standing_20261205"), ("Kneeling", "dryrun_kneeling_20261205")]
CAM_STRONG, DARK_LUMA = 0.6, 40

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="distance_and_posture.md")
args = ap.parse_args()

def rows(folder, trial):
    with open(os.path.join(DATA, folder, f"{trial}.csv")) as f:
        return list(csv.DictReader(f))

out = ["# Radar distance accuracy and subject posture", "",
       "## Radar distance accuracy (T0)", "",
       "Median `radar_cm` while the subject kneels on each mark (10 s per mark after a 10 s grace period).", "",
       "| Room | Mark | Tape (cm) | Radar median (cm) | Error (cm) | Frames |", "| --- | --- | --- | --- | --- | --- |"]
for folder, tape in ROOMS:
    t0 = rows(folder, "T0")
    for label, true_cm in zip(("d100", "d200", "d300"), tape):
        vals = [float(r["radar_cm"]) for r in t0 if r["label"] == label and r["radar_cm"] not in ("", "0")]
        med = statistics.median(vals)
        out.append(f"| {folder.split('_')[1]} | {label[1]} m | {true_cm} | {med:g} | {med - true_cm:+g} | {len(vals)} |")

out += ["", "## Kneeling vs standing (T8 dry runs, lights on then off)", "",
        f"Camera recall (YOLO person confidence > {CAM_STRONG}) on person frames, split by frame brightness (dark < {DARK_LUMA}).", "",
        "| Posture | Lit recall | Lit frames | Dark recall | Dark frames |", "| --- | --- | --- | --- | --- |"]
for name, folder in DRY_RUNS:
    person = [r for r in rows(folder, "T8") if r["label"] == "person" and r["brightness"]]
    cells = []
    for lit in (True, False):
        sub = [r for r in person if (float(r["brightness"]) >= DARK_LUMA) == lit]
        hit = sum(float(r["cam_conf"]) > CAM_STRONG for r in sub)
        cells += [f"{hit / len(sub):.0%}" if sub else "n/a", str(len(sub))]
    out.append(f"| {name} | " + " | ".join(cells) + " |")

text = "\n".join(out) + "\n"
open(args.out, "w").write(text)
print(text)
print(f"Saved to {args.out}")
