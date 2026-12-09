"""
LoCoFusion live view: the board's camera stream with the on-device person score (camera_radar_tflm firmware),
the radar reading and, optionally, YOLO on the laptop drawn on top.

Run:   python3 live_view.py --ip 192.168.1.157 --port /dev/cu.usbmodem101
       add --yolo to also run YOLOv8n on the laptop for a side-by-side score
Keys:  q quits, s saves a screenshot (live_view_<time>.png; contains the picture, don't commit it)
"""
import argparse, threading, time
from collections import deque
import cv2, numpy as np, serial

ap = argparse.ArgumentParser()
ap.add_argument("--ip", required=True)
ap.add_argument("--port", required=True)
ap.add_argument("--yolo", action="store_true", help="also run YOLOv8n on the laptop")
ap.add_argument("--threshold", type=float, default=0.6, help="on-device score above this counts as a person")
ap.add_argument("--rmin", type=float, default=60)
ap.add_argument("--rmax", type=float, default=300)
ap.add_argument("--min-energy", type=float, default=60)
ap.add_argument("--dark", type=float, default=40)
args = ap.parse_args()

GREEN, RED, WHITE, GRAY, YELLOW = (60, 200, 60), (60, 60, 230), (255, 255, 255), (150, 150, 150), (0, 220, 255)
state = dict(dev=None, dev_ms=None, dev_total=None, dev_t=0.0, radar=None, radar_t=0.0)
history = deque(maxlen=300)   # (time, device score) for the strip chart
dev_times = deque(maxlen=50)


def read_serial():
    ser = serial.Serial(args.port, 115200, timeout=1)
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        try:
            if line.startswith("P,"):
                v = [int(x) for x in line[2:].split(",")]
                now = time.time()
                state.update(dev=v[0] / 1000, dev_ms=v[1], dev_total=v[2], dev_t=now)
                history.append((now, v[0] / 1000)); dev_times.append(now)
            elif line.startswith("R,"):
                v = [int(x) for x in line[2:].split(",")]
                state.update(radar=v, radar_t=time.time())
            elif line.startswith("TFLM"):
                print(line)
        except (ValueError, IndexError):
            pass


class Stream:   # keeps only the newest frame
    def __init__(self, url):
        self.url, self.frame, self.lock = url, None, threading.Lock()
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while True:
            cap = cv2.VideoCapture(self.url)
            while cap.isOpened():
                ok, f = cap.read()
                if not ok: break
                with self.lock: self.frame = f
            cap.release(); time.sleep(1)

    def read(self):
        with self.lock: return None if self.frame is None else self.frame.copy()


def radar_hit(v):
    if not v or len(v) < 5: return False, None
    targets = [(v[1], v[2]), (v[3], v[4])]
    inr = [(d, e) for d, e in targets if d and args.rmin <= d <= args.rmax and e >= args.min_energy]
    return bool(inr), (min(inr)[0] if inr else None)


def text(img, s, x, y, scale=0.6, color=WHITE, thick=1):
    cv2.putText(img, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 3, cv2.LINE_AA)
    cv2.putText(img, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def bar(img, x, y, w, h, value, threshold, label):
    cv2.rectangle(img, (x, y), (x + w, y + h), (40, 40, 40), -1)
    if value is not None:
        cv2.rectangle(img, (x, y), (x + int(w * value), y + h), GREEN if value > threshold else RED, -1)
    tx = x + int(w * threshold)
    cv2.line(img, (tx, y - 3), (tx, y + h + 3), WHITE, 1)
    text(img, f"{label} {'--' if value is None else f'{value:.2f}'}", x, y - 6, 0.5)


def chart(img, x, y, w, h):
    cv2.rectangle(img, (x, y), (x + w, y + h), (30, 30, 30), -1)
    ty = y + h - int(h * args.threshold)
    cv2.line(img, (x, ty), (x + w, ty), GRAY, 1)
    now = time.time()
    pts = [(x + w - int((now - t) / 15 * w), y + h - int(h * s)) for t, s in history if now - t <= 15]
    if len(pts) > 1: cv2.polylines(img, [np.array(pts, np.int32)], False, YELLOW, 2)
    text(img, "on-device score, last 15 s", x + 4, y + 14, 0.4, GRAY)


threading.Thread(target=read_serial, daemon=True).start()
stream = Stream(f"http://{args.ip}:81/stream")
model = None
if args.yolo:
    from ultralytics import YOLO
    model = YOLO("yolov8n.pt")

W, H = 960, 720
while True:
    frame = stream.read()
    if frame is None:
        frame = np.zeros((240, 320, 3), np.uint8)
        text(frame, "waiting for the stream...", 20, 120)
    yolo = None
    if model is not None and frame.any():
        res = model(frame, classes=[0], verbose=False)[0]
        yolo = float(res.boxes.conf.max()) if len(res.boxes) else 0.0
        for b in res.boxes.xyxy.cpu().numpy().astype(int):
            cv2.rectangle(frame, (b[0], b[1]), (b[2], b[3]), (255, 160, 0), 2)
    bright = float(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean())
    img = cv2.resize(frame, (W, H))
    now = time.time()

    dev = state["dev"] if now - state["dev_t"] < 1 else None
    hit, dist = radar_hit(state["radar"]) if now - state["radar_t"] < 1 else (False, None)
    dark = bright < args.dark
    person_dev = dev is not None and dev > args.threshold
    fused = person_dev or (hit and ((dev or 0) > 0.3 or dark))

    cv2.rectangle(img, (0, 0), (W, 150), (0, 0, 0), -1)
    text(img, "PERSON" if person_dev else "empty", 20, 45, 1.3, GREEN if person_dev else RED, 3)
    text(img, "on-device camera (ESP32-S3, TFLite Micro)", 20, 70, 0.5, GRAY)
    text(img, "PERSON" if fused else "empty", 330, 45, 1.3, GREEN if fused else RED, 3)
    text(img, "dark rule: on-device camera + radar", 330, 70, 0.5, GRAY)
    bar(img, 20, 100, 280, 16, dev, args.threshold, "on-device score")
    if model is not None: bar(img, 330, 100, 280, 16, yolo, 0.6, "YOLO (laptop)")
    rate = (len(dev_times) - 1) / (dev_times[-1] - dev_times[0]) if len(dev_times) > 2 and dev_times[-1] > dev_times[0] else 0
    info = [f"invoke {state['dev_ms'] or '--'} ms   frame-to-score {state['dev_total'] or '--'} ms   {rate:.1f} scores/s",
            f"radar: {f'target at {dist} cm' if hit else 'no person-strength target in range'}",
            f"light {bright:.0f}/255 {'DARK' if dark else 'lit'}"]
    for i, s in enumerate(info): text(img, s, 640, 30 + 24 * i, 0.5)
    chart(img, 640, 100, 300, 45)
    if now - state["dev_t"] > 2: text(img, "no on-device scores: is camera_radar_tflm flashed?", 20, H - 20, 0.7, YELLOW, 2)

    cv2.imshow("LoCoFusion live view", img)
    k = cv2.waitKey(1) & 0xFF
    if k == ord("q"): break
    if k == ord("s"):
        name = f"live_view_{time.strftime('%H%M%S')}.png"; cv2.imwrite(name, img); print("saved", name)
cv2.destroyAllWindows()
