"""Propose keypoints for review. Do not turn neural scores into COCO visibility."""

import csv
import json

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from ai.training.pilot import DATA, RECORDING, SIDES, sample, xyxy

EDGES = [
    (0, 1),
    (0, 2),
    (1, 3),
    (2, 4),
    (5, 6),
    (5, 7),
    (6, 8),
    (7, 9),
    (8, 10),
    (5, 11),
    (6, 12),
    (11, 12),
    (11, 13),
    (12, 14),
    (13, 15),
    (14, 16),
]


def overlap(a, b):
    inter = np.prod(np.maximum(0, np.minimum(a[2:], b[2:]) - np.maximum(a[:2], b[:2])))
    union = np.prod(a[2:] - a[:2]) + np.prod(b[2:] - b[:2]) - inter
    return float(inter / union) if union > 0 else 0.0


def detect(net, image, offset, size):
    result = net.predict(
        image, imgsz=size, conf=0.12, classes=[0], verbose=False, device="cpu"
    )[0]
    for k, b in enumerate(result.boxes.xyxy.cpu().numpy()):
        pts = result.keypoints.data[k].cpu().numpy().copy()
        pts[:, :2] += offset
        yield b + np.tile(offset, 2), pts


def draw(im, box, pts):
    x, y, r, b = np.rint(box).astype(int)
    cv2.rectangle(im, (x, y), (r, b), (45, 240, 180), 2)
    if pts is None:
        return
    for a, z in EDGES:
        if min(pts[a, 2], pts[z, 2]) > 0.35:
            cv2.line(
                im,
                tuple(pts[a, :2].astype(int)),
                tuple(pts[z, :2].astype(int)),
                (255, 180, 0),
                2,
            )
    for u, v, score in pts:
        if score > 0.35:
            cv2.circle(im, (int(u), int(v)), 3, (0, 240, 255), -1)


def propose():
    torch.set_num_threads(4)
    net = YOLO("models/yolo11s-pose.pt")
    output = DATA / "proposals"
    output.mkdir(exist_ok=True)
    with (DATA / "manifest.csv").open() as f:
        frames = list(csv.DictReader(f))
    records = []
    for row in frames:
        stem = row["stem"]
        im = cv2.imread(str(DATA / f"images/train/{stem}.png"))
        preview = im.copy()
        for side, label in zip(
            SIDES, np.loadtxt(DATA / f"labels/train/{stem}.txt"), strict=True
        ):
            box = xyxy(label[1:], 1280, 720)
            pad = max(box[2:] - box[:2]) * 0.35
            x, y = np.maximum(0, box[:2] - pad).astype(int)
            r, b = (box[2:] + pad).astype(int)
            options = list(detect(net, im[y:b, x:r], (x, y), 320))
            pts = None
            if options:
                choice, points = max(options, key=lambda p: overlap(box, p[0]))
                if overlap(choice, box) >= 0.4:
                    pts = points
            draw(preview, box, pts)
            records.append(
                {
                    "stem": stem,
                    "frame": int(row["frame"]),
                    "side": side,
                    "bbox": box.tolist(),
                    "bbox_source": "BFMD",
                    "keypoints": pts.tolist() if pts is not None else None,
                }
            )
        cv2.imwrite(str(output / f"{stem}.jpg"), preview)
    (output / "singles.json").write_text(json.dumps(records))
    other = []
    for i, t, im in sample(RECORDING, set(np.linspace(0, 1214, 30, dtype=int))):
        stem = f"recording_{i:04d}"
        cv2.imwrite(str(output / f"{stem}.png"), im)
        for box, pts in list(detect(net, im, (0, 0), 960)):
            draw(im, box, pts)
            other.append(
                {
                    "stem": stem,
                    "frame": i,
                    "time_s": t,
                    "bbox": box.tolist(),
                    "bbox_source": "prediction",
                    "keypoints": pts.tolist(),
                }
            )
        cv2.imwrite(str(output / f"{stem}.jpg"), im)
    (output / "other.json").write_text(json.dumps(other))
    print(
        "Singles poses:",
        sum(r["keypoints"] is not None for r in records),
        "other detections:",
        len(other),
    )


if __name__ == "__main__":
    propose()
