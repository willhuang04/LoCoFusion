"""
Live radar distance readout for setting up the room. Measure the floor marks with a tape measure; this shows
what the radar reads when someone is on each mark, and whether the waiting spot is out of range.

Run:   python3 calibrate.py --port /dev/cu.usbmodem101 --ip 192.168.1.157
       (leave out --ip to skip the camera picture)
Keys:  q = quit
"""
import argparse, collections, statistics, threading, time
import cv2, numpy as np, serial

ap = argparse.ArgumentParser()
ap.add_argument("--port", required=True)
ap.add_argument("--ip", help="board IP, to show the camera picture behind the readout")
ap.add_argument("--marks", default="100,200,300", help="floor marks in cm")
ap.add_argument("--tolerance", type=int, default=10, help="cm within which a reading counts as on the mark")
args = ap.parse_args()
MARKS = [int(m) for m in args.marks.split(",")]
RANGE_MIN, RANGE_MAX = 60, 300     # same range run_trials.py counts as a person

hist = {k: collections.deque(maxlen=10) for k in ("cm", "mov", "still")}   # last 2 s at 5 readings/s
last_t = [0.0]

def read_radar():
    ser = serial.Serial(args.port, 115200, timeout=1)
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if not line.startswith("R,"): continue
        try: v = [int(x) for x in line[2:].split(",")]
        except ValueError: continue
        hist["cm"].append(v[0])
        if len(v) >= 5:
            hist["mov"].append(v[1]); hist["still"].append(v[3])
        last_t[0] = time.time()
threading.Thread(target=read_radar, daemon=True).start()

frame = [None]
if args.ip:
    def read_video():
        cap = cv2.VideoCapture(f"http://{args.ip}:81/stream")
        while True:
            ok, f = cap.read()
            if ok: frame[0] = f
    threading.Thread(target=read_video, daemon=True).start()

def med(q): return statistics.median(q) if q else 0

W, H = 960, 640
WHITE, GRAY, GREEN, YELLOW, RED = (255, 255, 255), (170, 170, 170), (80, 220, 80), (0, 220, 255), (80, 80, 255)
def text(img, s, x, y, scale, color, thick=2):
    cv2.putText(img, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 4, cv2.LINE_AA)
    cv2.putText(img, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)

last_print = 0.0
while True:
    img = cv2.resize(frame[0], (W, H)) if frame[0] is not None else np.zeros((H, W, 3), np.uint8)
    img[H - 300:] = (img[H - 300:] * 0.35).astype(np.uint8)

    mov, still = med(hist["mov"]), med(hist["still"])
    has_ext = len(hist["mov"]) > 0
    # the person: a target inside the range wins over the far wall; otherwise show the nearest target
    cands = [d for d in ((mov, still) if has_ext else (med(hist["cm"]),)) if d]
    inside = [d for d in cands if RANGE_MIN <= d <= RANGE_MAX]
    d = min(inside) if inside else (min(cands) if cands else 0)
    src = "moving" if has_ext and d and d == mov else ("still" if has_ext and d else "")
    vals = [x for x in (hist["still"] if src == "still" else hist["mov"] if src == "moving" else hist["cm"]) if x]
    spread = (max(vals) - min(vals)) / 2 if len(vals) > 2 else 0

    y0 = H - 250
    if time.time() - last_t[0] > 1.5:
        text(img, "NO RADAR DATA - is the board plugged in and Serial Monitor closed?", 30, y0 + 40, 0.8, RED)
        line = "no radar data"
    elif not d:
        text(img, "NO TARGET", 30, y0 + 70, 2.2, GRAY, 5)
        line = "no target"
    else:
        text(img, f"{d / 100:.2f} m", 30, y0 + 75, 2.6, WHITE, 6)
        text(img, f"{src} target   steady to +/-{spread:.0f} cm", 330, y0 + 30, 0.7, GRAY)
        if has_ext:
            text(img, f"moving {mov / 100:.2f} m   still {still / 100:.2f} m", 330, y0 + 65, 0.7, GRAY)
        mark = min(MARKS, key=lambda m: abs(m - d))
        diff = d - mark
        ok = abs(diff) <= args.tolerance and spread <= args.tolerance
        if d > RANGE_MAX:
            msg, col = "BEYOND 3 m - counts as nobody (good for the waiting spot)", GREEN
        elif d < RANGE_MIN:
            msg, col = "CLOSER THAN 0.6 m - ignored", GRAY
        else:
            msg = (f"ON the {mark // 100} m mark" if ok else
                   f"Radar reads {abs(diff):.0f} cm {'beyond' if diff > 0 else 'short of'} the {mark // 100} m mark")
            col = GREEN if ok else YELLOW
        text(img, msg, 30, y0 + 130, 0.9, col)
        line = f"{d:4.0f} cm ({src}, +/-{spread:.0f})  {msg}"

    # ruler 0-6 m with the marks and the 3 m range limit
    x0, x1, yr = 30, W - 30, H - 50
    px = lambda cm: int(x0 + (x1 - x0) * min(cm, 600) / 600)
    cv2.line(img, (x0, yr), (x1, yr), GRAY, 2)
    cv2.rectangle(img, (px(RANGE_MIN), yr - 6), (px(RANGE_MAX), yr + 6), (60, 90, 60), -1)
    for m in range(0, 601, 100):
        cv2.line(img, (px(m), yr - 12), (px(m), yr + 12), WHITE if m in MARKS else GRAY, 2)
        text(img, f"{m // 100} m", px(m) - 15, yr + 35, 0.55, WHITE if m in MARKS else GRAY, 1)
    if d:
        cv2.circle(img, (px(d), yr), 11, YELLOW, -1)
    text(img, "q = quit", W - 120, 30, 0.6, GRAY, 1)

    if time.time() - last_print > 0.5:
        print("\r" + line.ljust(90), end="", flush=True)
        last_print = time.time()
    cv2.imshow("LoCoFusion radar distance", img)
    if cv2.waitKey(30) & 0xFF == ord("q"): break
print()
