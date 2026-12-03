# Lambaura

**A free, open-source night-time alarm for convulsive seizures, for people with epilepsy who sleep alone.**
Research prototype for the AI for Medicine Hackathon. **Not a medical device.**

> We do not predict seizures. We detect them, and get a person to the patient's side.

- **Try it on a phone:** https://nildaberenipek-tech.github.io/lambaura/app/
  (Real recording: plays a hospital night of a patient the model never saw, and shows when the alarm goes off.)
- **Result on locked test patients (run once):** 10 of 11 tonic-clonic seizures detected
  (91 %, 95 % CI 67-100), median 56 s after onset, 2.15 false alarms per 24 h. [Evaluation](#evaluation-locked-test-set-run-once)

**Why the name.** *Epilepsy* comes from the Greek *epilambanein*, "to seize" (*epi-* + *lambanein*,
"to take") [5]. **Lambaura** joins *lambanein* with *aura*, the warning many people feel before a
seizure: the app's job is to catch the seizure so that someone can come.

## What the app does

1. **Sleep mode.** The phone's motion sensor feeds a seizure detector that runs on the phone
   (`app/detector.js`, model in `app/model.json`). Nothing is sent to a server.
2. **Instant heads-up.** When the detector fires, the chosen contacts get a notification at once
   ("possible seizure, asking them now"), and the phone asks **"Are you OK?"** (20 s by default).
3. **No answer: emergency.** Contacts get a message with time, address and map location
   (automatically through the free ntfy app, or SMS/WhatsApp). The phone speaks first-aid
   instructions out loud for anyone nearby, and shows a one-tap call button with a script to read.
4. **Aura.** One tap (or, with the phone locked, a Siri/Bixby/Google Assistant routine named after
   the patient's code word) tells contacts and starts a 60 s check-in; detection becomes more
   sensitive for 10 minutes.
5. **Doctor's profile** (seizure type, usual length), **seizure log**, optional **aftercare questions**
   (how do you feel, possible triggers, medication), a private **diary** with a 0-10 stress scale,
   and a **report for the doctor** (summary + spreadsheet), shared only when the patient chooses.
6. **Family mode.** A relative or friend installs the same app in family mode by scanning a QR code
   on the patient's phone. It shows whether sleep mode is on, rings (choice of three sounds) when an
   alert comes, shows how long ago it arrived (with a call-now warning after 5 minutes), the map, a
   call button and short first-aid steps, and has an **"I'm coming"** button; the patient's screen then
   shows who is on the way.
   **Location is shared only if the patient allows it** (never / only in an alert / also when sleep mode
   starts). If the patient saved their home, alerts say "at home" or "not at home", and the family phone
   shows a ready-to-read script for the emergency call with the current address or coordinates and how
   many minutes ago the alert came. Addresses are not looked up from coordinates, so the location is
   not sent to a map service. (Web version: the family
   phone keeps the app open; when it is locked, the free ntfy app shows the same alerts.)
7. English and Turkish; calm display; no flashing anywhere; spoken alerts can be switched off for
   people whose seizures can be triggered by sound.

## The problem

- Epilepsy affects around 50 million people worldwide, and about 5 million are diagnosed each year [1].
- Sudden unexpected death in epilepsy (SUDEP) affects about 1 in 1,000 adults with epilepsy each year [2].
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

**What we claim and what we do not.** We try to make a night-time precaution cheap and open source:
detect a probable convulsive seizure and get a person to check on the patient. We do **not** claim
the app prevents SUDEP; no study has tested that for this app.

## Data

SeizeIT2 (OpenNeuro ds005873 v1.1.0, CC0) [4]: 125 patients, 883 annotated seizures, ~11,600 hours of
wearable recordings from 5 European epilepsy monitoring units. Seizure labels come from video-EEG
review by clinicians. We use the 3-axis accelerometer on the chest (25 Hz; the one on the back of
the neck when the chest one is missing). For exploratory analyses we also use the single-lead ECG
(256 Hz) and the deltoid EMG (256 Hz). Some recordings have no motion file; they are reported, not dropped silently.

![One real seizure](results/seizure_sub-031_run-03.png)

*Test patient sub-031: a focal-to-bilateral tonic-clonic seizure during sleep. Heart rate rises from a
median of 58 to ~140 beats/min, and 2-8 Hz movement power is about 100x the level of the minutes before.*

## Method

1. **Windows.** 10 s windows every 5 s. All filters are causal (forward only) and all context uses the
   past only, exactly as on a phone (`src/stream_features.py`).
2. **Features (8).** Movement power in 2-8 Hz and 0.3-2 Hz, standard deviation and line length, each
   expressed **relative to the same person's previous hour** (sensor scale differs by orders of
   magnitude between people; a first model without this failed completely); rhythm (share of power at
   the dominant frequency, and that frequency); change of posture over the last 2 minutes.
3. **Model.** Gradient-boosted trees (150 trees, depth 4, scikit-learn), trained on training patients only.
   Exported to JSON and run in the browser; Python and JavaScript agree to 2e-16 on a synthetic night
   and on an 18-hour real training night (`tests/test_parity.py`, `tests/test_parity_real.py`).
4. **Alarm rule.** Alarm after 2 windows in a row above the threshold; then no new alarm for 120 s.
   Threshold chosen on training patients (cross-validation) for at most 2 false alarms per 24 h.

Baselines and alternatives tried on training patients (5-fold CV grouped by patient, at most
2 false alarms / 24 h; `results/baselines_train_cv.csv`, `results/phone_model_train_cv.csv`):

| Detector (training CV) | Tonic-clonic detected |
|---|---|
| Movement power threshold | 5 % |
| Heart-rate rise threshold | 50 % |
| Logistic regression, movement | 2 % |
| Logistic regression, movement + heart rate | 50 % |
| Trees, movement (older offline features) | 75 % |
| **Trees, movement, phone-identical features (the app)** | **88 %** (36/41) |

## Evaluation protocol (fixed before any modelling)

- **Patient-level split**, seed 42, stratified by whether a patient had a tonic-clonic seizure:
  94 training patients (707 seizures, 44 tonic-clonic) / 31 test patients (176 seizures, 11 tonic-clonic).
  Saved in `configs/split.json` on day 1. Test patients were never used for training or tuning.
  Not every recording has a motion file: 87 of the 94 training patients and 30 of the 31 test patients
  have motion data (the 31st, sub-090, has none). So the model was trained on 87 patients and tested on 30.
- **Event matching:** a seizure counts as detected if an alarm goes off between 30 s before its onset and
  60 s after its end; every other alarm is a false alarm. Windows during impedance checks are ignored.
- **Metrics:** sensitivity per seizure, false alarms per 24 h, latency from onset; by seizure type and
  asleep/awake; 95 % confidence intervals by bootstrap over patients (2,000 resamples, seed 42).
- `src/final_test.py` was committed **before** it was run, and it refuses to run twice. It records the
  SHA-256 of `app/model.json` and the git commit in `results/final_test.json`.

## Evaluation: locked test set, run once

Phone motion model (`app/model.json`, the exact model the app runs), app default threshold.
30 test patients with motion data, 2,909 hours.

| Seizures | Detected | Sensitivity [95% CI] | Median latency |
|---|---|---|---|
| **Tonic-clonic (focal to bilateral)** | **10 / 11** (9 patients) | **91 % [67-100]** | **56 s** |
| Other motor | 12 / 87 | 14 % [6-29] | 34 s |
| Non-motor or unknown | 5 / 74 | 7 % [0-13] | 61 s |
| All seizures | 27 / 172 | 16 % [10-23] | 51 s |
| During sleep | 14 / 53 | 26 % [15-50] | 51 s |

**Tonic-clonic seizures during sleep: 4 / 4 detected** (latency 35-56 s). The "During sleep" row is mostly
focal seizures: 49 of the 53 are not tonic-clonic. Of the 11 tonic-clonic seizures, 4 were during sleep,
5 awake and 2 unknown. One of the 4 is the sub-024 night described under "Deviations". Counted from
`results/final_test_per_seizure.csv`; 4 seizures are too few for a confidence interval.

**False alarms: 2.15 per 24 h [1.45-3.05]** (261 in 2,909 h; the training-set target was 2).

- Other operating points (same test, same model): the "at most 1 false alarm/24 h" threshold gave 9/11
  tonic-clonic (82 %) with 1.17 false alarms/24 h; "at most 4" gave 10/11 (91 %) with 3.80.
- The single-feature baseline (movement power rule) detected 0/11 tonic-clonic seizures.
- **Per patient** (`results/final_test_per_patient.md`): every tonic-clonic seizure was detected in 8 of
  the 9 patients who had one. False alarms per 24 h: median 1.79 across the 30 patients; the 3 patients
  with the most false alarms account for 88 of the 261.
- Full tables: `results/final_test.md`; every seizure: `results/final_test_per_seizure.csv`.

![Alarm latency, final test](results/final_test_latency.png)

**How to read this.**
- The app is built for convulsive (tonic-clonic) seizures, and that is where it works: 10 of 11.
  With only 11 such seizures the interval is wide (67-100 %); a larger test is needed.
- Latency is measured from the clinicians' seizure onset. Focal-to-bilateral seizures start without
  movement, so part of the ~56 s passes before there is anything to detect. One seizure lasting 8
  minutes was caught only after 425 s. The missed one lasted 45 s.
- Seizures without strong movement are mostly not detected. That is expected for a movement sensor;
  we do not claim to detect them.
- 4 seizures in the test patients could not be evaluated because their recordings have no motion file
  (all non-motor).
- Two of the 11 tonic-clonic seizures come from sub-024; one of these nights was seen before the test by
  mistake (see "Deviations" below). Without that night the result is 9 / 10.
- **These numbers are for a sensor on the chest (SeizeIT2), in hospital.** A phone lying on a mattress
  or in a pocket has not been tested.

## Deviations from the evaluation protocol

Every time the locked test set was touched before the final evaluation:

1. **Day 1, sub-031 (test patient):** one night was plotted to look at the signals
   (`results/seizure_sub-031_run-03.png`). No model existed yet.
2. **Day 1-2, sub-024 run-07 (test patient), by mistake:** we believed sub-024 was a training patient and
   used this night to check that the feature code ran, and later to compare the Python and JavaScript
   detectors on real data. In doing so we saw the detector's output on this one night (the tonic-clonic
   seizure was detected; one false alarm in 19 h). **No model was trained on it, and no threshold or model
   setting was changed because of it.** Two small changes to the feature code were made at that time (a
   noise floor for the standard deviation, and "no rhythm" for flat windows); both were made because
   Python and JavaScript disagreed on flat windows, not because of detection performance. The night stays
   in the test set: removing it after seeing a good result would bias the estimate. Since then,
   `tests/test_parity_real.py` refuses test patients.

