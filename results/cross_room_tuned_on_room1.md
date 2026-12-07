# LoCoFusion offline analysis

Generated 2026-12-07 12:17. Report on: ../data/subject2_room2_20261206. Tuned on: ../data/subject1_room1_20261205

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm, strength at least 60; dark = brightness < 40; logistic regression smoothed: person only if 7 of its last 10 frames say so

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated | Logistic regression |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | Empty | 0 / 1126 | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% |
| T2 | Walk | 1126 / 1117 | 99% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T3 | Still | 1334 / 442 | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T4 | Dark | 555 / 563 | 0% / 0% | 100% / 4% | 0% / 0% | 100% / 4% | 100% / 4% | 100% / 6% |
| T5 | Partial | 1112 / 564 | 90% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 1% |
| T6 | Object | 0 / 454 | n/a / 27% | n/a / 0% | n/a / 27% | n/a / 27% | n/a / 0% | n/a / 0% |
| T7 | Step-in | 684 / 1138 | 98% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 86% | 2% | 28 of 33 |
| Radar only | 100% | 0% | 33 of 33 |
| Rule fusion | 88% | 2% | 28 of 33 |
| Dark rule | 100% | 3% | 33 of 33 |
| Radar-gated | 100% | 0% | 33 of 33 |
| Logistic regression | 100% | 1% | 33 of 33 |

## Recall at matched false-alarm rate (at most 0%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate on the tuning folders, then scored on the report folders.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.2 | 88% | 6% |
| Radar only | rmin=30, rmax=200, energy=0 | 1% | 0% |
| Rule fusion | strong=0.5, weak=0.1, rmin=60, rmax=300, energy=0 | 88% | 3% |
| Dark rule | strong=0.5, weak=0.1, rmin=60, rmax=300, dark=30, energy=20 | 100% | 4% |
| Radar-gated | weak=0.05, rmin=60, rmax=300, dark=30, energy=20 | 100% | 1% |
| Logistic regression | learned (no thresholds to search) | 100% | 1% |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 5.11 | 4.56 | 0 of 10 |
| Radar only | 2.60 | 2.51 | 0 of 10 |
| Rule fusion | 4.43 | 4.03 | 0 of 10 |
| Dark rule | 4.43 | 4.03 | 0 of 10 |
| Radar-gated | 4.43 | 4.03 | 0 of 10 |
| Logistic regression | 3.24 | 3.08 | 0 of 10 |

## Release time (after the leave cue)

Seconds from the spoken "leave" cue until the approach says empty and stays empty for at least 1 s. Includes the time the person takes to walk out, so compare approaches against each other: the camera lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds after they leave. Lit = T2, T3, T5, T7; dark = T4.

| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |
| --- | --- | --- | --- | --- | --- |
| Camera only | 2.5 | 2.6 | 0.0 | 0.0 | 0 of 33 |
| Radar only | 7.4 | 9.7 | 9.2 | 11.1 | 0 of 33 |
| Radar only, no strength filter | 7.2 | 9.7 | 8.8 | 9.6 | 3 of 33 |
| Rule fusion | 2.6 | 3.5 | 0.0 | 0.0 | 0 of 33 |
| Dark rule | 2.6 | 3.5 | 9.2 | 11.1 | 0 of 33 |
| Radar-gated | 2.6 | 3.5 | 9.2 | 11.1 | 0 of 33 |
| Logistic regression | 7.5 | 9.1 | 8.3 | 11.4 | 0 of 33 |

## Smoothing

Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). Fewer false alarms from one-frame blips, at the cost of reacting a little later. The other tables smooth only the logistic regression (7 of 10); the rules are left unsmoothed.

| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Camera only | off | 86% | 2% | 0% | 5.11 |
| Camera only | 3 of 5 | 87% | 2% | 0% | 5.85 |
| Camera only | 7 of 10 | 85% | 1% | 0% | 6.09 |
| Camera only | 14 of 20 | 85% | 0% | 0% | 6.41 |
| Radar only | off | 100% | 0% | 4% | 2.60 |
| Radar only | 3 of 5 | 100% | 1% | 5% | 2.69 |
| Radar only | 7 of 10 | 100% | 1% | 5% | 3.22 |
| Radar only | 14 of 20 | 100% | 1% | 5% | 3.50 |
| Rule fusion | off | 88% | 2% | 0% | 4.43 |
| Rule fusion | 3 of 5 | 88% | 2% | 0% | 4.78 |
| Rule fusion | 7 of 10 | 88% | 1% | 0% | 5.62 |
| Rule fusion | 14 of 20 | 88% | 0% | 0% | 5.92 |
| Dark rule | off | 100% | 3% | 4% | 4.43 |
| Dark rule | 3 of 5 | 100% | 3% | 5% | 4.78 |
| Dark rule | 7 of 10 | 100% | 2% | 5% | 5.62 |
| Dark rule | 14 of 20 | 100% | 1% | 5% | 5.92 |
| Radar-gated | off | 100% | 0% | 4% | 4.43 |
| Radar-gated | 3 of 5 | 100% | 0% | 5% | 4.78 |
| Radar-gated | 7 of 10 | 100% | 0% | 5% | 5.62 |
| Radar-gated | 14 of 20 | 100% | 1% | 5% | 5.92 |
| Logistic regression | off | 100% | 1% | 5% | 2.72 |
| Logistic regression | 3 of 5 | 100% | 1% | 6% | 2.81 |
| Logistic regression | 7 of 10 | 100% | 1% | 6% | 3.24 |
| Logistic regression | 14 of 20 | 100% | 1% | 6% | 3.63 |

## Radar wakes the camera

The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target in range and for 2 s after. While YOLO is asleep the camera confidence counts as 0. Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the same decisions.

| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Logistic regression, YOLO always on | 100% | 100% | 1% | 100% | 3.24 |
| Logistic regression, YOLO woken by any radar target in range, held 2 s | 71% | 100% | 1% | 100% | 3.24 |
| Logistic regression, YOLO woken by radar target with strength 60+, held 2 s | 67% | 100% | 1% | 100% | 3.24 |
| Radar-gated, YOLO only when the radar sees a target | 60% | 100% | 0% | 100% | 4.43 |

Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; an empty room needs YOLO only when the radar sees something):

| Trial | Condition | Radar-gated (no hold) | Woken by any radar target in range, held 2 s | Woken by radar target with strength 60+, held 2 s |
| --- | --- | --- | --- | --- |
| T1 | Empty | 0% | 0% | 0% |
| T2 | Walk | 61% | 71% | 71% |
| T3 | Still | 68% | 73% | 73% |
| T4 | Dark | 64% | 78% | 71% |
| T5 | Partial | 73% | 86% | 80% |
| T6 | Object | 0% | 7% | 0% |
| T7 | Step-in | 63% | 79% | 73% |

## Logistic regression

Trained on ../data/subject1_room1_20261205, scored on the report folders. Weights (larger = more evidence of a person):

| Trained on | camera conf | radar target in range | radar strength | moving target in range | dark | radar x dark | camera x radar | intercept |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tuning folders | +4.70 | -0.76 | +10.96 | +0.66 | +0.79 | +1.37 | +0.98 | -7.14 |

## Steps to check

Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; anything else may mean the subject was not where the script said.

None.

## Speed

| Folder | Trial | Frames/s | YOLO ms/frame |
| --- | --- | --- | --- |
| subject2_room2_20261206 | T1 | 22.5 | 29 |
| subject2_room2_20261206 | T2 | 22.1 | 29 |
| subject2_room2_20261206 | T3 | 22.0 | 30 |
| subject2_room2_20261206 | T4 | 22.1 | 29 |
| subject2_room2_20261206 | T5 | 22.1 | 29 |
| subject2_room2_20261206 | T6 | 22.5 | 30 |
| subject2_room2_20261206 | T7 | 22.4 | 29 |
