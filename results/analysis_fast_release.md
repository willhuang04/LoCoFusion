# LoCoFusion offline analysis

Generated 2026-12-08 22:12. Report on: ../data/subject1_room1_20261205, ../data/subject2_room2_20261206

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm, strength at least 60; dark = brightness < 40; logistic regression smoothed: person only if 7 of its last 10 frames say so

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated | Logistic regression | LR, camera release |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | Empty | 0 / 2117 | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% |
| T2 | Walk | 2026 / 2022 | 100% / 0% | 100% / 1% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 1% | 100% / 1% |
| T3 | Still | 2398 / 802 | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T4 | Dark | 1007 / 1014 | 0% / 0% | 100% / 2% | 0% / 0% | 100% / 2% | 100% / 2% | 100% / 3% | 100% / 3% |
| T5 | Partial | 2155 / 1094 | 47% / 0% | 100% / 0% | 57% / 0% | 57% / 0% | 57% / 0% | 100% / 0% | 84% / 0% |
| T6 | Object | 0 / 871 | n/a / 14% | n/a / 0% | n/a / 14% | n/a / 14% | n/a / 0% | n/a / 0% | n/a / 0% |
| T7 | Step-in | 1325 / 2201 | 99% / 0% | 100% / 1% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 76% | 1% | 51 of 66 |
| Radar only | 100% | 1% | 66 of 66 |
| Rule fusion | 78% | 1% | 51 of 66 |
| Dark rule | 90% | 1% | 61 of 66 |
| Radar-gated | 89% | 0% | 61 of 66 |
| Logistic regression | 100% | 0% | 66 of 66 |
| LR, camera release | 96% | 0% | 65 of 66 |

## Recall at matched false-alarm rate (at most 1%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate. Tuned and scored on the same data, so these numbers are optimistic; use --train for a fair split.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.6 | 76% | 1% |
| Radar only | rmin=30, rmax=300, energy=60 | 100% | 1% |
| Rule fusion | strong=0.8, weak=0.1, rmin=60, rmax=300, energy=40 | 79% | 0% |
| Dark rule | strong=0.8, weak=0.1, rmin=60, rmax=300, dark=30, energy=60 | 90% | 0% |
| Radar-gated | weak=0.05, rmin=60, rmax=300, dark=30, energy=40 | 90% | 0% |
| Logistic regression | learned (no thresholds to search) | 100% | 0% |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 4.01 | 3.83 | 0 of 20 |
| Radar only | 2.72 | 2.62 | 0 of 20 |
| Rule fusion | 3.78 | 3.51 | 0 of 20 |
| Dark rule | 3.78 | 3.51 | 0 of 20 |
| Radar-gated | 3.93 | 3.60 | 0 of 20 |
| Logistic regression | 3.08 | 3.03 | 0 of 20 |
| LR, camera release | 3.08 | 3.03 | 0 of 20 |

## Release time (after the leave cue)

Seconds from the spoken "leave" cue until the approach says empty and stays empty for at least 1 s. Includes the time the person takes to walk out, so compare approaches against each other: the camera lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds after they leave. Lit = T2, T3, T5, T7; dark = T4.

| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |
| --- | --- | --- | --- | --- | --- |
| Camera only | 2.0 | 2.6 | 0.5 | 1.5 | 0 of 66 |
| Radar only | 6.7 | 9.3 | 5.6 | 11.1 | 0 of 66 |
| Radar only, no strength filter | 6.8 | 9.0 | 4.8 | 9.6 | 4 of 66 |
| Rule fusion | 2.4 | 3.5 | 0.7 | 3.0 | 0 of 66 |
| Dark rule | 2.4 | 3.5 | 5.6 | 11.1 | 0 of 66 |
| Radar-gated | 2.4 | 3.5 | 5.6 | 11.1 | 0 of 66 |
| Logistic regression | 6.7 | 8.7 | 5.8 | 11.4 | 0 of 66 |
| LR, camera release | 3.5 | 4.7 | 5.8 | 11.4 | 0 of 66 |

## Smoothing

Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). Fewer false alarms from one-frame blips, at the cost of reacting a little later. The other tables smooth only the logistic regression (7 of 10); the rules are left unsmoothed.

| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Camera only | off | 76% | 1% | 0% | 4.01 |
| Camera only | 3 of 5 | 76% | 1% | 0% | 4.31 |
| Camera only | 7 of 10 | 75% | 1% | 0% | 4.57 |
| Camera only | 14 of 20 | 75% | 0% | 0% | 5.08 |
| Radar only | off | 100% | 1% | 2% | 2.72 |
| Radar only | 3 of 5 | 100% | 1% | 3% | 2.81 |
| Radar only | 7 of 10 | 100% | 1% | 3% | 3.44 |
| Radar only | 14 of 20 | 100% | 1% | 3% | 3.93 |
| Rule fusion | off | 78% | 1% | 0% | 3.78 |
| Rule fusion | 3 of 5 | 78% | 1% | 0% | 3.97 |
| Rule fusion | 7 of 10 | 77% | 1% | 0% | 4.24 |
| Rule fusion | 14 of 20 | 77% | 0% | 0% | 4.81 |
| Dark rule | off | 90% | 1% | 2% | 3.78 |
| Dark rule | 3 of 5 | 89% | 1% | 3% | 3.97 |
| Dark rule | 7 of 10 | 88% | 1% | 3% | 4.24 |
| Dark rule | 14 of 20 | 88% | 1% | 3% | 4.81 |
| Radar-gated | off | 89% | 0% | 2% | 3.93 |
| Radar-gated | 3 of 5 | 89% | 0% | 3% | 4.34 |
| Radar-gated | 7 of 10 | 88% | 0% | 3% | 5.14 |
| Radar-gated | 14 of 20 | 88% | 0% | 3% | 5.58 |
| Logistic regression | off | 100% | 1% | 3% | 2.65 |
| Logistic regression | 3 of 5 | 100% | 1% | 3% | 2.75 |
| Logistic regression | 7 of 10 | 100% | 0% | 3% | 3.08 |
| Logistic regression | 14 of 20 | 100% | 0% | 4% | 3.68 |

## Radar wakes the camera

The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target in range and for 2 s after. While YOLO is asleep the camera confidence counts as 0. Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the same decisions.

| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Logistic regression, YOLO always on | 100% | 100% | 0% | 100% | 3.08 |
| Logistic regression, YOLO woken by any radar target in range, held 2 s | 69% | 100% | 0% | 100% | 3.08 |
| Logistic regression, YOLO woken by radar target with strength 60+, held 2 s | 65% | 100% | 0% | 100% | 3.22 |
| Radar-gated, YOLO only when the radar sees a target | 56% | 89% | 0% | 100% | 3.93 |

Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; an empty room needs YOLO only when the radar sees something):

| Trial | Condition | Radar-gated (no hold) | Woken by any radar target in range, held 2 s | Woken by radar target with strength 60+, held 2 s |
| --- | --- | --- | --- | --- |
| T1 | Empty | 0% | 0% | 0% |
| T2 | Walk | 58% | 70% | 68% |
| T3 | Still | 65% | 75% | 71% |
| T4 | Dark | 55% | 74% | 66% |
| T5 | Partial | 71% | 84% | 79% |
| T6 | Object | 0% | 4% | 0% |
| T7 | Step-in | 58% | 76% | 69% |

## Logistic regression

Each folder is scored by a model trained only on the other folders (leave one subject out). Weights (larger = more evidence of a person):

| Trained on | camera conf | radar target in range | radar strength | moving target in range | dark | radar x dark | camera x radar | intercept |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all but subject1_room1_20261205 | +2.66 | +1.55 | +8.36 | +2.14 | +0.21 | +0.46 | +3.09 | -8.16 |
| all but subject2_room2_20261206 | +4.70 | -0.76 | +10.96 | +0.66 | +0.79 | +1.37 | +0.98 | -7.14 |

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
| subject2_room2_20261206 | T1 | 22.5 | 29 |
| subject2_room2_20261206 | T2 | 22.1 | 29 |
| subject2_room2_20261206 | T3 | 22.0 | 30 |
| subject2_room2_20261206 | T4 | 22.1 | 29 |
| subject2_room2_20261206 | T5 | 22.1 | 29 |
| subject2_room2_20261206 | T6 | 22.5 | 30 |
| subject2_room2_20261206 | T7 | 22.4 | 29 |
