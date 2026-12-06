# LoCoFusion offline analysis

Generated 2026-12-06 14:55. Report on: results_20261205_174018, results_20261206_134042

Settings: camera > 0.6; weak camera > 0.3; radar 60-300 cm, strength at least 60; dark = brightness < 40

Cells are recall / false-alarm rate. n/a: no person frames (recall) or no brightness column (dark rule).

## By condition

| Trial | Condition | Frames (person / empty) | Camera only | Radar only | Rule fusion | Dark rule | Radar-gated | Logistic regression |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | Empty | 0 / 2117 | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% | n/a / 0% |
| T2 | Walk | 2026 / 2022 | 100% / 0% | 100% / 1% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 1% |
| T3 | Still | 2398 / 802 | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |
| T4 | Dark | 1007 / 1014 | 0% / 0% | 100% / 2% | 0% / 0% | 100% / 2% | 100% / 2% | 100% / 3% |
| T5 | Partial | 2155 / 1094 | 47% / 0% | 100% / 0% | 57% / 0% | 57% / 0% | 57% / 0% | 100% / 0% |
| T6 | Object | 0 / 871 | n/a / 14% | n/a / 0% | n/a / 14% | n/a / 14% | n/a / 0% | n/a / 0% |
| T7 | Step-in | 1325 / 2201 | 99% / 0% | 100% / 1% | 100% / 0% | 100% / 0% | 100% / 0% | 100% / 0% |

## All trials combined

| Approach | Recall | False-alarm rate | Passes caught |
| --- | --- | --- | --- |
| Camera only | 76% | 1% | 51 of 66 |
| Radar only | 100% | 1% | 66 of 66 |
| Rule fusion | 78% | 1% | 51 of 66 |
| Dark rule | 90% | 1% | 61 of 66 |
| Radar-gated | 89% | 0% | 61 of 66 |
| Logistic regression | 100% | 1% | 66 of 66 |

## Recall at matched false-alarm rate (at most 1%)

Each approach's thresholds are searched to get the highest recall without exceeding the target false-alarm rate. Tuned and scored on the same data, so these numbers are optimistic; use --train for a fair split.

| Approach | Chosen settings | Recall | False-alarm rate |
| --- | --- | --- | --- |
| Camera only | strong=0.6 | 76% | 1% |
| Radar only | rmin=30, rmax=300, energy=60 | 100% | 1% |
| Rule fusion | strong=0.8, weak=0.1, rmin=60, rmax=300, energy=40 | 79% | 0% |
| Dark rule | strong=0.8, weak=0.1, rmin=60, rmax=300, dark=30, energy=60 | 90% | 0% |
| Radar-gated | weak=0.05, rmin=60, rmax=300, dark=30, energy=40 | 90% | 0% |
| Logistic regression | learned (no thresholds to search) | 100% | 1% |

## Detection delay (T7 step-ins)

Seconds from the spoken cue to the first person decision.

| Approach | Median (s) | Mean (s) | Missed |
| --- | --- | --- | --- |
| Camera only | 4.01 | 3.83 | 0 of 20 |
| Radar only | 2.72 | 2.62 | 0 of 20 |
| Rule fusion | 3.78 | 3.51 | 0 of 20 |
| Dark rule | 3.78 | 3.51 | 0 of 20 |
| Radar-gated | 3.93 | 3.60 | 0 of 20 |
| Logistic regression | 2.65 | 2.55 | 0 of 20 |

## Logistic regression

Each folder is scored by a model trained only on the other folders (leave one subject out). Weights (larger = more evidence of a person):

| Trained on | camera conf | radar target in range | radar strength | moving target in range | dark | radar x dark | camera x radar | intercept |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all but results_20261205_174018 | +2.66 | +1.55 | +8.36 | +2.14 | +0.21 | +0.46 | +3.09 | -8.16 |
| all but results_20261206_134042 | +4.70 | -0.76 | +10.96 | +0.66 | +0.79 | +1.37 | +0.98 | -7.14 |

## Steps to check

Steps where the sensors disagree with the script. Expected in T4 (camera blind) and T5 (partly hidden) for the camera; anything else may mean the subject was not where the script said.

| Folder | Trial | Step | Label | Camera | Radar | Radar strength 60+ | Possible reason |
| --- | --- | --- | --- | --- | --- | --- | --- |
| results_20261205_174018 | T2 | 12 | empty | 0% | 32% | 32% | person-strength radar target in range: waiting spot too close? |

## Speed

| Folder | Trial | Frames/s | YOLO ms/frame |
| --- | --- | --- | --- |
| results_20261205_174018 | T1 | 18.0 | 38 |
| results_20261205_174018 | T2 | 17.7 | 39 |
| results_20261205_174018 | T3 | 17.6 | 39 |
| results_20261205_174018 | T4 | 17.7 | 39 |
| results_20261205_174018 | T5 | 20.6 | 33 |
| results_20261205_174018 | T6 | 20.7 | 34 |
| results_20261205_174018 | T7 | 20.9 | 32 |
| results_20261206_134042 | T1 | 22.5 | 29 |
| results_20261206_134042 | T2 | 22.1 | 29 |
| results_20261206_134042 | T3 | 22.0 | 30 |
| results_20261206_134042 | T4 | 22.1 | 29 |
| results_20261206_134042 | T5 | 22.1 | 29 |
| results_20261206_134042 | T6 | 22.5 | 30 |
| results_20261206_134042 | T7 | 22.4 | 29 |