After the final test, the app's "Real recording" screen was switched to test patient sub-031
(`src/make_replay.py --allow-test`), and the per-patient table was computed from the same predictions.

## Exploratory analyses (training patients only, after the final test)

To decide what to build next we ran three experiments with 5-fold cross-validation on **training
patients only** (`src/explore_train_cv.py`, `results/explore_train_cv.json`). The test set was not
touched. These are not test results, and some of them did not work.

| Sensors (training CV, at most 2 false alarms / 24 h) | Tonic-clonic detected | Median latency | All seizures detected |
|---|---|---|---|
| Motion only (the app) | 36/41 (88 %) | 57 s | 8 % |
| Motion + heart rate (ECG) | 33/41 (80 %) | 59 s | 17 % |
| Motion + EMG (deltoid) | 33/41 (80 %) | **50 s** | 7 % |
| Motion + heart rate + EMG | 33/41 (80 %) | 59 s | 18 % |

- **Heart rate** roughly doubles detection of *other* seizure types, but does not help tonic-clonic
  seizures, probably because convulsions corrupt the ECG (see the figure above).
- **EMG** brings the alarm about 7 s earlier for tonic-clonic seizures, but catches fewer of them.
- So adding sensors to the same model does not simply make it better. A band would need a smarter way
  to combine them (for example, separate detectors for convulsive and non-convulsive seizures).
