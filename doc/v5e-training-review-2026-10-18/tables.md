### T1 — logged training loss (epoch mean) against the held-out script, [S43f] runs

Held-out = `/data/scmd/data/s43f_v1/heldout/<arm>.seed<s>.json` (test1000, EMA, 4 draws, micro 16). Training = `/data/scmd/runs/<run>/metrics.jsonl`, mean of the per-step `loss` over the epoch's 2,523 steps, 1-based epochs (epoch e = the checkpoint after e epochs). Content shares from `d0_scale.json`.

| run | content share (train batching) | ep 1 train / held | ep 10 | ep 50 | ep 100 | held ÷ train at 100 |
|---|---|---|---|---|---|---|
| s43f-none-s1 | 0.2334 | 0.9334 / 0.5553 | 0.3871 / 0.2527 | 0.2835 / 0.2029 | 0.2122 / 0.1891 | 0.891 |
| s43f-none-s2 | 0.2333 | 0.9366 / 0.5598 | 0.3869 / 0.2516 | 0.2801 / 0.2033 | 0.2079 / 0.1883 | 0.906 |
| s43f-leancore-s1 | 0.2296 | 0.9233 / 0.5615 | 0.3846 / 0.2575 | 0.2836 / 0.2067 | 0.2080 / 0.1937 | 0.931 |
| s43f-leancore-s2 | 0.2291 | 0.9248 / 0.5619 | 0.3835 / 0.2563 | 0.2822 / 0.2067 | 0.2068 / 0.1926 | 0.931 |
| s43f-top100-s1 | 0.2214 | 0.9064 / 0.5611 | 0.3771 / 0.2590 | 0.2779 / 0.2072 | 0.2061 / 0.1951 | 0.947 |
| s43f-top100-s2 | 0.2215 | 0.9035 / 0.5635 | 0.3796 / 0.2594 | 0.2771 / 0.2087 | 0.2030 / 0.1961 | 0.966 |

### T2 — the scale of the number: canvas per example and content share of the denominator

| where | mean canvas positions per example | content share of Σ(1/t) | source |
|---|---|---|---|
| training, s43f-leancore-s1 | 134.9 | 0.2296 | `canvas_ly*` counters, last checkpoint event |
| training, s43f-leancore-s2 | 135.17 | 0.2291 | `canvas_ly*` counters, last checkpoint event |
| training, s43f-none-s1 | 132.69 | 0.2334 | `canvas_ly*` counters, last checkpoint event |
| training, s43f-none-s2 | 132.72 | 0.2333 | `canvas_ly*` counters, last checkpoint event |
| training, s43f-top100-s1 | 139.86 | 0.2214 | `canvas_ly*` counters, last checkpoint event |
| training, s43f-top100-s2 | 139.8 | 0.2215 | `canvas_ly*` counters, last checkpoint event |
| training, s43h-leancore-shown-s1 (partial copy, to ep98) | 132.69 | 0.2334 | `canvas_ly*` counters, last checkpoint event |
| training, s43h-nonedeep-s1 (partial copy, to ep3) | 151.6 | 0.2043 | `canvas_ly*` counters, last checkpoint event |
| held-out script, test1000 | 324.61 (stored denominator ÷ row-draws: 324.96) | 0.1479 | 16 rows per batch in population order, canvas = next power of two above the longest proof + 1 |
| held-out script, train1000 | 242.69 (stored denominator ÷ row-draws: 241.1) | 0.1342 | 16 rows per batch in population order, canvas = next power of two above the longest proof + 1 |
| held-out script, val1000 | 378.37 (stored denominator ÷ row-draws: 378.21) | 0.1412 | 16 rows per batch in population order, canvas = next power of two above the longest proof + 1 |

Proof lengths (tokens, no eos): train rows mean 30.0 / median 13 / p90 72; test1000 mean 47.0; val1000 mean 52.4; train1000 mean 31.6.

Per canvas bucket (training, micro 8): content share of the step's denominator, upper bound (all eight proofs at the bucket's mean) and lower bound (the other seven at the mean of proofs that fit):

| canvas Ly | train proofs landing here | mean length incl. eos | content share upper | lower |
|---|---|---|---|---|
| 16 | 91,649 | 8.5 | 0.5322 | 0.5322 |
| 32 | 31,681 | 22.9 | 0.7144 | 0.4229 |
| 64 | 19,385 | 45.4 | 0.7101 | 0.3173 |
| 128 | 11,450 | 89.4 | 0.6986 | 0.2385 |
| 256 | 5,466 | 175.8 | 0.6867 | 0.1794 |
| 512 | 1,830 | 344.1 | 0.672 | 0.1369 |

