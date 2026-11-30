# Lambaura

**Why the name.** *Epilepsy* comes from the Greek *epilambanein*, "to seize" (*epi-* + *lambanein*,
"to take") [5]. **Lambaura** joins *lambanein* with *aura*, the warning many people feel before a seizure:
the app's job is to catch the seizure so that someone can come.

Try it on a phone: https://nildaberenipek-tech.github.io/lambaura/app/

> **We do not predict seizures. We detect them, and get a person to the patient's side.**
> Research prototype for the AI for Medicine Hackathon. **Not a medical device.**

An open-source phone app for people with epilepsy who live alone. It watches movement (and
heart rate where available) during sleep, uses a seizure profile entered by the doctor to set
personal alarm rules, lets the patient say a private code word when they feel an aura, and
sends a location message to chosen contacts if they do not answer an "Are you OK?" countdown.

*Status: day 1 of development. Sections marked TODO will be filled with held-out results.*

## The problem

- Epilepsy affects around 50 million people worldwide, and about 5 million are diagnosed each year [1].
- Sudden unexpected death in epilepsy (SUDEP) affects about 1 in 1,000 adults with epilepsy each
  year [2].
- The presence and frequency of generalized tonic-clonic seizures (GTCS) is a major risk factor:
  people with 3 or more GTCS per year have a 15-fold increased risk of SUDEP. In epilepsy
  monitoring units, a GTCS was always the event that preceded SUDEP [2, 3]. Nocturnal seizures may
  also increase risk (low evidence) [2].
- The presence of another person in the bedroom is *associated* with a lower SUDEP risk. The
  AAN/AES guideline says clinicians may advise selected patients with frequent GTCS and nocturnal
  seizures to use nocturnal supervision or other precautions, such as a remote listening device
  (Level C, the weakest recommendation level) [2]. The same guideline notes that night-time
  observation can be "overly burdensome and intrusive".
- People who live alone have no one in the room. Existing alternatives (medical watches,
  subscriptions, seizure dogs) cost money that many patients do not have.

**What we claim and what we do not.** We try to make a night-time precaution cheap and open
source: detect a probable convulsive seizure and get a person to check on the patient. We do
**not** claim the app prevents SUDEP; no study has tested that for this app.

## Quick start (reproduce)

```bash
python -m pip install --user -r requirements.txt
python src/download_data.py --labels             # seizure labels for all 125 patients (~3 MB)
python src/make_split.py                         # locks the patient-level test set (seed 42)
python src/download_data.py --sub 031 --run 03   # one night of ECG + motion (~80 MB)
python src/plot_seizure.py                       # -> results/seizure_sub-031_run-03.png
```

## Data

SeizeIT2 (OpenNeuro ds005873 v1.1.0, CC0): 125 patients, 883 annotated seizures,
~11,600 hours of wearable recordings from 5 European epilepsy monitoring units.
We use the single-lead ECG (256 Hz) and the 3-axis accelerometers (25 Hz) of the chest and
neck sensors. Seizure labels come from video-EEG review by clinicians.

![One real seizure](results/seizure_sub-031_run-03.png)

*A held-out test patient (sub-031): a focal-to-bilateral tonic-clonic seizure during sleep.
Heart rate rises from a median of 58 to ~140 beats/min, and 2-8 Hz movement power is about
100x the level of the minutes before. This figure was used only for visual inspection; no
threshold was tuned on this patient.*

## Evaluation protocol (fixed before any modelling)

- **Patient-level split**, seed 42, stratified by whether a patient had a tonic-clonic (f2b)
  seizure: 94 train patients (707 seizures, 44 f2b) / 31 test patients (176 seizures, 11 f2b).
  Saved in `configs/split.json`. Test patients are never used for training or tuning;
  the final test is run once.
- Windows: 10 s, 50 % overlap.
- Metrics: sensitivity per seizure (%), false alarms per 24 h, detection latency (s),
  reported per seizure type and asleep vs awake, with patient-level bootstrap 95 % CIs.
- Baselines: motion threshold only, heart rate only, motion + heart rate.
- The final test script (`src/final_test.py`) was committed before it was run; it records the
  SHA-256 of `app/model.json` and the git commit in `results/final_test.json`.

## Evaluation: locked test set, run once

Phone motion model (`app/model.json`, the exact model the app runs), app default threshold
(chosen on training patients for at most 2 false alarms per 24 h). 30 test patients with motion
data, 2,909 hours. 95 % confidence intervals: bootstrap over patients.