- **Personalisation by seizure type** (one alarm threshold per seizure profile entered by the doctor,
  instead of one for everyone) made **no difference**: the three thresholds came out almost identical
  (0.945-0.949) and so did detection. The per-patient test results point elsewhere: 3 of 30 patients
  produced a third of all false alarms, so adapting to each person's own nights looks more promising.

### Phone on the bed instead of a sensor on the chest (simulation)

The model was trained on a chest sensor; the app runs on a phone lying on the bed. A mattress passes on
only part of the body's movement, and a phone sensor adds its own noise. We simulated both on the 41
tonic-clonic seizures of the training patients (39 recordings, 347 h; `src/explore_bed_sim.py`,
`results/explore_bed_sim.json`): only a fraction ("gain") of the movement is kept, posture is kept,
and white noise (in milli-g per axis) is added. Same features, model, threshold and alarm rule as the app.

| Movement reaching the phone | Added sensor noise | Tonic-clonic detected | False alarms / 24 h |
|---|---|---|---|
| 100 % (chest, as recorded) | none | 35/41 | 1.66 |
| 30 % | none | 34/41 | 1.87 |
| 10 % | none | 33/41 | 0.76 |
| 3 % | none | 30/41 | 0.55 |
| 30 % | 1 mg | 28/41 | 0.35 |
| 10 % | 1 mg | 3/41 | 0.07 |
| 30 % | 3 mg | 3/41 | 0.07 |
| 10 % or 3 % | 3 mg | 0/41 | 0 |

