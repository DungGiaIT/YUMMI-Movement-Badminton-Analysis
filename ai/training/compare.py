"""In-sample diagnostic only. The two court players are the target classes of interest."""

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from scipy.optimize import linear_sum_assignment
from ultralytics import YOLO

from ai.training.pilot import DATA, xyxy
from ai.training.proposals import overlap


def matched(truth, pred):
    if len(pred) == 0:
        return {}
    scores = np.array([[overlap(a, b) for b in pred] for a in truth])
    rows, cols = linear_sum_assignment(-(scores + 3 * (scores >= 0.5)))
    return {
        int(i): int(j) for i, j in zip(rows, cols, strict=True) if scores[i, j] >= 0.5
    }


def compare(weights, size):
    model = YOLO(str(weights))
    with (DATA / "manifest.csv").open() as f:
        samples = list(csv.DictReader(f))
    far = near = both = extra = 0
    for row in samples:
        stem = row["stem"]
        img = cv2.imread(str(DATA / f"images/train/{stem}.png"))
        truth = [
            xyxy(label[1:], 1280, 720)
            for label in np.loadtxt(DATA / f"labels/train/{stem}.txt")
        ]
        pred = (
            model.predict(
                img, device="cpu", classes=[0], conf=0.35, imgsz=size, verbose=False
            )[0]
            .boxes.xyxy.cpu()
            .numpy()
        )
        hits = matched(truth, pred)
        far += int(0 in hits)
        near += int(1 in hits)
        both += int(len(hits) == 2)
        extra += len(pred) - len(hits)
    return {
        "model": str(weights),
        "imgsz": size,
        "frames": len(samples),
        "far": far,
        "near": near,
        "both": both,
        "unmatched_predictions": extra,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    torch.set_num_threads(4)
    result = {"split": "train", "confidence": 0.35, "iou": 0.5, "runs": []}
    for model, size in [
        ("models/yolo11n-pose.pt", 640),
        (folder / "pilot.pt", 640),
        ("models/yolo11n-pose.pt", 960),
        ("models/yolo11n-pose.pt", 1280),
    ]:
        run = compare(model, size)
        print(run, flush=True)
        result["runs"].append(run)
        (folder / "comparison.json").write_text(json.dumps(result, indent=2))
