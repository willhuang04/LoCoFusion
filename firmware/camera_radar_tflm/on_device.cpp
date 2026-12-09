// On-device person detection with TensorFlow Lite Micro (esp-tflite-micro, bundled with the esp32 Arduino core).
// Runs the TFLM person_detection model (96x96 grayscale, int8) on the same camera frames the MJPEG stream sends,
// and prints one line per inference over USB serial:
//   P,<person score x1000>,<invoke ms>,<frame-to-score ms>
#include <Arduino.h>
#include "esp_camera.h"
#include "img_converters.h"
#include <esp_heap_caps.h>
#include <esp_timer.h>
#include <esp_memory_utils.h>

#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/schema/schema_generated.h"

#include "person_detect_model_data.h"

// 1: squash the whole 4:3 frame to 96x96 (same field of view as YOLO); 0: center square crop
#define FULL_FRAME 1

static const int kSide = 96;
static const int kPersonIndex = 1;
static const int kArenaSize = 100 * 1024 + 60 * 1024;   // model tensors + ESP-NN scratch, as in Espressif's example

static tflite::MicroInterpreter *interpreter = nullptr;
static TfLiteTensor *input = nullptr;
static uint8_t *rgb = nullptr;   // decoded frame, RGB565, at most 160x120 after 2x JPEG downscale

static bool setup_model() {
  const tflite::Model *model = tflite::GetModel(g_person_detect_model_data);
  if (model->version() != TFLITE_SCHEMA_VERSION) {
    Serial.printf("TFLM: model schema %lu, library expects %d\n", (unsigned long)model->version(), TFLITE_SCHEMA_VERSION);
    return false;
  }
  uint8_t *arena = (uint8_t *)heap_caps_malloc_prefer(kArenaSize, 2, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT,
                                                      MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  rgb = (uint8_t *)heap_caps_malloc(160 * 120 * 2, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  if (!arena || !rgb) {
    Serial.println("TFLM: out of memory");
    return false;
  }
  static tflite::MicroMutableOpResolver<5> resolver;
  resolver.AddAveragePool2D();
  resolver.AddConv2D();
  resolver.AddDepthwiseConv2D();
  resolver.AddReshape();
  resolver.AddSoftmax();
  static tflite::MicroInterpreter interp(model, resolver, arena, kArenaSize);
  interpreter = &interp;
  if (interpreter->AllocateTensors() != kTfLiteOk) {
    Serial.println("TFLM: AllocateTensors failed");
    return false;
  }
  input = interpreter->input(0);
  Serial.printf("TFLM: ready, arena %s, %u bytes used\n",
                esp_ptr_external_ram(arena) ? "PSRAM" : "internal RAM",
                (unsigned)interpreter->arena_used_bytes());
  return true;
}

// JPEG frame -> 96x96 int8 grayscale in the model's input tensor
static bool fill_input(camera_fb_t *fb) {
  esp_jpeg_image_scale_t scale = fb->width > 320 ? JPG_SCALE_4X : JPG_SCALE_2X;
  int div = fb->width > 320 ? 4 : 2;
  int w = fb->width / div, h = fb->height / div;
  if (w > 160 || h > 120) return false;
  if (!jpg2rgb565(fb->buf, fb->len, rgb, scale)) return false;
#if FULL_FRAME
  int x0 = 0, y0 = 0, cw = w, ch = h;
#else
  int s = w < h ? w : h, x0 = (w - s) / 2, y0 = (h - s) / 2, cw = s, ch = s;
#endif
  int8_t *dst = input->data.int8;
  for (int y = 0; y < kSide; y++) {
    int sy = y0 + y * ch / kSide;
    for (int x = 0; x < kSide; x++) {
      int sx = x0 + x * cw / kSide;
      const uint8_t *p = rgb + (sy * w + sx) * 2;   // jpg2rgb565 writes the high byte first
      int r = p[0] & 0xF8, g = ((p[0] & 0x07) << 5) | ((p[1] & 0xE0) >> 3), b = (p[1] & 0x1F) << 3;
      int gray = (r * 77 + g * 150 + b * 29) >> 8;
      *dst++ = (int8_t)(gray - 128);
    }
  }
  return true;
}

static void person_task(void *) {
  for (;;) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    int64_t t0 = esp_timer_get_time();
    bool ok = fb->format == PIXFORMAT_JPEG && fill_input(fb);
    esp_camera_fb_return(fb);
    if (!ok) { vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    int64_t t1 = esp_timer_get_time();
    if (interpreter->Invoke() != kTfLiteOk) { Serial.println("TFLM: Invoke failed"); continue; }
    int64_t t2 = esp_timer_get_time();
    TfLiteTensor *out = interpreter->output(0);
    float score = (out->data.int8[kPersonIndex] - out->params.zero_point) * out->params.scale;
    Serial.printf("P,%d,%d,%d\n", (int)(score * 1000 + 0.5f), (int)((t2 - t1) / 1000), (int)((t2 - t0) / 1000));
    vTaskDelay(1);
  }
}

void startPersonDetection() {
  if (!setup_model()) return;
  xTaskCreatePinnedToCore(person_task, "person", 8192, nullptr, 1, nullptr, 0);
}
