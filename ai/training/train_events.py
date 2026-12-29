"""Match-disjoint training of shuttle hit and floor-contact proposals."""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

from ai.shuttle.events import TYPES, features, peaks
from ai.training.fetch_events import ROOT

SPLITS = {"train": [2, 3, 4, 5, 6, 7], "val": [8, 9], "test": [1, 10, 11, 12]}
TOLERANCE = 3


def read(index):
    def load(name):
        return json.loads((ROOT / f"{index:02d}_{name}.json").read_bytes())

    raw = load("shuttle")["predictions"][0]["result"][0]["value"]["sequence"]
    labels = [r["value"] for r in load("shots")["annotations"][0]["result"]]
    refs = {
        name: sorted(
            {
                int(r["ranges"][0]["start"])
                for r in labels
                if name in r["timelinelabels"]
            }
        )
        for name in TYPES
    }
    points = np.full((max(s["frame"] for s in raw) + 1, 2), np.nan)
    for s in raw:
        if s["enabled"]:
            points[s["frame"]] = [
                (s[k] + s[wh] / 2) / 100 for k, wh in (("x", "width"), ("y", "height"))
            ]
    f, x = features(points)
    return f, x, refs


def score(events, ref):
    # Sorted one-to-one matching under a fixed frame tolerance.
    offsets = []
    i = 0
    for k, _ in events:
        while i < len(ref) and ref[i] < k - TOLERANCE:
            i += 1
        if i < len(ref) and abs(ref[i] - k) <= TOLERANCE:
            offsets.append(abs(ref[i] - k))
            i += 1
    return np.array([len(offsets), len(events), len(ref), sum(offsets)])


def evaluate(records, j, threshold):
    counts = sum(
        score(peaks(p[:, j], threshold, 6 if j == 1 else 18), refs[TYPES[j - 1]])
        for p, refs in records
    )
    tp, pred, total, error = map(int, counts)
    return {
        "tp": tp,
        "pred": pred,
        "ref": total,
        "f1": 2 * tp / max(1, pred + total),
        "mae_s_matched": error / (30 * tp) if tp else None,
    }


def train():
    xs, ys = [], []
    for index in SPLITS["train"]:
        f, x, refs = read(index)
        y = np.zeros(len(f), dtype=int)
        for j, name in enumerate(TYPES, 1):
            y[np.isin(f, [t + d for t in refs[name] for d in (-1, 0, 1)])] = j
        xs.append(x)
        ys.append(y)
    model = ExtraTreesClassifier(
        n_estimators=60,
        min_samples_leaf=4,
        max_depth=18,
        n_jobs=4,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(np.vstack(xs), np.concatenate(ys))
    model.n_jobs = 2

    def predict(split):
        for i in SPLITS[split]:
            f, x, refs = read(i)
            prob = np.zeros((int(max(f)) + 1, 3))
            prob[f] = model.predict_proba(x)
            yield prob, refs

    val = list(predict("val"))
    cutoffs = {
        name: max(
            [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6],
            key=lambda t: evaluate(val, j, t)["f1"],
        )
        for j, name in enumerate(TYPES, 1)
    }
    test = list(predict("test"))
    settings = {
        "cutoffs": cutoffs,
        "splits": SPLITS,
        "tolerance_frames": TOLERANCE,
        "test": {
            name: evaluate(test, j, cutoffs[name]) for j, name in enumerate(TYPES, 1)
        },
    }
    print(settings)
    joblib.dump(model, "models/events.joblib", compress=3)
    Path("models/events.json").write_text(json.dumps(settings, indent=2))


if __name__ == "__main__":
    train()
