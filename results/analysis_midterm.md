# LoCoFusion offline analysis

Generated 2026-12-07 12:18. Report on: ../data/midterm_20261109

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm; dark = brightness < 40

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | Empty | 0 / 1238 | n/a / 0% | n/a / 2% | n/a / 0% | n/a | n/a |
| T2 | Walk | 745 / 960 | 72% / 17% | 79% / 50% | 73% / 18% | n/a | n/a |
| T3 | Still | 1156 / 482 | 100% / 16% | 92% / 50% | 100% / 16% | n/a | n/a |
| T4 | Dark | 361 / 461 | 97% / 7% | 96% / 85% | 98% / 8% | n/a | n/a |
| T5 | Partial | 884 / 475 | 87% / 12% | 64% / 32% | 88% / 12% | n/a | n/a |
| T6 | Object | 0 / 597 | n/a / 1% | n/a / 63% | n/a / 4% | n/a | n/a |
| T7 | Step-in | 534 / 962 | 95% / 0% | 97% / 77% | 96% / 0% | n/a | n/a |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 90% | 6% | 31 of 33 |
| Radar only | 84% | 46% | 31 of 33 |
| Rule fusion | 91% | 7% | 31 of 33 |
| Dark rule | n/a | n/a | n/a |
| Radar-gated | n/a | n/a | n/a |

## Recall at matched false-alarm rate (at most 6%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate. Tuned and scored on the same data, so these numbers are optimistic; use --train for a fair split.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.6 | 90% | 6% |
| Radar only | rmin=90, rmax=150, energy=0 | 5% | 2% |
| Rule fusion | strong=0.8, weak=0.4, rmin=90, rmax=200, energy=0 | 88% | 6% |
| Dark rule | n/a (no brightness column in these logs) | n/a | n/a |
| Radar-gated | n/a (no brightness column in these logs) | n/a | n/a |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 1.50 | 1.27 | 0 of 10 |
| Radar only | 0.00 | 0.46 | 0 of 10 |
| Rule fusion | 1.34 | 1.23 | 0 of 10 |
| Dark rule | n/a | n/a | n/a |
| Radar-gated | n/a | n/a | n/a |

## Release time (after the leave cue)

Seconds from the spoken "leave" cue until the approach says empty and stays empty for at least 1 s. Includes the time the person takes to walk out, so compare approaches against each other: the camera lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds after they leave. Lit = T2, T3, T5, T7; dark = T4.

| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |
| --- | --- | --- | --- | --- | --- |
| Camera only | 1.0 | 2.8 | 0.6 | 3.5 | 1 of 33 |
| Radar only | 3.7 | 4.9 | 3.7 | 3.9 | 9 of 33 |
| Rule fusion | 1.0 | 2.8 | 1.1 | 3.6 | 1 of 33 |
| Dark rule | n/a | n/a | n/a | n/a | n/a |
| Radar-gated | n/a | n/a | n/a | n/a | n/a |

## Smoothing

Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). Fewer false alarms from one-frame blips, at the cost of reacting a little later. The other tables smooth only the logistic regression (7 of 10); the rules are left unsmoothed.

| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Camera only | off | 90% | 6% | 7% | 1.50 |
| Camera only | 3 of 5 | 89% | 7% | 7% | 1.61 |
| Camera only | 7 of 10 | 87% | 7% | 6% | 1.80 |
| Camera only | 14 of 20 | 82% | 7% | 8% | 2.13 |
| Radar only | off | 84% | 46% | 85% | 0.00 |
| Radar only | 3 of 5 | 83% | 47% | 85% | 0.00 |
| Radar only | 7 of 10 | 80% | 43% | 80% | 0.00 |
| Radar only | 14 of 20 | 79% | 44% | 83% | 0.11 |
| Rule fusion | off | 91% | 7% | 8% | 1.34 |
| Rule fusion | 3 of 5 | 90% | 7% | 8% | 1.42 |
| Rule fusion | 7 of 10 | 88% | 7% | 8% | 1.62 |
| Rule fusion | 14 of 20 | 84% | 8% | 10% | 1.95 |
| Dark rule | 1 of 1 | n/a | n/a | n/a | n/a |
| Dark rule | 3 of 5 | n/a | n/a | n/a | n/a |
| Dark rule | 7 of 10 | n/a | n/a | n/a | n/a |
| Dark rule | 14 of 20 | n/a | n/a | n/a | n/a |
| Radar-gated | 1 of 1 | n/a | n/a | n/a | n/a |
| Radar-gated | 3 of 5 | n/a | n/a | n/a | n/a |
| Radar-gated | 7 of 10 | n/a | n/a | n/a | n/a |
| Radar-gated | 14 of 20 | n/a | n/a | n/a | n/a |

## Radar wakes the camera

The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target in range and for 2 s after. While YOLO is asleep the camera confidence counts as 0. Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the same decisions.

| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Radar-gated, YOLO only when the radar sees a target | n/a | n/a | n/a | n/a | n/a |

Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; an empty room needs YOLO only when the radar sees something):

| Trial | Condition | Radar-gated (no hold) | Woken by any radar target in range, held 2 s |
| --- | --- | --- | --- |
| T1 | Empty | 2% | 5% |
| T2 | Walk | 63% | 91% |
| T3 | Still | 80% | 96% |
| T4 | Dark | 93% | 100% |
| T5 | Partial | 55% | 75% |
| T6 | Object | 63% | 91% |
| T7 | Step-in | 84% | 96% |

## Logistic regression

Needs two or more folders (or --train) so it is never scored on its own training data.

## Steps to check

Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; anything else may mean the subject was not where the script said.

| Folder | Trial | Step | Label | Camera | Radar | Radar strength 60+ | Possible reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| midterm_20261109 | T2 | 4 | empty | 100% | 100% | 0% | camera saw a person in an empty step: still in view? |
| midterm_20261109 | T2 | 5 | person | 19% | 41% | 0% | neither sensor saw the person: in position? |
| midterm_20261109 | T2 | 6 | empty | 49% | 86% | 0% | camera saw a person in an empty step: still in view? |
| midterm_20261109 | T3 | 1 | empty | 100% | 100% | 0% | camera saw a person in an empty step: still in view? |
| midterm_20261109 | T4 | 11 | empty | 32% | 96% | 0% | camera saw a person in an empty step: still in view? |
| midterm_20261109 | T5 | 2 | empty | 29% | 57% | 0% | camera saw a person in an empty step: still in view? |
| midterm_20261109 | T5 | 10 | empty | 29% | 65% | 0% | camera saw a person in an empty step: still in view? |

## Speed

| Folder | Trial | Frames/s | YOLO ms/frame |
| --- | --- | --- | --- |
| midterm_20261109 | T1 | 21.1 | 32 |
| midterm_20261109 | T2 | 20.6 | 33 |
| midterm_20261109 | T3 | 20.7 | 32 |
| midterm_20261109 | T4 | 19.9 | 33 |
| midterm_20261109 | T5 | 20.5 | 32 |
| midterm_20261109 | T6 | 20.9 | 32 |
| midterm_20261109 | T7 | 20.7 | 32 |
