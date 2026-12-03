"""Analysis plan and code for the home bench test and the home test night, written and committed
BEFORE any of these recordings existed. The plan below is fixed; results are reported whatever they are.

The recordings come from the app's Test night mode ("Download test recording"): one row per 5 s window
with time, score, move_std and move_power_2_8hz (raw movement of the phone, m/s^2 on iPhone), the
alarm flag, and a mark number set by tapping "Mark: test starts now".

1. Bench test (two phones, one person, imitated movements; NOT real seizures)
   Phone A taped to the chest (like the training sensor), phone B on the mattress 20-30 cm from the body.
   5 min lying still, then in this fixed order:
     marks 1-5:  imitated tonic-clonic seizure: 10 s stiffening, 60 s rhythmic jerking of arms and
                 legs (2-4 per second), then 2 min lying still
     marks 6-10: ordinary movements: turn over, fix the blanket, sit up, scratch, turn over again,
                 each followed by 2 min lying still
   Windows of a trial: from its mark to 90 s after it (imitations) or 60 s after it (ordinary movements).
   Rest windows: the 5 min before mark 1, minus the first 60 s (the detector is still learning).
   Measured, for each phone:
     - detection: an alarm inside an imitation's windows; latency = first alarm time - mark time
     - false triggers: alarms inside an ordinary movement's windows
     - movement amplitude in a trial: sqrt(median move_power_2_8hz of its windows)
     - noise floor: sqrt(median move_power_2_8hz of the rest windows)
   Primary numbers:
     - "gain" = median over imitations of (bed amplitude / chest amplitude)
     - bed signal-to-noise = median over imitations of (bed amplitude / bed noise floor)
   Decision rule, fixed now: the bed phone "worked in this bench test" if it alarmed in at least 4 of
   the 5 imitations and in at most 1 of the 5 ordinary movements. Anything else is reported as
   "did not work in this bench test".

2. Test night (phone on the mattress, a normal night of sleep, no seizure)
   - false alarms: number of windows with alarm = 1; per night and per 24 h
   - hours recorded: windows * 5 s
   - phone noise floor at night: 10th percentile of move_std over the night, also in milli-g
   Compared with the app's target of at most 2 false alarms per 24 h, and with the hospital test
   (2.15 per 24 h). One night of one healthy person: an early check, not a validation.

3. Link to the simulation (results/explore_bed_sim.json): the measured gain and the bed phone's noise
   floor are placed next to the simulated rows, and the closest row is named. No threshold or model
   setting is changed because of any of these results; app/model.json stays as it is.

    python src/analyze_bed_test.py --chest A.csv --bed B.csv      # bench test
    python src/analyze_bed_test.py --night N.csv                  # test night
"""
import argparse
import json

import numpy as np
import pandas as pd

G = 9.81
IMITATIONS, ORDINARY = range(1, 6), range(6, 11)


def read(path):
    d = pd.read_csv(path)
    d["t"] = pd.to_datetime(d["time"], utc=True)
    d["mark"] = pd.to_numeric(d["mark"], errors="coerce")
    return d


def mark_times(d):
    return {int(m): t for m, t in zip(d["mark"], d["t"]) if np.isfinite(m)}


def trial(d, start, seconds):
    return d[(d["t"] >= start) & (d["t"] < start + pd.Timedelta(seconds=seconds))]


def amp(rows):
    return float(np.sqrt(rows["move_power_2_8hz"].median())) if len(rows) else np.nan


def phone_summary(d):
    marks = mark_times(d)
    first = marks.get(1)
    rest = d[(d["t"] < first) & (d["t"] >= d["t"].iloc[0] + pd.Timedelta(seconds=60))] if first is not None else d.iloc[:0]
    out = {"noise_floor": amp(rest), "imitations": [], "ordinary": []}
    for kind, ms, secs in [("imitations", IMITATIONS, 90), ("ordinary", ORDINARY, 60)]:
        for m in ms:
            if m not in marks:
                out[kind].append({"mark": m, "missing": True})
                continue
            w = trial(d, marks[m], secs)
            al = w[w["alarm"] == 1]
            out[kind].append({"mark": m, "alarm": bool(len(al)), "amplitude": amp(w), "max_score": float(w["score"].max()),
                              "latency_s": float((al["t"].iloc[0] - marks[m]).total_seconds()) if len(al) else None})
    return out


def bench(chest_csv, bed_csv):
    c, b = phone_summary(read(chest_csv)), phone_summary(read(bed_csv))
    ratios = [bi["amplitude"] / ci["amplitude"] for ci, bi in zip(c["imitations"], b["imitations"])
              if not ci.get("missing") and not bi.get("missing") and ci["amplitude"] > 0]
    snr = [bi["amplitude"] / b["noise_floor"] for bi in b["imitations"] if not bi.get("missing") and b["noise_floor"] > 0]
    hits = sum(x.get("alarm", False) for x in b["imitations"])
    false_triggers = sum(x.get("alarm", False) for x in b["ordinary"])
    return {"chest": c, "bed": b,
            "gain_bed_vs_chest": float(np.median(ratios)) if ratios else None,
            "bed_signal_to_noise": float(np.median(snr)) if snr else None,
            "bed_noise_floor_mg": b["noise_floor"] / G * 1000 if np.isfinite(b["noise_floor"]) else None,
            "bed_imitations_detected": f"{hits}/5", "chest_imitations_detected": f"{sum(x.get('alarm', False) for x in c['imitations'])}/5",
            "bed_ordinary_false_triggers": f"{false_triggers}/5",
            "verdict": "worked in this bench test" if hits >= 4 and false_triggers <= 1 else "did not work in this bench test"}


def night(csv):
    d = read(csv)
    hours = len(d) * 5 / 3600
    fa = int((d["alarm"] == 1).sum())
    floor = float(np.percentile(d["move_std"].dropna(), 10))
    return {"hours": round(hours, 2), "false_alarms": fa, "false_alarms_per_24h": round(24 * fa / hours, 2) if hours else None,
            "alarm_times": [t.isoformat() for t in d.loc[d["alarm"] == 1, "t"]],
            "noise_floor_move_std": floor, "noise_floor_mg": round(floor / G * 1000, 3)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chest"), p.add_argument("--bed"), p.add_argument("--night")
    p.add_argument("--out")
    a = p.parse_args()
    res = bench(a.chest, a.bed) if a.chest else night(a.night)
    print(json.dumps(res, indent=1, default=str))
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
