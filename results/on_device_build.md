# On-device detection: build and board measurements

Firmware `firmware/camera_radar_tflm/` (TensorFlow Lite Micro person detection, bundled esp-tflite-micro and ESP-NN in esp32 Arduino core 3.3.12), board Freenove ESP32-S3 WROOM CAM.

## Build (arduino-cli, FQBN `esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CDCOnBoot=cdc`)

- Sketch uses 1,426,023 bytes (45%) of program storage space. Maximum is 3,145,728 bytes.
- Global variables use 69,628 bytes (21%) of dynamic memory. Maximum is 327,680 bytes.
- Model: 300,568 bytes (int8, 96x96x1 input).

## Boot and serial check (nothing else reading the camera)

- Boot line: `TFLM: ready, arena PSRAM, 122580 bytes used`
- Inference (`Invoke`): 74 ms median (73-76 ms)
- Frame to score (JPEG decode, resize, inference): 135 ms
- Scores per second: 7.3
- Radar lines still at 5.0 per second; MJPEG stream on port 81 still served (HTTP 200)

## During the third session (laptop also pulling the stream)

See the Speed table in `analysis_session3_on_device.md`: 86-88 ms per inference and 1.2-2.2 scores per second.
