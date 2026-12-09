# camera_radar_tflm: on-device person detection (optional extra)

This is the same firmware as `../camera_radar`: MJPEG camera stream, web panel, and LD2410 radar lines on USB serial.
It adds one thing. The ESP32-S3 runs a small person-detection neural network itself and prints its score on serial.

## Why it exists

In the main system the camera half of the fusion runs on the laptop. The board streams JPEG frames over Wi-Fi and YOLOv8n scores them.
That leaves a fair question about the "low-cost" claim: does the camera actually need a laptop?
This sketch answers it. A person score comes from the $10 board alone, with no Wi-Fi and no laptop, and we measure:

- **Can it run at all**: does the model fit in flash and RAM next to the camera server and radar?
- **Speed**: milliseconds per inference (`invoke ms`) and from frame to score.
- **Accuracy**: how the tiny on-board model compares with laptop YOLO on the same trials. Run `analyze.py --camera device` against the normal report.

If the on-device score turns out good enough, the whole fusion (radar + camera + logistic regression) could run on the board.
It also strengthens the "radar wakes the camera" story, because the camera model would then only run on-chip when the radar sees something.
If the score isn't good enough, that is still a result worth reporting: "the 96x96 on-chip model scores X% versus YOLO's Y%, at Z ms".

## What was added compared with camera_radar

| File | What it is |
| --- | --- |
| `on_device.cpp` | Loads the model, then runs a FreeRTOS task on core 0: grab a camera frame, decode the JPEG at 1/2 or 1/4 scale, squash it to 96x96 grayscale int8, run the model, and print `P,<score x1000>,<invoke ms>,<frame-to-score ms>` |
| `person_detect_model_data.cpp/.h` | TensorFlow's standard `person_detection` model (about 300 KB, int8, 96x96 grayscale, outputs "no person" / "person"), stored as a C array |
| `camera_radar_tflm.ino` | Identical to `camera_radar.ino` except one extra call, `startPersonDetection()`, at the end of `setup()` |

The TensorFlow Lite Micro library itself does **not** need installing. The esp32 Arduino core (3.3.12 here) already ships
Espressif's `esp-tflite-micro` and the `esp-nn` accelerated kernels for the S3:
`~/Library/Arduino15/packages/esp32/tools/esp32s3-libs/3.3.12/{include,lib}/espressif__esp-tflite-micro` and `espressif__esp-nn`.

On the laptop side, `experiments/run_trials.py` now also reads the `P,` lines. It stores them in three new CSV columns,
`dev_conf`, `dev_ms` and `dev_age_ms`, and shows `device 0.xx` in the live status line.
`experiments/analyze.py --camera device` replaces the YOLO score with the on-device score, and adds invoke ms and scores/s to the Speed table.
With the normal firmware these columns stay empty, so nothing changes.

## Build status (2026-12-08)

It compiles cleanly, but it has **not yet been flashed or tested on the board**.

```
Sketch uses 1426023 bytes (45%) of program storage space. Maximum is 3145728 bytes.
Global variables use 69628 bytes (21%) of dynamic memory, leaving 258052 bytes for local variables. Maximum is 327680 bytes.
```

The first compile needed one fix. In core 3.3.12, `jpg2rgb565()` takes an `esp_jpeg_image_scale_t`, and there is no
`jpg_scale_t` type any more. Line 63 of `on_device.cpp` now declares `esp_jpeg_image_scale_t scale = ...`.

## How to try it

1. `cp ../camera_radar/secrets.h .`, or copy `secrets.example.h` to `secrets.h` and fill it in. The file is git-ignored.
2. Build and flash with the same board settings as `camera_radar`:
   ```bash
   CLI="/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli"
   FQBN="esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CDCOnBoot=cdc"
   "$CLI" compile --fqbn "$FQBN" firmware/camera_radar_tflm
   "$CLI" upload  --fqbn "$FQBN" -p /dev/cu.usbmodem101 firmware/camera_radar_tflm
   ```
3. Open the serial monitor at 115200. You should see `TFLM: ready, arena ..., N bytes used` and then a stream of `P,...` lines.
   Stand in front of the camera and the first number should climb towards 1000.
   If you see `TFLM: out of memory` or `AllocateTensors failed`, the model didn't fit, and that is the thing to report.
4. Record trials as usual, using `python3 run_trials.py --ip <board ip> --port /dev/cu.usbmodem101`. Then compare:
   ```bash
   python3 analyze.py results_A results_B --out analysis_yolo.md
   python3 analyze.py results_A results_B --camera device --out analysis_device.md
   ```

## Things to watch

- **Keep the stream at QVGA (320x240) or VGA (640x480).** The decoder scales to at most 160x120. At SVGA or larger in the web panel,
  `fill_input` quietly returns false and no `P,` lines appear.
- The inference task and the MJPEG stream share the camera's frame buffers. So the stream frame rate may drop a little while this firmware runs.
  The Speed table in the report shows it.
- The model only sees 96x96 grayscale, so expect it to be weaker than YOLO at distance and, like any camera, useless in the dark.
  The radar still covers that case.
