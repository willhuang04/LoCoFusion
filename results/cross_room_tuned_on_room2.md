# LoCoFusion offline analysis

Generated 2026-12-07 12:18. Report on: ../data/subject1_room1_20261205. Tuned on: ../data/subject2_room2_20261206

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm, strength at least 60; dark = brightness < 40; logistic regression smoothed: person only if 7 of its last 10 frames say so

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated | Logistic regression |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | Empty | 0 / 991 | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% |
| T2 | Walk | 900 / 905 | 100% / 0% | 99% / 3% | 100% / 0% | 100% / 0% | 99% / 0% | 99% / 1% |
| T3 | Still | 1064 / 360 | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T4 | Dark | 452 / 451 | 0% / 0% | 100% / 0% | 0% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T5 | Partial | 1043 / 530 | 1% / 0% | 100% / 0% | 11% / 0% | 11% / 0% | 11% / 0% | 100% / 0% |
| T6 | Object | 0 / 417 | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% |
| T7 | Step-in | 641 / 1063 | 100% / 0% | 100% / 2% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 64% | 0% | 23 of 33 |
| Radar only | 100% | 1% | 33 of 33 |
| Rule fusion | 66% | 0% | 23 of 33 |
| Dark rule | 77% | 0% | 28 of 33 |
| Radar-gated | 77% | 0% | 28 of 33 |
| Logistic regression | 100% | 0% | 33 of 33 |

## Recall at matched false-alarm rate (at most 2%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate on the tuning folders, then scored on the report folders.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.6 | 64% | 0% |
| Radar only | rmin=30, rmax=250, energy=60 | 73% | 1% |
| Rule fusion | strong=0.8, weak=0.1, rmin=60, rmax=250, energy=40 | 64% | 0% |
| Dark rule | strong=0.8, weak=0.1, rmin=60, rmax=250, dark=30, energy=60 | 75% | 0% |
| Radar-gated | weak=0.05, rmin=60, rmax=250, dark=30, energy=60 | 73% | 0% |
| Logistic regression | learned (no thresholds to search) | 100% | 0% |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 3.36 | 3.10 | 0 of 10 |
| Radar only | 2.98 | 2.73 | 0 of 10 |
| Rule fusion | 3.11 | 2.99 | 0 of 10 |
| Dark rule | 3.11 | 2.99 | 0 of 10 |
| Radar-gated | 3.11 | 3.18 | 0 of 10 |
| Logistic regression | 2.95 | 2.98 | 0 of 10 |

## Release time (after the leave cue)

Seconds from the spoken "leave" cue until the approach says empty and stays empty for at least 1 s. Includes the time the person takes to walk out, so compare approaches against each other: the camera lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds after they leave. Lit = T2, T3, T5, T7; dark = T4.

| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |
| --- | --- | --- | --- | --- | --- |
| Camera only | 1.4 | 2.5 | 1.3 | 1.5 | 0 of 33 |
| Radar only | 4.5 | 7.5 | 4.0 | 4.8 | 0 of 33 |
| Radar only, no strength filter | 4.5 | 8.0 | 4.3 | 4.8 | 1 of 33 |
| Rule fusion | 2.0 | 3.1 | 1.7 | 3.0 | 0 of 33 |
| Dark rule | 2.0 | 3.1 | 1.7 | 4.8 | 0 of 33 |
| Radar-gated | 2.0 | 3.1 | 1.7 | 4.8 | 0 of 33 |
| Logistic regression | 4.7 | 7.2 | 4.2 | 5.0 | 0 of 33 |

## Smoothing

Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). Fewer false alarms from one-frame blips, at the cost of reacting a little later. The other tables smooth only the logistic regression (7 of 10); the rules are left unsmoothed.

| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Camera only | off | 64% | 0% | 0% | 3.36 |
| Camera only | 3 of 5 | 64% | 0% | 0% | 3.54 |
| Camera only | 7 of 10 | 64% | 0% | 0% | 3.89 |
| Camera only | 14 of 20 | 64% | 0% | 0% | 4.15 |
| Radar only | off | 100% | 1% | 0% | 2.98 |
| Radar only | 3 of 5 | 100% | 1% | 0% | 3.07 |
| Radar only | 7 of 10 | 100% | 1% | 0% | 3.69 |
| Radar only | 14 of 20 | 100% | 1% | 1% | 4.99 |
| Rule fusion | off | 66% | 0% | 0% | 3.11 |
| Rule fusion | 3 of 5 | 65% | 0% | 0% | 3.39 |
| Rule fusion | 7 of 10 | 64% | 0% | 0% | 3.65 |
| Rule fusion | 14 of 20 | 64% | 0% | 0% | 4.02 |
| Dark rule | off | 77% | 0% | 0% | 3.11 |
| Dark rule | 3 of 5 | 76% | 0% | 0% | 3.39 |
| Dark rule | 7 of 10 | 75% | 0% | 0% | 3.65 |
| Dark rule | 14 of 20 | 75% | 0% | 1% | 4.02 |
| Radar-gated | off | 77% | 0% | 0% | 3.11 |
| Radar-gated | 3 of 5 | 76% | 0% | 0% | 3.55 |
| Radar-gated | 7 of 10 | 74% | 0% | 0% | 4.22 |
| Radar-gated | 14 of 20 | 75% | 0% | 1% | 4.99 |
| Logistic regression | off | 100% | 1% | 0% | 2.63 |
| Logistic regression | 3 of 5 | 100% | 1% | 0% | 2.73 |
| Logistic regression | 7 of 10 | 100% | 0% | 0% | 2.95 |
| Logistic regression | 14 of 20 | 100% | 0% | 0% | 3.81 |

## Radar wakes the camera

The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target in range and for 2 s after. While YOLO is asleep the camera confidence counts as 0. Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the same decisions.

| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Logistic regression, YOLO always on | 100% | 100% | 0% | 100% | 2.95 |
| Logistic regression, YOLO woken by any radar target in range, held 2 s | 67% | 100% | 0% | 100% | 2.95 |
| Logistic regression, YOLO woken by radar target with strength 60+, held 2 s | 62% | 100% | 0% | 100% | 3.15 |
| Radar-gated, YOLO only when the radar sees a target | 52% | 77% | 0% | 100% | 3.11 |

Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; an empty room needs YOLO only when the radar sees something):

| Trial | Condition | Radar-gated (no hold) | Woken by any radar target in range, held 2 s | Woken by radar target with strength 60+, held 2 s |
| --- | --- | --- | --- | --- |
| T1 | Empty | 0% | 0% | 0% |
| T2 | Walk | 54% | 68% | 64% |
| T3 | Still | 62% | 76% | 68% |
| T4 | Dark | 45% | 69% | 60% |
| T5 | Partial | 70% | 82% | 78% |
| T6 | Object | 0% | 0% | 0% |
| T7 | Step-in | 52% | 72% | 65% |

## Logistic regression

Trained on ../data/subject2_room2_20261206, scored on the report folders. Weights (larger = more evidence of a person):

| Trained on | camera conf | radar target in range | radar strength | moving target in range | dark | radar x dark | camera x radar | intercept |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tuning folders | +2.66 | +1.55 | +8.36 | +2.14 | +0.21 | +0.46 | +3.09 | -8.16 |

## Steps to check

Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; anything else may mean the subject was not where the script said.

| Folder | Trial | Step | Label | Camera | Radar | Radar strength 60+ | Possible reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| subject1_room1_20261205 | T2 | 12 | empty | 0% | 32% | 32% | person-strength radar target in range: waiting spot too close? |

## Speed

| Folder | Trial | Frames/s | YOLO ms/frame |
| --- | --- | --- | --- |
| subject1_room1_20261205 | T1 | 18.0 | 38 |
| subject1_room1_20261205 | T2 | 17.7 | 39 |
| subject1_room1_20261205 | T3 | 17.6 | 39 |
| subject1_room1_20261205 | T4 | 17.7 | 39 |
| subject1_room1_20261205 | T5 | 20.6 | 33 |
| subject1_room1_20261205 | T6 | 20.7 | 34 |
| subject1_room1_20261205 | T7 | 20.9 | 32 |
