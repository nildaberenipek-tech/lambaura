"""Per-patient breakdown of the final test (descriptive, computed AFTER the final test).

Same model (app/model.json), same app-default threshold, same alarm rule as src/final_test.py:
nothing is re-tuned. This only splits the final-test result by patient.

    python src/per_patient.py  ->  results/final_test_per_patient.csv, results/final_test_per_patient.md
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from final_test import group_of, load
from metrics import evaluate, seizure_table
from phone_model import score_trees


def main():
    model = json.load(open("app/model.json"))
    thr = model["thresholds"]["fa_2_per_day"]
    test, subs = load("test")
    seizures = seizure_table(subs)
    test["p"] = score_trees(model, test[model["features"]].to_numpy())
    rows = []
    for sub, g in test.groupby("sub"):
        per, s = evaluate(g, "p", thr, seizures[seizures["sub"] == sub])
        tc = per[per["sz_type"].map(group_of) == "tonic-clonic"] if len(per) else per
        rows.append({"patient": sub, "hours": round(s["hours"], 1), "false_alarms": s["n_false_alarms"],
                     "fa_per_24h": round(s["fa_per_24h"], 2), "seizures": len(per),
                     "detected": int(per["detected"].sum()) if len(per) else 0,
                     "tonic_clonic": len(tc), "tonic_clonic_detected": int(tc["detected"].sum()) if len(tc) else 0})
    df = pd.DataFrame(rows).sort_values("patient")
    df.to_csv("results/final_test_per_patient.csv", index=False)

    tc = df[df["tonic_clonic"] > 0]
    fa = df["fa_per_24h"]
    lines = ["# Final test, per patient (descriptive; same model and threshold, nothing re-tuned)", "",
             f"- Patients with a tonic-clonic seizure: {len(tc)}. Patients in whom every tonic-clonic seizure was "
             f"detected: {int((tc['tonic_clonic_detected'] == tc['tonic_clonic']).sum())}.",
             f"- False alarms per 24 h across the {len(df)} test patients: median {fa.median():.2f}, "
             f"interquartile range {fa.quantile(.25):.2f}-{fa.quantile(.75):.2f}, max {fa.max():.2f}. "
             f"Patients with no false alarm at all: {int((df['false_alarms'] == 0).sum())}. "
             f"The 3 patients with most false alarms account for {df['false_alarms'].nlargest(3).sum()} of "
             f"{df['false_alarms'].sum()} false alarms.", "",
             "| Patient | Hours | False alarms (per 24 h) | Seizures detected | Tonic-clonic detected |",
             "|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r['patient']} | {r['hours']} | {r['false_alarms']} ({r['fa_per_24h']}) | "
                     f"{r['detected']}/{r['seizures']} | " + (f"{r['tonic_clonic_detected']}/{r['tonic_clonic']}" if r['tonic_clonic'] else "-") + " |")
    open("results/final_test_per_patient.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:5]))


if __name__ == "__main__":
    main()
