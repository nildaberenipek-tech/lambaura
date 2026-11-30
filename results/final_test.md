# Final test (locked test patients, run once)

Model: Beside phone motion model, SeizeIT2 training patients only (87 patients, seed 42).
Test patients with motion data: 30. 95 % CIs: bootstrap over patients.
Seizures in these patients: 176, of which 4 could not be evaluated because their recording has no motion file ({'sz_foc_a_nm_behavior': 3, 'sz_foc_ia_nm_behavior': 1}).
Model SHA-256: `ff727b7ba43cdfce2335acc4d5982d027c24a595629f4bc68294f50099a033f0`, git commit `4c13b3a6d70bc396ba99e56ff4b707903f41d255`.

## app default (<= 2 FA/24h on train)

False alarms: 261 in 2909 h = **2.15 per 24 h** [1.45-3.05]

| Seizures | Detected | Sensitivity [95% CI] | Median latency (s) |
|---|---|---|---|
| tonic-clonic | 10/11 (9 patients) | 91% [67-100] | 56 |
| other motor | 12/87 (17 patients) | 14% [6-29] | 34 |
| non-motor or unknown | 5/74 (14 patients) | 7% [0-13] | 61 |
| all seizures | 27/172 (30 patients) | 16% [10-23] | 51 |
| asleep | 14/53 (10 patients) | 26% [15-50] | 51 |
| awake | 12/104 (26 patients) | 12% [6-21] | 62 |

## <= 1 FA/24h on train

False alarms: 142 in 2909 h = **1.17 per 24 h** [0.76-1.67]

| Seizures | Detected | Sensitivity [95% CI] | Median latency (s) |
|---|---|---|---|
| tonic-clonic | 9/11 (9 patients) | 82% [50-100] | 56 |
| other motor | 7/87 (17 patients) | 8% [0-23] | 27 |
| non-motor or unknown | 2/74 (14 patients) | 3% [0-6] | 68 |
| all seizures | 18/172 (30 patients) | 10% [6-18] | 51 |
| asleep | 9/53 (10 patients) | 17% [11-50] | 51 |
| awake | 8/104 (26 patients) | 8% [3-16] | 69 |

## <= 4 FA/24h on train

False alarms: 461 in 2909 h = **3.80 per 24 h** [2.78-5.04]

| Seizures | Detected | Sensitivity [95% CI] | Median latency (s) |
|---|---|---|---|
| tonic-clonic | 10/11 (9 patients) | 91% [67-100] | 53 |
| other motor | 17/87 (17 patients) | 20% [9-31] | 33 |
| non-motor or unknown | 8/74 (14 patients) | 11% [0-20] | 64 |
| all seizures | 35/172 (30 patients) | 20% [12-26] | 51 |
| asleep | 19/53 (10 patients) | 36% [16-50] | 40 |
| awake | 15/104 (26 patients) | 14% [9-24] | 63 |

## baseline: motion power rule (<= 2 FA/24h on train)

False alarms: 45 in 2896 h = **0.37 per 24 h** [0.00-1.31]

| Seizures | Detected | Sensitivity [95% CI] | Median latency (s) |
|---|---|---|---|
| tonic-clonic | 0/11 (9 patients) | 0% [0-0] | - |
| other motor | 3/87 (17 patients) | 3% [0-21] | 8 |
| non-motor or unknown | 0/74 (14 patients) | 0% [0-0] | - |
| all seizures | 3/172 (30 patients) | 2% [0-9] | 8 |
| asleep | 0/53 (10 patients) | 0% [0-0] | - |
| awake | 0/104 (26 patients) | 0% [0-0] | - |
