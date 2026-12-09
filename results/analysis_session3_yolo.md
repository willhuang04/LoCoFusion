# LoCoFusion offline analysis

Generated 2026-12-08 17:11. Report on: ../data/session3_20261208

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm, strength at least 60; dark = brightness < 40

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T2 | Walk | 380 / 381 | 92% / 0% | 97% / 3% | 97% / 0% | 97% / 0% | 95% / 0% |
| T3 | Still | 376 / 281 | 26% / 0% | 99% / 6% | 45% / 0% | 45% / 0% | 44% / 0% |
| T4 | Dark | 287 / 285 | 0% / 0% | 99% / 9% | 0% / 0% | 99% / 9% | 99% / 9% |
| T5 | Partial | 342 / 286 | 30% / 0% | 34% / 4% | 38% / 0% | 38% / 0% | 8% / 0% |
| T6 | Object | 0 / 380 | n/a / 0% | n/a / 93% | n/a / 3% | n/a / 3% | n/a / 3% |
| T7 | Step-in | 288 / 461 | 78% / 0% | 94% / 0% | 99% / 0% | 99% / 0% | 93% / 0% |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 46% | 0% | 8 of 17 |
| Radar only | 84% | 20% | 15 of 17 |
| Rule fusion | 57% | 1% | 10 of 17 |
| Dark rule | 74% | 2% | 13 of 17 |
| Radar-gated | 66% | 2% | 13 of 17 |

## Recall at matched false-alarm rate (at most 0%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate. Tuned and scored on the same data, so these numbers are optimistic; use --train for a fair split.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.6 | 46% | 0% |
| Radar only | no setting stays within the target | n/a | n/a |
| Rule fusion | no setting stays within the target | n/a | n/a |
| Dark rule | no setting stays within the target | n/a | n/a |
| Radar-gated | no setting stays within the target | n/a | n/a |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 3.43 | 2.70 | 0 of 5 |
| Radar only | 2.62 | 2.80 | 0 of 5 |
| Rule fusion | 2.65 | 2.41 | 0 of 5 |
| Dark rule | 2.65 | 2.41 | 0 of 5 |
| Radar-gated | 2.65 | 2.92 | 0 of 5 |

## Release time (after the leave cue)

Seconds from the spoken "leave" cue until the approach says empty and stays empty for at least 1 s. Includes the time the person takes to walk out, so compare approaches against each other: the camera lets go when the person leaves the picture; the radar keeps reporting a fading target for a few seconds after they leave. Lit = T2, T3, T5, T7; dark = T4.

| Approach | Lit, median s | Lit, 90% within s | Dark, median s | Dark, 90% within s | Never let go |
| --- | --- | --- | --- | --- | --- |
| Camera only | 1.4 | 2.8 | 0.0 | 0.0 | 0 of 17 |
| Radar only | 3.7 | 6.4 | 5.0 | 6.2 | 0 of 17 |
| Radar only, no strength filter | 4.1 | 6.4 | 5.0 | 6.2 | 0 of 17 |
| Rule fusion | 2.4 | 3.2 | 0.0 | 0.0 | 0 of 17 |
| Dark rule | 2.4 | 3.2 | 5.0 | 6.2 | 0 of 17 |
| Radar-gated | 1.6 | 3.1 | 5.0 | 6.2 | 0 of 17 |

## Smoothing

Person only if at least K of the last N frames said person (about 20 frames per second, so 10 frames is half a second). Fewer false alarms from one-frame blips, at the cost of reacting a little later. The other tables smooth only the logistic regression (7 of 10); the rules are left unsmoothed.

