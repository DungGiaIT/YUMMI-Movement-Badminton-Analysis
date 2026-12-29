"""Same-rally diagnostic on BFMD boxes. Overlap is a proxy, not an occlusion label."""

import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from ai.smoothing.path import smooth
from ai.training.pilot import CUT, DATA, tracks, xyxy
from experiments.check_demo import iou

OUT = Path("results/assessment")
SIDES = ("near", "far")


def compare(path, truth, train):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 638
    groups = {
        name: [0, 0, 0, 0]
        for name in (
            "near",
            "far",
            "overlap_near",
            "overlap_far",
            "fast",
            "unseen_frames",
        )
    }
    matched_ids = {}
    last = {}
    switches = 0
    predictions = 0
    for i in range(CUT, len(rows)):
        r = rows[i]
        refs = [truth[s][i] for s in SIDES]
        overlap = iou(*refs) > 0
        for j, side in enumerate(SIDES):
            tags = [side]
            if overlap:
                tags.append("overlap_" + side)
            if i not in train:
                tags.append("unseen_frames")
            if i > CUT and np.linalg.norm(refs[j][:2] - truth[side][i - 1][:2]) >= 10:
                tags.append("fast")
            present = bool(r[side + "_left"])
            match = False
            identity = r[side + "_track"]
            if present:
                box = np.array(
                    [
                        float(r[side + "_" + k])
                        for k in ("left", "top", "right", "bottom")
                    ]
                )
                match = iou(box, refs[j]) >= 0.5
                predictions += 1
                if match and identity:
                    switches += int(side in last and last[side] != identity)
                    last[side] = identity
                    matched_ids.setdefault(identity, [0, 0])[j] += 1
            for tag in tags:
                g = groups[tag]
                g[0] += 1
                g[1] += int(not present)
                g[2] += int(match)
                g[3] += int(not identity)
    table = np.array(list(matched_ids.values()))
    idtp = int(table[linear_sum_assignment(-table)].sum()) if table.size else 0
    return {
        "groups": {
            k: {
                "reference": v[0],
                "missing": v[1],
                "matched": v[2],
                "missing_id": v[3],
                "missing_rate": round(v[1] / v[0], 4) if v[0] else None,
            }
            for k, v in groups.items()
        },
        "switches_across_matches": switches,
        "idf1_side_constrained": round(
            2 * idtp / (2 * (len(rows) - CUT) + predictions), 4
        ),
    }


def movement():
    with Path("results/shuttle/players.csv").open() as file:
        rows = list(csv.DictReader(file))[CUT:]
    t = np.array([float(r["time_s"]) for r in rows])
    output = {}
    for side in SIDES:
        xy = np.array(
            [
                [float(r[side + "_" + axis + "_m"] or "nan") for axis in "xy"]
                for r in rows
            ]
        )
        filtered, seen = smooth(t, xy)
        ok = seen[:-1] & seen[1:]
        output[side] = {}
        for name, p in [("raw", xy), ("savgol", filtered)]:
            d = np.linalg.norm(np.diff(p, axis=0), axis=1)
            output[side][name] = round(float(d[ok].sum()), 3)
    return output


def prepare():
    OUT.mkdir(exist_ok=True)
    raw = tracks()
    truth = {
        s: {i: np.array(xyxy(b, 1280, 720)) for i, b in raw[label].items()}
        for s, label in zip(SIDES, ("Bottom_Player", "Top_Player"), strict=True)
    }
    with (DATA / "manifest.csv").open() as f:
        train = {int(r["frame"]) for r in csv.DictReader(f)}
    assert len(train) == 100
    poses = json.loads((DATA / "proposals/singles.json").read_bytes())
    with (OUT / "pose_review.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "frame",
                "side",
                "overlap_proxy",
                "box_px",
                "keypoints_px_conf",
                "review_state",
            ]
        )
        for r in poses:
            i = r["frame"]
            side = "near" if r["side"] == "Bottom_Player" else "far"
            writer.writerow(
                [
                    i,
                    side,
                    iou(truth["near"][i], truth["far"][i]) > 0,
                    json.dumps(r["bbox"]),
                    json.dumps(r["keypoints"]),
                    "pending",
                ]
            )
    result = {"distance_common_intervals_m": movement()}
    for name, file in [
        ("baseline", Path("results/shuttle/players.csv")),
        ("pilot", OUT / "pose_pilot.csv"),
    ]:
        result[name] = compare(file, truth, train)
    (OUT / "tracking.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    prepare()
