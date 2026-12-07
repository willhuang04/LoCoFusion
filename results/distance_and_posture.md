# Radar distance accuracy and subject posture

## Radar distance accuracy (T0)

Median `radar_cm` while the subject kneels on each mark (10 s per mark after a 10 s grace period).

| Room | Mark | Tape (cm) | Radar median (cm) | Error (cm) | Frames |
| --- | --- | --- | --- | --- | --- |
| room1 | 1 m | 107 | 106 | -1 | 179 |
| room1 | 2 m | 224 | 220 | -4 | 179 |
| room1 | 3 m | 318 | 296 | -22 | 179 |
| room2 | 1 m | 90 | 130.5 | +40.5 | 226 |
| room2 | 2 m | 212 | 217 | +5 | 228 |
| room2 | 3 m | 308 | 305.5 | -2.5 | 228 |

## Kneeling vs standing (T8 dry runs, lights on then off)

Camera recall (YOLO person confidence > 0.6) on person frames, split by frame brightness (dark < 40).

| Posture | Lit recall | Lit frames | Dark recall | Dark frames |
| --- | --- | --- | --- | --- |
| Standing | 67% | 134 | 0% | 135 |
| Kneeling | 100% | 129 | 0% | 140 |