| Seizures | Detected | Sensitivity [95% CI] | Median latency |
|---|---|---|---|
| **Tonic-clonic (focal to bilateral)** | **10 / 11** (9 patients) | **91 % [67-100]** | **56 s** |
| Other motor | 12 / 87 | 14 % [6-29] | 34 s |
| Non-motor or unknown | 5 / 74 | 7 % [0-13] | 61 s |
| All seizures | 27 / 172 | 16 % [10-23] | 51 s |
| During sleep | 14 / 53 | 26 % [15-50] | 51 s |

**False alarms: 2.15 per 24 h [1.45-3.05]** (261 in 2,909 h; the training-set target was 2).

Other operating points (same test, same model): at most 1 false alarm/24 h on train gave
9/11 tonic-clonic (82 %) with 1.17 false alarms/24 h; at most 4 gave 10/11 (91 %) with 3.80.
The single-feature baseline (movement power rule) detected 0/11 tonic-clonic seizures.
Full tables: `results/final_test.md`; every seizure: `results/final_test_per_seizure.csv`.

![Alarm latency, final test](results/final_test_latency.png)

**How to read this.**
- The app is built for convulsive (tonic-clonic) seizures, and that is where it works: 10 of 11.
  With only 11 such seizures the interval is wide (67-100 %); a larger test is needed.
- Latency is measured from the clinicians' seizure onset. Focal-to-bilateral seizures start
  without movement, so part of the ~56 s passes before there is anything to detect. One seizure
  lasting 8 minutes was caught only after 425 s. The missed one lasted 45 s.
- Seizures without strong movement are mostly not detected. That is expected for a movement
  sensor; we do not claim to detect them.
- 4 seizures in the test patients could not be evaluated because their recordings have no motion file.
- Two of the 11 tonic-clonic seizures come from sub-024; one of these nights was seen before the
  test by mistake (see "Deviations" below). Without that night the result is 9 / 10.
- **These numbers are for a sensor on the chest (SeizeIT2), in hospital.** A phone lying on a
  mattress has not been tested.


## Deviations from the evaluation protocol

We list every time the locked test set was touched before the final evaluation:

1. **Day 1, sub-031 (test patient):** one night was plotted to look at the signals
   (`results/seizure_sub-031_run-03.png`). No model existed yet.
2. **Day 1-2, sub-024 run-07 (test patient), by mistake:** we believed sub-024 was a training
   patient and used this night to check that the feature code ran, and later to compare the Python
   and JavaScript detectors on real data. In doing so we saw the detector's output on this one night
   (the tonic-clonic seizure was detected; one false alarm in 19 h). **No model was trained on it,
   and no threshold or model setting was changed because of it.** Two small changes to the feature
   code were made at that time (a noise floor for the standard deviation, and "no rhythm" for flat
   windows); both were made because Python and JavaScript disagreed on flat windows, not because
   of detection performance. The night stays in the test set: removing it after seeing a good
   result would bias the estimate. Since then, `tests/test_parity_real.py` and
   `src/make_replay.py` refuse test patients.

## Limitations (known on day 1)

- Most SeizeIT2 seizures are focal; the app's main target (nocturnal tonic-clonic seizures)
  is only 55 of 883 events (11 in our test set), so those confidence intervals will be wide.
- Recorded in hospitals, with sensors on the chest and the back of the neck. A phone on a
  mattress or a wrist watch sees different signals. Not validated at home.
- Motion artefacts corrupt beat-to-beat heart rate during convulsions (see grey trace above).

## Who benefits, and who could be harmed

TODO

## With another month

TODO (e.g. emergency-number integration, home validation study, wrist-sensor data)

## References

1. World Health Organization. Epilepsy fact sheet. https://www.who.int/news-room/fact-sheets/detail/epilepsy
2. American Academy of Neurology and American Epilepsy Society. Practice guideline: Sudden
   unexpected death in epilepsy incidence rates and risk factors. *Neurology*, published online
   24 April 2017 (print issue 25 April 2017). Summary for clinicians: AAN.com/guidelines.
3. Ryvlin P, Nashef L, Lhatoo SD, et al. Incidence and mechanisms of cardiorespiratory arrests in
   epilepsy monitoring units (MORTEMUS): a retrospective study. *Lancet Neurol* 2013;12:966-977
   (cited in [2]).
4. SeizeIT2 dataset, see [ATTRIBUTION.md](ATTRIBUTION.md).
5. Merriam-Webster Dictionary, "epilepsy", etymology. https://www.merriam-webster.com/dictionary/epilepsy

## AI use

TODO
