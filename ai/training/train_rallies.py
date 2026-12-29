"""BFMD activity classification. Split by match, tune only on validation."""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_fscore_support

from ai.rally_segmentation.forest import design, intervals
from ai.training.fetch_events import ROOT
from ai.training.train_events import SPLITS


def data(i):
    meta = json.loads(Path(f"results/kit28/data/{i:02}_meta.json").read_bytes())
    if isinstance(meta, list):
        meta = meta[0]
    raw = json.loads((ROOT / f"{i:02}_shuttle.json").read_bytes())
    if meta["match_name"] not in raw["data"]["video"]:
        raise ValueError("Unaligned match")
    raw = raw["predictions"][0]["result"][0]["value"]["sequence"]
    spans = [
        (r["start"] / 30, (r["end"] + 1) / 30)
        for g in meta["games"].values()
        for r in g["rallies"]
    ]
    pts = np.full(
        (max(max(v["frame"] for v in raw) + 1, round(spans[-1][1] * 30)), 2), np.nan
    )
    for v in raw:
        if v["enabled"]:
            pts[v["frame"]] = [
                (v[k] + v[w] / 2) / 100 for k, w in (("x", "width"), ("y", "height"))
            ]
    grid, x = design(np.arange(len(pts)) / 30, pts)
    y = np.zeros(len(grid), bool)
    for a, b in spans:
        y[(grid >= a) & (grid < b)] = True
    return grid, x, y, spans


def evaluate(rows, threshold):
    matched = predicted = truth = 0
    labels = []
    decisions = []
    for grid, probs, y, spans in rows:
        proposed = intervals(grid, probs, threshold, grid[-1] + 0.1)
        predicted += len(proposed)
        truth += len(spans)
        used = set()
        for a, b in proposed:
            best, idx = max(
                ((min(b, d) - max(a, c)) / (max(b, d) - min(a, c)), i)
                for i, (c, d) in enumerate(spans)
            )
            if best >= 0.5 and idx not in used:
                matched += 1
                used.add(idx)
        decisions.extend(probs >= threshold)
        labels.extend(y)
    p, r, f, _ = precision_recall_fscore_support(
        labels, decisions, average="binary", zero_division=0
    )
    return {
        "intervals": truth,
        "proposed": predicted,
        "matched": matched,
        "precision": matched / max(predicted, 1),
        "recall": matched / truth,
        "f1": 2 * matched / (truth + predicted),
        "activity_10hz": [p, r, f],
    }


def train():
    tr = [data(i) for i in SPLITS["train"]]
    clf = RandomForestClassifier(
        n_estimators=64,
        max_depth=13,
        min_samples_leaf=8,
        random_state=42,
        n_jobs=4,
        class_weight="balanced",
    )
    clf.fit(np.vstack([r[1] for r in tr]), np.concatenate([r[2] for r in tr]))

    def run(split):
        return [
            (g, clf.predict_proba(x)[:, 1], y, spans)
            for g, x, y, spans in map(data, SPLITS[split])
        ]

    val = run("val")
    cutoff = max(
        [0.25, 0.35, 0.45, 0.55, 0.65, 0.75], key=lambda c: evaluate(val, c)["f1"]
    )
    report = {
        "splits": SPLITS,
        "threshold": cutoff,
        "validation": evaluate(val, cutoff),
        "test": evaluate(run("test"), cutoff),
    }
    print(report)
    joblib.dump((clf, cutoff), "models/rally_bfmd.joblib", compress=3)
    Path("models/rally_bfmd.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    train()