| Approach | Window | Recall | False alarms | Dark false alarms (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Camera only | off | 46% | 0% | 0% | 3.43 |
| Camera only | 3 of 5 | 46% | 0% | 0% | 4.41 |
| Camera only | 7 of 10 | 38% | 0% | 0% | 6.24 |
| Camera only | 14 of 20 | 37% | 0% | 0% | 6.60 |
| Radar only | off | 84% | 20% | 9% | 2.62 |
| Radar only | 3 of 5 | 84% | 20% | 9% | 2.73 |
| Radar only | 7 of 10 | 84% | 19% | 8% | 3.91 |
| Radar only | 14 of 20 | 83% | 20% | 7% | 5.98 |
| Rule fusion | off | 57% | 1% | 0% | 2.65 |
| Rule fusion | 3 of 5 | 56% | 0% | 0% | 3.22 |
| Rule fusion | 7 of 10 | 50% | 0% | 0% | 4.67 |
| Rule fusion | 14 of 20 | 48% | 0% | 0% | 5.43 |
| Dark rule | off | 74% | 2% | 9% | 2.65 |
| Dark rule | 3 of 5 | 73% | 1% | 9% | 3.22 |
| Dark rule | 7 of 10 | 67% | 1% | 8% | 4.67 |
| Dark rule | 14 of 20 | 64% | 1% | 7% | 5.43 |
| Radar-gated | off | 66% | 2% | 9% | 2.65 |
| Radar-gated | 3 of 5 | 66% | 1% | 9% | 3.22 |
| Radar-gated | 7 of 10 | 63% | 1% | 8% | 5.12 |
| Radar-gated | 14 of 20 | 61% | 1% | 7% | 6.29 |

## Radar wakes the camera

The radar is the cheap sensor that is always on; YOLO, the expensive part, runs only while the radar sees a target in range and for 2 s after. While YOLO is asleep the camera confidence counts as 0. Radar-gated needs a radar target to say person anyway, so running YOLO only on those frames gives exactly the same decisions.

| Pipeline | YOLO runs on | Recall | False alarms | Dark recall (T4) | Reaction, median s (T7) |
| --- | --- | --- | --- | --- | --- |
| Radar-gated, YOLO only when the radar sees a target | 45% | 66% | 2% | 99% | 2.65 |

Share of frames YOLO runs on, by condition (the trials have a person in view for about half the time; an empty room needs YOLO only when the radar sees something):

| Trial | Condition | Radar-gated (no hold) | Woken by any radar target in range, held 2 s | Woken by radar target with strength 60+, held 2 s |
| --- | --- | --- | --- | --- |
| T2 | Walk | 52% | 77% | 73% |
| T3 | Still | 53% | 71% | 70% |
| T4 | Dark | 52% | 83% | 79% |
| T5 | Partial | 15% | 48% | 24% |
| T6 | Object | 94% | 100% | 100% |
| T7 | Step-in | 43% | 64% | 56% |

## Logistic regression

Needs two or more folders (or --train) so it is never scored on its own training data.

## Steps to check

Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; anything else may mean the subject was not where the script said.

| Folder | Trial | Step | Label | Camera | Radar | Radar strength 60+ | Possible reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| session3_20261208 | T5 | 3 | person | 43% | 0% | 0% | neither sensor saw the person: in position? |
| session3_20261208 | T5 | 5 | person | 46% | 0% | 0% | neither sensor saw the person: in position? |
| session3_20261208 | T6 | 1 | empty | 0% | 93% | 93% | person-strength radar target in range: waiting spot too close? |

## Speed

| Folder | Trial | Frames/s | YOLO ms/frame | On-device invoke ms | On-device scores/s |
| --- | --- | --- | --- | --- | --- |
| session3_20261208 | T2 | 18.7 | 38 | 87 | 2.1 |
| session3_20261208 | T3 | 18.9 | 36 | 86 | 2.2 |
| session3_20261208 | T4 | 18.8 | 37 | 86 | 1.2 |
| session3_20261208 | T5 | 18.8 | 37 | 87 | 2.1 |
| session3_20261208 | T6 | 18.9 | 38 | 88 | 2.1 |
| session3_20261208 | T7 | 18.8 | 37 | 87 | 2.0 |
