# Attribution

## Data
- **SeizeIT2**: Bhagubai M, Chatzichristos C, Swinnen L, Macea J, Zhang J, Lagae L, Jansen K,
  Schulze-Bonhage A, Sales F, Mahler B, Weber Y, Van Paesschen W, De Vos M. "SeizeIT2: Wearable Dataset
  Of Patients With Focal Epilepsy." *Scientific Data* 2025. doi:10.1038/s41597-025-05580-x.
  Dataset: OpenNeuro ds005873 v1.1.0, doi:10.18112/openneuro.ds005873.v1.1.0. Licence CC0.
  We count 883 annotated seizures in the event files, as in the journal version (the preprint reports 886).

## Code and libraries
- NumPy, SciPy, pandas, Matplotlib (BSD-style licences)
- scikit-learn (BSD-3): gradient-boosted trees (`HistGradientBoostingClassifier`), logistic regression, grouped cross-validation
- NeuroKit2 (MIT): Makowski D. et al., *Behavior Research Methods* 2021, doi:10.3758/s13428-020-01516-y (ECG cleaning, R-peak detection)
- pyEDFlib (BSD-2): reading EDF files
- Playwright (Apache-2.0): automated browser tests of the app (not part of the app)
- ntfy (Apache-2.0 / GPL-2.0), ntfy.sh public service: optional automatic alerts
- qrcode-generator 1.4.4 (MIT), Kazuhiko Arase: QR codes for pairing a family phone; copied into `app/vendor/qrcode.js`
- Apart from that, the app uses no third-party code or fonts.

## Related work (not used in our code)
- SeizeIT2 seizure detection challenge: https://biomedepi.github.io/seizure_detection_challenge
- ECG-based detection on SeizeIT2: "ECG-Based Detection of Epileptic Seizures in Real-World Wearable
  Settings: Insights from the SeizeIT2 Dataset", *Sensors* 2025, doi:10.3390/s25247687
- Commercial and research seizure alarms we compare ourselves with in the README and presentation:
  EpiWatch (Apple Watch), Embrace (Empatica), NightWatch, SeizAlarm, EpiCentr, Epipal.

## Clinical sources
See the References section of the README (WHO fact sheet, AAN/AES SUDEP guideline, MORTEMUS).