- A weaker signal alone hardly matters: the features are relative to the person's own last hour, so a
  smaller scale cancels out. What breaks detection is **the movement sinking into the sensor's noise**.
  So the question for the phone is not "how much weaker", but "how far above its own noise floor".
- The model was trained on these patients, so the numbers may be optimistic (although 35/41 is close to
  the 36/41 of cross-validation); the trend is the result.
  A mattress also changes the shape of the movement, which this cannot simulate.
- This is why the next step is a measured one: the app's Test night mode now records the score and the
  raw movement of every 5 s window, so a phone on the chest and a phone on the bed can be compared
  during the same movements.



## Limitations

- **Small target group.** Only 55 of 883 SeizeIT2 seizures are tonic-clonic; 11 in our test set.
- **Hospital, chest sensor.** Recorded in epilepsy monitoring units, with the sensor taped to the chest.
  Patients were often awake and moving in a hospital, which differs from a bedroom at night. A phone on a
  mattress sees a damped signal; we have not measured how much worse it is. A simulation (see
  "Phone on the bed") shows detection holds while the movement stays well above the phone's sensor
  noise and collapses below it.
- **No home data.** False alarms at home, at night, are unknown. Our 2.15 per 24 h includes daytime.
- **Who is in the data.** SeizeIT2 lists sex but not age or ethnicity in its public participant file; we
  cannot say whether children or older adults are represented. Not validated for children.
- **Web app limits.** On iPhone the screen must stay on and the phone must be charging, because a
  locked iPhone pauses web pages. A website cannot send SMS by itself or call an emergency number; ntfy
  sends alerts automatically, SMS/WhatsApp need a tap. The code word works with the phone locked only
  through the phone's assistant (Siri, Bixby, Google Assistant), and we have not tested it widely.
- **Heart rate during convulsions** is corrupted by motion artefacts (grey trace in the figure above).

## Who benefits, and who could be harmed

**Who benefits**
- People with tonic-clonic seizures who sleep alone and cannot afford a medical watch or a seizure dog.
- Families and partners: they can sleep instead of checking every few hours, and are woken when it matters.
- Doctors: an objective log of night-time alarms, which patients often cannot report themselves.

**Who could be harmed, and what we do about it**

