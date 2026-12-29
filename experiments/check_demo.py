"""Compare the local single rally with aligned BFMD annotations. Descriptive only."""

import csv
import itertools
import json
from pathlib import Path

import numpy as np

from ai.homography.court import HALF, court, project
from ai.training.fetch_events import ROOT as BFMD
from ai.training.pilot import CUT, START, tracks, xyxy
from ai.training.train_events import read, score

ROOT = Path("results/shuttle")


def iou(a, b):
    left, top = np.maximum(a[:2], b[:2])
    right, bottom = np.minimum(a[2:], b[2:])
    area = max(0, right - left) * max(0, bottom - top)
    return area / (np.prod(a[2:] - a[:2]) + np.prod(b[2:] - b[:2]) - area)


def check():
    annotations = tracks()
    with (ROOT / "players.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 638
    report = json.loads((ROOT / "report.json").read_bytes())
    _, _, refs = read(1)
    net = json.loads((BFMD / "01_court.json").read_bytes())["net"]
    bases = np.array([net["left_base"], net["right_base"]])
    matrix = court(report["config"]["corners"], 1280, 720)
    positions = project(matrix, bases)
    result = {
        "net_base_y_error_m": abs(positions[:, 1] - HALF).round(3).tolist(),
        "roundtrip_max_px": float(
            np.max(abs(project(np.linalg.inv(matrix), positions) - bases))
        ),
    }
    for name, ref in refs.items():
        ref = [t - START for t in ref if START + CUT <= t < START + 638]
        pred = [
            (e["frame"], e["score"])
            for e in report["events"]
            if e["kind"] == name and e["frame"] >= CUT
        ]
        tp, num, total, _ = score(pred, ref)
        result[name] = {
            "matched": int(tp),
            "proposed": int(num),
            "labels": int(total),
            "last_label": ref[-1],
            "last_proposal": pred[-1][0] if pred else None,
        }
    for side, label in [("near", "Bottom_Player"), ("far", "Top_Player")]:
        matched = 0
        ids = []
        for i, box in sorted(annotations[label].items()):
            r = rows[i]
            if not r[side + "_left"]:
                continue
            b = np.array(
                [float(r[side + "_" + k]) for k in ["left", "top", "right", "bottom"]]
            )
            if iou(b, np.array(xyxy(box, 1280, 720))) >= 0.5:
                matched += 1
                if r[side + "_track"]:
                    ids.append(r[side + "_track"])
        result[side] = {
            "matched": matched,
            "labels": len(annotations[label]),
            "matched_id_changes": sum(a != b for a, b in itertools.pairwise(ids)),
        }
    print(result)
    (ROOT / "alignment.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    check()