### T3 — D1: the loss by position class (none s1; probe `v5e_loss_probe.py`, EMA weights, 1 draw unless stated)

| rows | epoch | loss (Σ/Σ) | content: share of denominator / of numerator / CE per weight | pointer: denom / num / CE | eos CE | tail: denom share / num share / CE |
|---|---|---|---|---|---|---|
| test1000 (4 draws) | 10 | 0.2527 | 0.123 / 0.755 / 1.554 | 0.021 / 0.232 / 2.758 | 0.551 | 0.853 / 0.006 / 0.017 |
| test1000 (4 draws) | 50 | 0.2029 | 0.123 / 0.761 / 1.257 | 0.021 / 0.226 / 2.158 | 0.472 | 0.853 / 0.006 / 0.015 |
| test1000 (4 draws) | 100 | 0.1891 | 0.123 / 0.766 / 1.179 | 0.021 / 0.222 / 1.974 | 0.427 | 0.853 / 0.005 / 0.012 |
| val1000 (unseen) | 10 | 0.2465 | 0.120 / 0.777 / 1.591 | 0.019 / 0.212 / 2.774 | 0.554 | 0.858 / 0.006 / 0.016 |
| val1000 (unseen) | 25 | 0.2157 | 0.120 / 0.775 / 1.388 | 0.019 / 0.214 / 2.450 | 0.518 | 0.858 / 0.006 / 0.014 |
| val1000 (unseen) | 40 | 0.2021 | 0.120 / 0.775 / 1.301 | 0.019 / 0.213 / 2.286 | 0.510 | 0.858 / 0.006 / 0.014 |
| val1000 (unseen) | 50 | 0.1942 | 0.120 / 0.774 / 1.249 | 0.019 / 0.213 / 2.202 | 0.498 | 0.858 / 0.006 / 0.014 |
| val1000 (unseen) | 100 | 0.1776 | 0.120 / 0.771 / 1.137 | 0.019 / 0.218 / 2.056 | 0.437 | 0.858 / 0.005 / 0.011 |
| train1000 (seen, uniform) | 10 | 0.2061 | 0.110 / 0.774 / 1.448 | 0.019 / 0.209 / 2.214 | 0.518 | 0.867 / 0.007 / 0.018 |
| train1000 (seen, uniform) | 25 | 0.1771 | 0.110 / 0.777 / 1.249 | 0.019 / 0.205 / 1.864 | 0.479 | 0.867 / 0.008 / 0.016 |
| train1000 (seen, uniform) | 40 | 0.1601 | 0.110 / 0.777 / 1.129 | 0.019 / 0.204 / 1.679 | 0.448 | 0.867 / 0.008 / 0.015 |
| train1000 (seen, uniform) | 50 | 0.1514 | 0.110 / 0.779 / 1.072 | 0.019 / 0.201 / 1.568 | 0.441 | 0.867 / 0.008 / 0.014 |
| train1000 (seen, uniform) | 100 | 0.1156 | 0.110 / 0.786 / 0.825 | 0.019 / 0.194 / 1.153 | 0.347 | 0.867 / 0.008 / 0.011 |
| train1000lm, bin-ordered (seen, length-matched) | 10 | 1.1202 | 0.533 / 0.802 / 1.684 | 0.081 / 0.189 / 2.608 | 0.491 | 0.372 / 0.003 / 0.095 |
| train1000lm, bin-ordered (seen, length-matched) | 25 | 0.9813 | 0.533 / 0.803 / 1.478 | 0.081 / 0.188 / 2.268 | 0.445 | 0.372 / 0.003 / 0.087 |
| train1000lm, bin-ordered (seen, length-matched) | 40 | 0.9120 | 0.533 / 0.806 / 1.378 | 0.081 / 0.185 / 2.072 | 0.428 | 0.372 / 0.003 / 0.085 |
| train1000lm, bin-ordered (seen, length-matched) | 50 | 0.8710 | 0.533 / 0.804 / 1.312 | 0.081 / 0.186 / 1.997 | 0.422 | 0.372 / 0.004 / 0.088 |
| train1000lm, bin-ordered (seen, length-matched) | 100 | 0.7177 | 0.533 / 0.810 / 1.090 | 0.081 / 0.179 / 1.579 | 0.383 | 0.372 / 0.004 / 0.078 |
| train1000lm, shuffled (seen, length-matched) | 100 | 0.1557 | 0.118 / 0.813 / 1.071 | 0.017 / 0.174 / 1.586 | 0.428 | 0.862 / 0.007 / 0.012 |
| val1000 (4 draws) | 10 | 0.2565 | 0.119 / 0.776 / 1.677 | 0.020 / 0.213 / 2.786 | 0.544 | 0.859 / 0.005 / 0.016 |
| val1000 (4 draws) | 50 | 0.2057 | 0.119 / 0.777 / 1.346 | 0.020 / 0.211 / 2.213 | 0.479 | 0.859 / 0.006 / 0.013 |
| val1000 (4 draws) | 100 | 0.1903 | 0.119 / 0.776 / 1.243 | 0.020 / 0.214 / 2.073 | 0.431 | 0.859 / 0.005 / 0.010 |
| train1000 (4 draws) | 10 | 0.2016 | 0.112 / 0.776 / 1.393 | 0.019 / 0.206 / 2.219 | 0.490 | 0.865 / 0.008 / 0.018 |
| train1000 (4 draws) | 50 | 0.1494 | 0.112 / 0.778 / 1.035 | 0.019 / 0.202 / 1.609 | 0.415 | 0.865 / 0.009 / 0.015 |
| train1000 (4 draws) | 100 | 0.1161 | 0.112 / 0.781 / 0.808 | 0.019 / 0.199 / 1.230 | 0.340 | 0.865 / 0.009 / 0.012 |
| train1000lm, shuffled (4 draws) | 10 | 0.2448 | 0.118 / 0.802 / 1.664 | 0.017 / 0.187 / 2.647 | 0.527 | 0.862 / 0.006 / 0.016 |
| train1000lm, shuffled (4 draws) | 50 | 0.1885 | 0.118 / 0.803 / 1.283 | 0.017 / 0.184 / 2.008 | 0.460 | 0.862 / 0.006 / 0.014 |
| train1000lm, shuffled (4 draws) | 100 | 0.1550 | 0.118 / 0.807 / 1.061 | 0.017 / 0.180 / 1.612 | 0.396 | 0.862 / 0.006 / 0.011 |
| train1000lm, bin-ordered (4 draws) | 10 | 1.0875 | 0.544 / 0.800 / 1.599 | 0.081 / 0.192 / 2.576 | 0.463 | 0.363 / 0.003 / 0.082 |
| train1000lm, bin-ordered (4 draws) | 50 | 0.8228 | 0.544 / 0.801 / 1.212 | 0.081 / 0.190 / 1.922 | 0.402 | 0.363 / 0.003 / 0.076 |
| train1000lm, bin-ordered (4 draws) | 100 | 0.6612 | 0.544 / 0.805 / 0.979 | 0.081 / 0.184 / 1.503 | 0.357 | 0.363 / 0.004 / 0.069 |

