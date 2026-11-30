"""EXPLORATORY analyses on TRAINING patients only (5-fold cross-validation grouped by patient).

Done after the final test, to decide what to build next. These numbers are NOT test results:
the locked test set has been used once and is not touched here.

    python src/explore_train_cv.py            # sensors: motion vs motion + heart rate; personalisation
    python src/explore_train_cv.py --emg      # also motion + EMG and motion + heart rate + EMG

Questions:
  1. Sensors: how much would a band with ECG (heart rate) and/or EMG add to the phone's motion model?
  2. Personalisation: does an alarm threshold set per seizure type (as entered by the doctor in the app)
     beat one threshold for everyone, at the same false-alarm budget?
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold

sys.path.insert(0, os.path.dirname(__file__))
import stream_features as SF
from metrics import CFG, evaluate, seizure_table, threshold_for_fa

TARGET_FA = 2


def load(with_emg):
    subs = set(json.load(open("configs/split.json"))["train"])
    rows = []
    for f in sorted(glob.glob("data/features_stream/*.csv")):
        name = os.path.basename(f)
        if name[:7] not in subs:
            continue
        d = pd.read_csv(f, usecols=["sub", "run", "t", "label", "impd"] + SF.FEATURES)
        v2 = f"data/features_v2/{name}"
        if os.path.exists(v2):
            h = pd.read_csv(v2, usecols=lambda c: c in ["t", "hr", "hr_delta"])
            d = d.merge(h, on="t", how="left")
        if with_emg:
            e = f"data/features_emg/{name}"
            if os.path.exists(e):
                d = d.merge(pd.read_csv(e, usecols=["t", "rel_emg", "emg_hf"]), on="t", how="left")
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    for c in ["hr", "hr_delta", "rel_emg", "emg_hf"]:
        if c not in d:
            d[c] = np.nan
    g = d.groupby(["sub", "run"], sort=False)
    d["hr_rel"] = d["hr"] - g["hr"].transform(lambda x: x.rolling(720, min_periods=12).median().shift(1))
    d["impd"] = d["impd"].astype(bool)
    return d, subs


def oof(d, feats):
    out = np.full(len(d), np.nan)
    for tr, va in GroupKFold(n_splits=5).split(d, groups=d["sub"]):
        t = d.iloc[tr]
        t = t[~t["impd"]]
        neg = t[t["label"] == 0].sample(n=min((t["label"] == 0).sum(), 300000), random_state=CFG["seed"])
        tt = pd.concat([t[t["label"] == 1], neg])
        m = HistGradientBoostingClassifier(max_depth=4, max_iter=150, learning_rate=0.1,
                                           class_weight="balanced", random_state=CFG["seed"])
        m.fit(tt[feats], tt["label"])
        out[va] = m.predict_proba(d.iloc[va][feats])[:, 1]
    return out


def summary(per, s):
    f2b = per["sz_type"].str.contains("f2b")
    return {"tonic-clonic detected": f"{int(per.loc[f2b, 'detected'].sum())}/{int(f2b.sum())}",
            "tonic-clonic %": round(100 * per.loc[f2b, "detected"].mean(), 1),
            "tonic-clonic median latency s": per.loc[f2b & per["detected"], "latency_s"].median(),
            "all seizures %": round(s["sensitivity_pct"], 1), "false alarms / 24 h": round(s["fa_per_24h"], 2)}


def patient_profile(seizures):
    """What a doctor would enter in the app: tonic-clonic if the patient has them, else focal with or without movement."""
    prof = {}
    for sub, g in seizures.groupby("sub"):
        t = g["sz_type"]
        prof[sub] = ("tonic-clonic" if t.str.contains("f2b|tonicClonic").any()
                     else "focal-motor" if t.str.contains("_m_|_m$").any() else "focal-nonmotor")
    return prof


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emg", action="store_true")
    a = ap.parse_args()
    d, subs = load(a.emg)
    seizures = seizure_table(subs)
    have = set(zip(d["sub"], d["run"].astype(int)))
    seizures = seizures[[(s_, int(r_)) in have for s_, r_ in zip(seizures["sub"], seizures["run"])]]
    print(f"{d['sub'].nunique()} training patients, {len(seizures)} seizures with motion data, "
          f"heart rate available in {100 * d['hr'].notna().mean():.0f}% of windows"
          + (f", EMG in {100 * d['rel_emg'].notna().mean():.0f}%" if a.emg else ""), flush=True)

    sets = {"motion (phone)": SF.FEATURES, "motion + heart rate": SF.FEATURES + ["hr_rel", "hr_delta"]}
    if a.emg:
        sets["motion + EMG"] = SF.FEATURES + ["rel_emg", "emg_hf"]
        sets["motion + heart rate + EMG"] = SF.FEATURES + ["hr_rel", "hr_delta", "rel_emg", "emg_hf"]
    res = {"note": "training patients only, 5-fold CV grouped by patient; NOT test results", "sensors": {}}
    for name, feats in sets.items():
        d["s"] = oof(d, feats)
        thr, per, s = threshold_for_fa(d, "s", seizures, TARGET_FA, 0.0, 1.0, iters=18)
        res["sensors"][name] = summary(per, s)
        print(name, res["sensors"][name], flush=True)
        if name == "motion (phone)":
            d["phone"] = d["s"]

    # personalisation: one threshold per seizure profile vs one for everyone, same false-alarm budget
    prof = patient_profile(seizure_table(subs))
    d["profile"] = d["sub"].map(prof).fillna("focal-nonmotor")
    _, per_all, s_all = threshold_for_fa(d, "phone", seizures, TARGET_FA, 0.0, 1.0, iters=18)
    pers_rows, fa_total, hours_total = [], 0, 0.0
    res["personalisation"] = {}
    for g in ["tonic-clonic", "focal-motor", "focal-nonmotor"]:
        dg, sg = d[d["profile"] == g], seizures[seizures["sub"].map(prof) == g]
        thr_g, per_g, s_g = threshold_for_fa(dg, "phone", sg, TARGET_FA, 0.0, 1.0, iters=18)
        pers_rows.append(per_g); fa_total += s_g["n_false_alarms"]; hours_total += s_g["hours"]
        one = per_all[per_all["sub"].map(prof) == g]
        res["personalisation"][g] = {"patients": int(dg["sub"].nunique()), "seizures": len(sg),
                                     "one threshold for all: detected %": round(100 * one["detected"].mean(), 1),
                                     "threshold per profile: detected %": round(100 * per_g["detected"].mean(), 1),
                                     "threshold": round(thr_g, 4)}
        print(g, res["personalisation"][g], flush=True)
    per_p = pd.concat(pers_rows)
    res["personalisation"]["overall"] = {
        "one threshold: all seizures %": round(s_all["sensitivity_pct"], 1), "one threshold: FA/24h": round(s_all["fa_per_24h"], 2),
        "per profile: all seizures %": round(100 * per_p["detected"].mean(), 1), "per profile: FA/24h": round(24 * fa_total / hours_total, 2)}
    print("overall", res["personalisation"]["overall"])
    json.dump(res, open("results/explore_train_cv.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