| Risk | Who | What we did |
|---|---|---|
| **Missed seizure, false sense of safety** (1 of 11 missed in test; the true miss rate could be up to ~1 in 3) | Patient | "Not a medical device" on every screen and in the first-run consent; the app does not replace the doctor's safety plan; non-motor seizures are stated as not detected. |
| **False alarms** (about 2 per 24 h in hospital data) lead to alarm fatigue, contacts stop responding, needless emergency calls | Contacts, patient, emergency services | A check-in before any emergency message; the emergency number is never called automatically; "all OK" message when the patient answers; false alarms are logged so the doctor can see them. |
| Spoken alerts startle a person after a seizure, or trigger seizures in sound-sensitive epilepsy | Patient | Calm voice, only after no answer; can be switched off in the doctor's section. |
| Privacy: location and health data | Patient | Everything stays on the phone; reports leave only when the patient shares them; location is sent only if the patient allows it (default: only in an alert) and is never sent to a map service; ntfy alerts use a random family code and the app explains that anyone with the code can read them. |
| People whose seizures do not involve strong movement get little benefit | Patients with focal non-motor seizures | Stated in the app and README; the doctor's seizure-type field is shown first. |
| Phone screen on all night: battery, heat | Patient | Dark screen, charging reminder. |

## With another month

1. **Lambaura band: a chest band (~20-30 USD) with motion, ECG and EMG** (`HARDWARE.md`). It matches the
   sensor the model was trained on, and on iPhone a Bluetooth band can keep working with the screen locked.
2. **Family mode as a native app**: the web version needs the app open on the family phone; a native
   app would get push notifications with an alarm sound even when locked (no SMS costs), with messages
   end-to-end encrypted using a key shared in the QR code.
3. **Native apps**: background monitoring on Android with the code word listened for while locked; iOS
   Critical Alerts for caregivers (needs Apple approval).
4. **A new test set**: an external dataset or, with ethics approval, our own recordings, because the
   current test set has been used.
5. **Home study** (with ethics approval): false alarms per night with a phone on the mattress and with the band.
6. **Fewer false alarms**: night-only operation and adaptation to each person over their first nights
   (personalisation by seizure type did not help in our training data; see Exploratory analyses).
7. **Emergency services**: where countries offer a data or text channel to emergency numbers, send the
   alert there directly.

## Reproduce

Python 3.13, packages in `requirements.txt`; Node 22 for the parity tests. Seeds and settings are in
`configs/default.json`. Raw data is downloaded on the fly and deleted after feature extraction.

```bash
python -m pip install --user -r requirements.txt
python src/download_data.py --labels                       # labels for all 125 patients (~3 MB)
python src/make_split.py                                   # patient split, seed 42 (refuses if it already exists)
PYTHONPATH=src python src/extract_stream.py --split train  # phone-identical features (downloads ~25 GB, deletes as it goes)
PYTHONPATH=src python src/phone_model.py                   # CV thresholds + app/model.json
python tests/test_parity.py                                # Python vs JavaScript, synthetic night
python tests/test_parity_real.py                           # Python vs JavaScript, a real training night
PYTHONPATH=src python src/extract_stream.py --split test
PYTHONPATH=src python src/final_test.py --i-know-this-is-a-rerun   # the final test (already run once)
PYTHONPATH=src python src/per_patient.py
```

Older baselines (`results/baselines_train_cv.csv`): `src/extract_features.py --split train`, then
`src/baselines.py`. Exploratory analyses: `src/extract_emg.py`, then `src/explore_train_cv.py --emg`.

## References

1. World Health Organization. Epilepsy fact sheet. https://www.who.int/news-room/fact-sheets/detail/epilepsy
2. American Academy of Neurology and American Epilepsy Society. Practice guideline: Sudden unexpected death
   in epilepsy incidence rates and risk factors. *Neurology*, published online 24 April 2017 (print issue
   25 April 2017). Summary for clinicians: AAN.com/guidelines.
3. Ryvlin P, Nashef L, Lhatoo SD, et al. Incidence and mechanisms of cardiorespiratory arrests in epilepsy
   monitoring units (MORTEMUS): a retrospective study. *Lancet Neurol* 2013;12:966-977 (cited in [2]).
4. SeizeIT2 dataset, see [ATTRIBUTION.md](ATTRIBUTION.md).
5. Merriam-Webster Dictionary, "epilepsy", etymology. https://www.merriam-webster.com/dictionary/epilepsy

Code, data and tools used are listed with licences in [ATTRIBUTION.md](ATTRIBUTION.md).

## AI use

TODO (written by the team)