### T4 — seen against unseen rows on one scale (content CE per content weight, none s1, EMA, 4-draw design where marked)

| epoch | logged train ÷ content share (tail CE≈0) | train1000 uniform seen (4 draws) | train1000lm shuffled seen, length-matched (4 draws) | val1000 unseen (4 draws) | unseen ÷ seen, length-matched | unseen ÷ seen, uniform |
|---|---|---|---|---|---|---|
| 10 | 1.6585 | 1.3927 | 1.6636 | 1.6766 | 1.008 | 1.204 |
| 50 | 1.2148 | 1.0349 | 1.2830 | 1.3464 | 1.049 | 1.301 |
| 100 | 0.9092 | 0.8076 | 1.0607 | 1.2433 | 1.172 | 1.539 |

Order dependence of the raw number — the SAME 1,000 length-matched seen rows, same checkpoints, same corruption seed, batched in length-bin order (canvases tight) against shuffled order (canvases like val1000's):

| epoch | bin-ordered: loss / tail share of denominator / content CE per weight | shuffled: loss / tail share / content CE per weight |
|---|---|---|
| 10 | 1.0875 / 0.363 / 1.5993 | 0.2448 / 0.862 / 1.6636 |
| 50 | 0.8228 / 0.363 / 1.2120 | 0.1885 / 0.862 / 1.2830 |
| 100 | 0.6612 / 0.363 / 0.9789 | 0.1550 / 0.862 / 1.0607 |

1-draw against 4-draw levels (same rows, same first draw): val1000 epoch 100 1 draw 0.1776, 4 draws 0.1903; train1000 0.1156 / 0.1161.

### T5 — D2: context ablation, content CE ratio (ablated ÷ right context), paired bootstrap 95% CI over rows

| run | rows | epoch | BASE rolled | TARGET rolled | both rolled |
|---|---|---|---|---|---|
| s43h-init-shown-s1 | val1000 (heldout) | 100 | 1.787 [1.706, 1.878] | 1.341 [1.293, 1.396] | 2.231 [2.105, 2.382] |
| s43h-leancore-shown-s1 | val1000 (heldout) | 100 | 1.796 [1.712, 1.892] | 1.353 [1.306, 1.413] | 2.225 [2.102, 2.385] |
| s43f-leancore-s1 | val1000 (heldout) | 100 | 1.539 [1.465, 1.639] | 1.382 [1.333, 1.443] | 2.004 [1.895, 2.142] |
| s43f-none-s1 | train1000 (train) | 10 | 1.211 [1.182, 1.251] | 1.181 [1.150, 1.217] | 1.425 [1.370, 1.490] |
| s43f-none-s1 | train1000 (train) | 25 | 1.295 [1.248, 1.350] | 1.269 [1.222, 1.329] | 1.630 [1.538, 1.743] |
| s43f-none-s1 | train1000 (train) | 40 | 1.401 [1.344, 1.474] | 1.345 [1.288, 1.414] | 1.830 [1.710, 1.983] |
| s43f-none-s1 | train1000 (train) | 50 | 1.471 [1.403, 1.557] | 1.403 [1.332, 1.489] | 1.948 [1.813, 2.115] |
| s43f-none-s1 | train1000 (train) | 100 | 2.024 [1.852, 2.265] | 1.875 [1.714, 2.084] | 2.977 [2.632, 3.405] |
| s43f-none-s1 | train1000lm (train) | 10 | 1.158 [1.138, 1.184] | 1.140 [1.121, 1.163] | 1.329 [1.292, 1.372] |
| s43f-none-s1 | train1000lm (train) | 25 | 1.243 [1.213, 1.282] | 1.193 [1.167, 1.227] | 1.474 [1.422, 1.538] |
| s43f-none-s1 | train1000lm (train) | 40 | 1.309 [1.269, 1.359] | 1.244 [1.210, 1.286] | 1.588 [1.522, 1.671] |
| s43f-none-s1 | train1000lm (train) | 50 | 1.358 [1.314, 1.415] | 1.279 [1.241, 1.325] | 1.681 [1.604, 1.779] |
| s43f-none-s1 | train1000lm (train) | 100 | 1.651 [1.564, 1.765] | 1.549 [1.470, 1.649] | 2.249 [2.088, 2.452] |
| s43f-none-s1 | train1000lmshuf (train) | 100 | 1.728 [1.629, 1.856] | 1.557 [1.477, 1.657] | 2.420 [2.242, 2.652] |
| s43f-none-s1 | val1000 (heldout) | 10 | 1.197 [1.165, 1.231] | 1.114 [1.101, 1.129] | 1.336 [1.304, 1.371] |
| s43f-none-s1 | val1000 (heldout) | 25 | 1.272 [1.235, 1.316] | 1.159 [1.140, 1.182] | 1.482 [1.436, 1.535] |
| s43f-none-s1 | val1000 (heldout) | 40 | 1.348 [1.302, 1.402] | 1.196 [1.172, 1.226] | 1.603 [1.545, 1.671] |
| s43f-none-s1 | val1000 (heldout) | 50 | 1.372 [1.329, 1.421] | 1.225 [1.199, 1.257] | 1.665 [1.604, 1.740] |
| s43f-none-s1 | val1000 (heldout) | 100 | 1.668 [1.580, 1.777] | 1.365 [1.321, 1.420] | 2.143 [2.029, 2.292] |
| s43f-none-s2 | val1000 (heldout) | 100 | 1.629 [1.557, 1.705] | 1.352 [1.308, 1.407] | 2.074 [1.973, 2.201] |
| s43h-nonedeep-s1 | train1000deep (train) | 10 | 1.197 [1.167, 1.235] | 1.166 [1.138, 1.199] | 1.406 [1.352, 1.475] |
| s43h-nonedeep-s1 | train1000deep (train) | 40 | 1.403 [1.334, 1.494] | 1.346 [1.287, 1.423] | 1.822 [1.698, 1.986] |
| s43h-nonedeep-s1 | val1000deep (heldout) | 10 | 1.182 [1.157, 1.209] | 1.106 [1.093, 1.121] | 1.321 [1.292, 1.354] |
| s43h-nonedeep-s1 | val1000deep (heldout) | 40 | 1.346 [1.302, 1.400] | 1.199 [1.175, 1.230] | 1.596 [1.534, 1.667] |
| s43f-top100-s2 | val1000 (heldout) | 100 | 1.524 [1.450, 1.615] | 1.391 [1.342, 1.453] | 1.973 [1.873, 2.095] |

### T6 — D3: teacher-forced pointer accuracy on val1000 (masked gold-pointer positions, EMA)

| run | epoch | n gold-pointer positions | joint argmax = gold | argmax within pointer block = gold | gold rank ≤ 3 | ≤ 16 | chance (1/K) | argmax is some pointer | content top-1 |
|---|---|---|---|---|---|---|---|---|---|
| s43f-leancore-s1 | 16 | 3,308 | 0.227 | 0.340 | 0.589 | 0.919 | 0.0078 | 0.513 | 0.514 |
| s43f-leancore-s1 | 50 | 3,308 | 0.306 | 0.418 | 0.658 | 0.942 | 0.0078 | 0.565 | 0.564 |
| s43f-leancore-s1 | 100 | 3,308 | 0.351 | 0.466 | 0.700 | 0.948 | 0.0078 | 0.592 | 0.592 |
| s43f-none-s1 | 1 | 3,754 | 0.032 | 0.110 | 0.267 | 0.681 | 0.0078 | 0.108 | 0.204 |
| s43f-none-s1 | 10 | 15,363 | 0.213 | 0.318 | 0.558 | 0.898 | 0.0078 | 0.485 | 0.482 |
| s43f-none-s1 | 16 | 3,754 | 0.248 | 0.349 | 0.587 | 0.910 | 0.0078 | 0.523 | 0.521 |
| s43f-none-s1 | 25 | 3,754 | 0.271 | 0.379 | 0.617 | 0.920 | 0.0078 | 0.550 | 0.540 |
| s43f-none-s1 | 40 | 3,754 | 0.311 | 0.413 | 0.640 | 0.931 | 0.0078 | 0.573 | 0.562 |
| s43f-none-s1 | 50 | 15,363 | 0.319 | 0.429 | 0.657 | 0.933 | 0.0078 | 0.562 | 0.553 |
| s43f-none-s1 | 100 | 15,363 | 0.367 | 0.471 | 0.696 | 0.940 | 0.0078 | 0.595 | 0.579 |
| s43f-none-s2 | 16 | 3,754 | 0.247 | 0.350 | 0.594 | 0.919 | 0.0078 | 0.529 | 0.521 |
| s43f-none-s2 | 50 | 3,754 | 0.328 | 0.435 | 0.664 | 0.938 | 0.0078 | 0.579 | 0.575 |
| s43f-none-s2 | 100 | 3,754 | 0.365 | 0.468 | 0.701 | 0.945 | 0.0078 | 0.604 | 0.602 |
| s43f-top100-s2 | 100 | 3,043 | 0.357 | 0.474 | 0.721 | 0.955 | 0.0078 | 0.583 | 0.589 |
| s43h-init-shown-s1 | 16 | 3,220 | 0.240 | 0.348 | 0.600 | 0.926 | 0.0078 | 0.514 | 0.517 |
| s43h-init-shown-s1 | 50 | 3,220 | 0.307 | 0.427 | 0.664 | 0.951 | 0.0078 | 0.558 | 0.570 |
| s43h-init-shown-s1 | 100 | 3,220 | 0.361 | 0.475 | 0.702 | 0.955 | 0.0078 | 0.589 | 0.595 |
| s43h-leancore-shown-s1 | 16 | 3,308 | 0.233 | 0.344 | 0.597 | 0.921 | 0.0078 | 0.513 | 0.516 |
| s43h-leancore-shown-s1 | 50 | 3,308 | 0.308 | 0.426 | 0.666 | 0.948 | 0.0078 | 0.567 | 0.572 |
| s43h-leancore-shown-s1 | 100 | 3,308 | 0.362 | 0.475 | 0.705 | 0.950 | 0.0078 | 0.598 | 0.598 |
| s43h-nonedeep-s1 | 10 | 3,754 | 0.214 | 0.317 | 0.547 | 0.905 | 0.0078 | 0.503 | 0.496 |
| s43h-nonedeep-s1 | 40 | 3,754 | 0.297 | 0.395 | 0.637 | 0.931 | 0.0078 | 0.574 | 0.563 |

### T7 — raw against EMA weights (none s1, val1000)

| epoch | EMA loss | raw loss | EMA content CE/w | raw content CE/w |
|---|---|---|---|---|
| 10 | 0.2465 | 0.2661 | 1.5906 | 1.7118 |
| 100 | 0.1776 | 0.1811 | 1.1373 | 1.1599 |

### T8 — verified pass@k on the complement (881 targets), epoch 100, as the scorer wrote them

| campaign | arm | seed | pass@1 | pass@32 | pass@128 | paired gain @32 vs none | CI95 of the two-seed mean gain | qualifies |
|---|---|---|---|---|---|---|---|---|
| s43f_v1 | lean_core | seed1 | 0.0289 | 0.0895 | 0.1170 | -0.0130 | [-0.0331, -0.0122] | — |
| s43f_v1 | lean_core | seed2 | 0.0274 | 0.0780 | 0.1098 | -0.0322 | [-0.0331, -0.0122] | — |
| s43f_v1 | none | seed1 | 0.0348 | 0.1025 | 0.1352 | — | — | — |
| s43f_v1 | none | seed2 | 0.0345 | 0.1102 | 0.1411 | — | — | — |
| s43f_v1 | top100 | seed1 | 0.0265 | 0.0808 | 0.1059 | -0.0217 | [-0.0347, -0.0144] | — |
| s43f_v1 | top100 | seed2 | 0.0285 | 0.0828 | 0.1137 | -0.0273 | [-0.0347, -0.0144] | — |
| s43h_v1 | init_shown | seed1 | 0.0344 | 0.0992 | 0.1310 | -0.0033 | [-0.0136, 0.0045] | False |
| s43h_v1 | init_shown | seed2 | 0.0369 | 0.1043 | 0.1310 | -0.0059 | [-0.0136, 0.0045] | False |
| s43h_v1 | lean_core_shown | seed1 | 0.0368 | 0.1063 | 0.1421 | 0.0038 | [-0.0112, 0.0080] | False |
| s43h_v1 | lean_core_shown | seed2 | 0.0352 | 0.1030 | 0.1319 | -0.0072 | [-0.0112, 0.0080] | False |
| s43h_v1 | none | seed1 | 0.0348 | 0.1025 | 0.1352 | — | — | — |
| s43h_v1 | none | seed2 | 0.0345 | 0.1102 | 0.1411 | — | — | — |

### T9 — D5: the none_deep epoch-16 pointer-emission reads

| read | seed 1 n_pred / n_gold / ratio | seed 2 | checkpoint sha (seed 1 / seed 2) |
|---|---|---|---|
| stored, `s43h_v1/ptr/` (GPU, 2026-10-17) | 2238 / 3358 / 0.666468 | 2238 / 3358 / 0.666468 |  /  |
| re-read, GPU, `d5/` | 2238 / 3358 / 0.666468 | 2238 / 3358 / 0.666468 | b52e7ca2d47ee0fc / 8599eb0069be2b99 |
| re-read, CPU, `d5/` | 2238 / 3358 / 0.666468 | 2238 / 3358 / 0.666468 |  /  |
| first 48 rows (`--limit 48`), GPU (48: CPU, scratch) | 127 / 186 / 0.682796 | 123 / 186 / 0.661290 |  /  |
| first 500 rows (`--limit 500`), GPU | 1146 / 1688 / 0.678910 | 1155 / 1688 / 0.684242 |  /  |
| first 999 rows (`--limit 999`), GPU | 2236 / 3356 / 0.666269 | 2240 / 3356 / 0.667461 |  /  |

The two archived checkpoints: 790 tensors, 158 bitwise equal, max |Δ| 1.390 (`d5_nonedeep_ckpt_compare.json`).

