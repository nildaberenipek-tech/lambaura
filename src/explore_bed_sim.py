"""Exploratory: how much weaker can the movement signal get before the app's model stops detecting
tonic-clonic seizures? A rough stand-in for "phone on the mattress instead of a sensor on the chest".

Training patients only (the test set stays locked). Uses every training recording that has a
tonic-clonic seizure and a motion file. For each recording, the chest acceleration is changed to

    a' = gravity + gain * (a - gravity) + noise

gravity: 2 s moving average of each axis (the posture part, kept as it is)
gain:    how much of the body movement reaches the phone (1 = same as the chest sensor)
noise:   white noise per axis, in milli-g, like a phone's own sensor noise

and then run through the same features, model (app/model.json) and alarm rule as the app.

Limits: (1) the model was trained on these patients, so the gain = 1 row is optimistic; the point is
how the numbers change as the gain drops. (2) A mattress does not just make movement smaller: it
also changes its shape. This simulation cannot show that; only real phone-on-bed recordings can.
(3) False alarms here come only from recordings that contain a tonic-clonic seizure.

    python src/explore_bed_sim.py        # downloads ~810 MB of motion files, deletes them after use
"""
import concurrent.futures as cf
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from download_data import PREFIX, fetch, list_keys
from extract_features import labels_for, read_channels
from metrics import evaluate, seizure_table
from phone_model import score_trees
import stream_features as SF

warnings.filterwarnings("ignore")
GAINS = [1.0, 0.3, 0.1, 0.03]
NOISE_MG = [0.0, 1.0, 3.0]
SEED = 42


def conditions():
    return [(g, n) for g in GAINS for n in NOISE_MG if not (g == 1.0 and n > 0)]


def chest_acc(sub, run):
    stem = f"{sub}_ses-01_task-szMonitoring_run-{run:02d}"
    raw_dir = f"data/raw/bedsim_{sub}_{run:02d}"
    path = fetch(f"{PREFIX}{sub}/ses-01/mov/{stem}_mov.edf", raw_dir)
    labs = {p: [f"{p} ACC {a}" for a in "XYZ"] for p in ["ECGEMG SD", "EEG SD"]}
    ch = read_channels(path, labs["ECGEMG SD"] + labs["EEG SD"])
    os.remove(path)
    os.rmdir(raw_dir)
    sensor = "ECGEMG SD" if all(l in ch for l in labs["ECGEMG SD"]) else "EEG SD"
    return np.vstack([ch[l][0] for l in labs[sensor]]), stem


def process(sub, run, model, thr):
    acc, stem = chest_acc(sub, run)
    k = 2 * SF.FS
    grav = np.vstack([pd.Series(x).rolling(k, center=True, min_periods=1).mean().to_numpy() for x in acc])
    one_g = np.median(np.linalg.norm(grav, axis=0))          # the file's unit for 1 g
    rng = np.random.default_rng(SEED + int(sub[4:]) * 100 + run)
    white = rng.standard_normal(acc.shape)
    out = []
    for gain, noise_mg in conditions():
        a = grav + gain * (acc - grav) + white * noise_mg * 1e-3 * one_g
        base = pd.DataFrame(SF.base_features(a))
        feats = SF.context_features(base)
        n = len(base)
        _, _, _, impd = labels_for(f"data/events/{stem}_events.tsv", n)
        df = pd.DataFrame({"sub": sub, "run": run, "t": np.arange(n) * 5 + 5, "impd": impd})
        df["score"] = score_trees(model, feats[SF.FEATURES].to_numpy())
        out.append((gain, noise_mg, df))
    return out


def main():
    list_keys()
    model = json.load(open("app/model.json"))
    thr = model["thresholds"]["default"]
    subs = set(json.load(open("configs/split.json"))["train"])
    sz = seizure_table(subs)
    keys = {k for k, _ in list_keys()}
    runs = sorted({(s, int(r)) for s, r in zip(sz["sub"], sz["run"])
                   if f"{PREFIX}{s}/ses-01/mov/{s}_ses-01_task-szMonitoring_run-{int(r):02d}_mov.edf" in keys
                   and sz[(sz["sub"] == s) & (sz["run"] == r)]["sz_type"].str.contains("f2b").any()})
    print(len(runs), "training recordings with a tonic-clonic seizure and a motion file", flush=True)
    results = {c: [] for c in conditions()}
    with cf.ProcessPoolExecutor(4) as ex:
        futs = [ex.submit(process, s, r, model, thr) for s, r in runs]
        for i, f in enumerate(cf.as_completed(futs), 1):
            for gain, noise, df in f.result():
                results[(gain, noise)].append(df)
            print(f"{i}/{len(runs)}", flush=True)
    rows = []
    for (gain, noise), dfs in results.items():
        df = pd.concat(dfs, ignore_index=True)
        per_sz, s = evaluate(df, "score", thr, sz)
        tc = per_sz[per_sz["sz_type"].str.contains("f2b")]
        rows.append({"movement_gain": gain, "noise_mg": noise,
                     "tonic_clonic_detected": int(tc["detected"].sum()), "tonic_clonic": len(tc),
                     "median_latency_s": float(tc["latency_s"].median()),
                     "fa_per_24h": round(s["fa_per_24h"], 2), "hours": round(s["hours"], 1)})
    res = pd.DataFrame(rows).sort_values(["movement_gain", "noise_mg"], ascending=[False, True])
    print(res.to_string(index=False))
    json.dump({"note": "exploratory, training patients only, model trained on them; NOT test results",
               "threshold": thr, "rows": res.to_dict("records")},
              open("results/explore_bed_sim.json", "w"), indent=1)


if __name__ == "__main__":
    main()
