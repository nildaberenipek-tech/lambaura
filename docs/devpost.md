# Devpost submission text (draft)

## Inspiration
Sudden unexpected death in epilepsy (SUDEP) affects about 1 in 1,000 adults with epilepsy each year,
and a tonic-clonic seizure is the usual trigger. Having someone in the bedroom is associated with lower
risk, but people who live alone have no one there, and medical watches, subscriptions or seizure dogs
cost money many patients do not have. The name comes from the Greek *lambanein*, "to seize", the root
of the word epilepsy, joined with *aura*.

## What it does
Lambaura is a free web app. In sleep mode the phone's motion sensor feeds a seizure detector that runs on
the phone. When it fires, chosen contacts are notified at once and the phone asks "Are you OK?". With
no answer, contacts get an emergency message with the location, the phone speaks first-aid instructions,
and a one-tap call button appears. It also has an aura button (and a Siri/Bixby/Assistant routine for a
locked phone), a seizure log, optional aftercare questions, a diary, and a doctor report.

## How we built it
- Data: SeizeIT2 (125 patients, 883 seizures, ~11,600 h of wearable recordings, CC0).
- 94 training / 31 test patients, split by patient on day 1 with a fixed seed; the test set was locked.
- Features computed exactly as a phone sees them (causal, relative to the same person's previous hour);
  gradient-boosted trees exported to JSON and run in JavaScript. Python and JavaScript agree to 2e-16.
- App: plain HTML/JS on GitHub Pages; optional automatic alerts through ntfy; English and Turkish.

## Evaluation
Locked test set, run once, with the exact model the app runs: **10 of 11 tonic-clonic seizures detected
(91 %, 95 % CI 67-100)**, median 56 s after onset, **2.15 false alarms per 24 h**. A single-feature
baseline caught 0 of 11. Every tonic-clonic seizure was caught in 8 of the 9 patients who had one.
Full details, per-seizure and per-patient tables are in the README.

## Who benefits, and who could be harmed
Benefits: people with convulsive seizures who sleep alone, their families, and their doctors.
Risks: a missed seizure can give a false sense of safety; false alarms can lead to alarm fatigue; spoken
alerts could disturb sound-sensitive patients; location data is sensitive. The README lists what we did
about each.

## Challenges
Our first motion model detected almost nothing: sensor scale differed by orders of magnitude between
patients. Expressing every feature relative to the same person's previous hour, and using trees, took
tonic-clonic detection on training patients from 2 % to 88 %. We also found, and reported, a mistake:
one test-patient night was looked at before the final test.

## Limitations
Only 11 tonic-clonic seizures in the test set; hospital recordings with a chest sensor; not tested with a
phone on a mattress or at home; most non-motor seizures are not detected.

## What's next
A ~25 USD chest band with motion, ECG and EMG; a caregiver mode with QR pairing and free push alerts;
native apps; a home study with ethics approval; a new, unseen test set.

## Built with
Python, NumPy, SciPy, pandas, scikit-learn, NeuroKit2, pyEDFlib, JavaScript, HTML/CSS, GitHub Pages, ntfy.
