"""EXPLORATORY: surface EMG features (left deltoid, 256 Hz) on the same 10 s / 5 s window grid.

Training patients only. Used to estimate, in cross-validation, whether a band with an EMG electrode
could detect tonic-clonic seizures earlier than movement alone. Not used by the app.

    python src/extract_emg.py   ->  data/features_emg/sub-XXX_run-YY.csv
Features per window (causal filters, like the phone pipeline):
    emg_rms   : log10 RMS of the 20-120 Hz band
    emg_hf    : share of 20-120 Hz power above 60 Hz (tonic contraction shifts power up)
    rel_emg   : emg_rms minus the median of the previous hour (per person)
"""
import concurrent.futures as cf
import json
import os
import warnings

import numpy as np
import pandas as pd
from scipy.signal import butter, sosfilt

from download_data import PREFIX, fetch, list_keys
from extract_features import read_channels, runs_of

warnings.filterwarnings("ignore")
OUT = "data/features_emg"
FS, WIN, STEP = 256, 2560, 1280
SOS = butter(4, [20, 120], btype="band", fs=FS, output="sos")
SOS_HI = butter(4, [60, 120], btype="band", fs=FS, output="sos")


def process(sub, run):
    out = f"{OUT}/sub-{sub}_run-{run}.csv"
    if os.path.exists(out):
        return out
    stem = f"sub-{sub}_ses-01_task-szMonitoring_run-{run}"
    key = f"{PREFIX}sub-{sub}/ses-01/emg/{stem}_emg.edf"
    if key not in EMG_KEYS:
        return "no emg"
    d = f"data/raw/emg_{sub}_{run}"
    path = fetch(key, d)
    import pyedflib
    f = pyedflib.EdfReader(path)
    x, fs = f.readSignal(0), f.getSampleFrequency(0)
    f.close()
    os.remove(path); os.rmdir(d)
    assert fs == FS, fs
    n_win = (len(x) - WIN) // STEP + 1
    rms, hf = np.full(n_win, np.nan), np.full(n_win, np.nan)
    for i in range(n_win):
        a, b = i * STEP, i * STEP + WIN
        buf = x[max(0, a - WIN):b]                     # 10 s warm-up, causal
        if not np.isfinite(buf).all():
            continue
        band = sosfilt(SOS, buf)[-WIN:]
        hi = sosfilt(SOS_HI, buf)[-WIN:]
        p, ph = np.mean(band ** 2), np.mean(hi ** 2)
        rms[i] = 0.5 * np.log10(p + 1e-12)
        hf[i] = ph / p if p > 0 else np.nan
    s = pd.Series(rms)
    rel = rms - s.rolling(720, min_periods=12).median().shift(1).to_numpy()
    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame({"sub": f"sub-{sub}", "run": run, "t": np.arange(n_win) * 5 + 5,
                  "emg_rms": rms, "emg_hf": hf, "rel_emg": rel}).to_csv(out, index=False, float_format="%.6g")
    return out


EMG_KEYS = {k for k, _ in list_keys() if "/emg/" in k and k.endswith(".edf")}

if __name__ == "__main__":
    todo = runs_of(set(json.load(open("configs/split.json"))["train"]))
    print(len(todo), "runs", flush=True)
    with cf.ProcessPoolExecutor(4) as ex:
        futs = {ex.submit(process, s, r): (s, r) for s, r in todo}
        for k, fu in enumerate(cf.as_completed(futs), 1):
            try:
                fu.result()
            except Exception as e:
                print("FAILED", futs[fu], repr(e)[:150], flush=True)
            if k % 100 == 0:
                print(f"{k}/{len(todo)}", flush=True)
