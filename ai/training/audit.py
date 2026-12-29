"""Compare stored predictions on one excerpt; never treat nearby frames as a test set."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from ai.training.compare import matched
from ai.training.pilot import CUT, DATA, DEMO, SIDES, START, source, tracks, xyxy


def predictions(path):
    by_frame = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            detections = by_frame.setdefault(int(row["frame"]), [])
            if row["detection"]:
                detections.append([float(row[k]) for k in ("x1", "y1", "x2", "y2")])
    if set(by_frame) != set(range(638)):
        raise ValueError("Expected the full 638-frame excerpt")
    return by_frame


def audit(folder):
    baseline = source(DEMO).parent / "pose"
    pilot = folder / "demo"
    with (DATA / "manifest.csv").open() as f:
        train = {int(r["frame"]) for r in csv.DictReader(f)}
    boxes = tracks()
    counts = {}
    with (folder / "frames.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "frame",
                "bfmd_frame",
                "group",
                "model",
                "far_match",
                "near_match",
                "unmatched",
            ]
        )
        for name, path in [("original", baseline), ("distilled", pilot)]:
            outputs = predictions(path / "coordinates.csv")
            for i in range(CUT, 638):
                group = "train" if i in train else "same_rally"
                truth = [xyxy(boxes[side][i], 1280, 720) for side in SIDES]
                hits = matched(truth, np.asarray(outputs[i]))
                extra = len(outputs[i]) - len(hits)
                writer.writerow(
                    [i, i + START, group, name, int(0 in hits), int(1 in hits), extra]
                )
                record = counts.setdefault(
                    name + "_" + group,
                    {"frames": 0, "far": 0, "near": 0, "both": 0, "unmatched": 0},
                )
                record["frames"] += 1
                record["far"] += int(0 in hits)
                record["near"] += int(1 in hits)
                record["both"] += int(len(hits) == 2)
                record["unmatched"] += extra
    with (DATA / "tracks_bfmd.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["frame", "bfmd_frame", "side", "x1", "y1", "x2", "y2"])
        for i in range(CUT, 638):
            for side in SIDES:
                writer.writerow(
                    [i, i + START, side, *xyxy(boxes[side][i], 1280, 720).round(3)]
                )
    (folder / "audit.json").write_text(json.dumps(counts, indent=2))
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    audit(parser.parse_args().folder)
