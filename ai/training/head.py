"""Fit only YOLO11n-Pose person scores from BFMD boxes. No keypoint supervision."""

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from ultralytics.cfg import get_cfg
from ultralytics.utils.loss import v8DetectionLoss

from ai.training.pilot import DATA


def batch(stems, device):
    images = []
    labels = []
    for i, stem in enumerate(stems):
        img = cv2.imread(str(DATA / f"images/train/{stem}.png"))
        if img is None or img.shape[:2] != (720, 1280):
            raise ValueError(stem)
        # Match 640-pixel rectangular inference (360 rows plus 12 above and below).
        img = cv2.copyMakeBorder(
            cv2.resize(img, (640, 360)),
            12,
            12,
            0,
            0,
            cv2.BORDER_CONSTANT,
            value=(114, 114, 114),
        )
        images.append(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        boxes = np.loadtxt(DATA / f"labels/train/{stem}.txt", ndmin=2)
        if (
            boxes.shape != (2, 5)
            or np.any(boxes[:, 0] != 0)
            or not np.all((boxes[:, 1:] > 0) & (boxes[:, 1:] <= 1))
        ):
            raise ValueError(stem)
        for _, x, y, w, h in boxes:
            labels.append([i, 0, x, (360 * y + 12) / 384, w, h * 360 / 384])
    targets = torch.tensor(labels, dtype=torch.float32, device=device)
    return torch.tensor(np.stack(images), device=device).permute(
        0, 3, 1, 2
    ).float() / 255, {
        "batch_idx": targets[:, 0],
        "cls": targets[:, 1:2],
        "bboxes": targets[:, 2:],
    }


def train(out, device):
    if out.exists():
        raise FileExistsError(out)
    with (DATA / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))
    stems = [r["stem"] for r in rows]
    if (
        len(set(stems)) != 100
        or len(rows) != 100
        or any(r["split"] != "train" or Path(r["stem"]).name != r["stem"] for r in rows)
    ):
        raise ValueError("Expected exactly 100 training frames")
    torch.manual_seed(42)
    torch.set_num_threads(6)
    model = YOLO("models/yolo11n-pose.pt")
    net = model.model.to(device).eval()
    args = net.args
    net.args = get_cfg()
    criterion = v8DetectionLoss(net)
    net.args = args
    net.requires_grad_(False)
    classifier = net.model[-1].cv3
    classifier.requires_grad_(True)
    # Keep all running statistics and the box and skeleton branches fixed.
    opt = torch.optim.AdamW(classifier.parameters(), lr=0.00025)
    rng = np.random.default_rng(42)
    history = []
    for epoch in range(4):
        order = rng.permutation(stems)
        losses = []
        for j in range(0, len(order), 4):
            images, labels = batch(order[j : j + 4], device)
            opt.zero_grad(set_to_none=True)
            _, predictions = net(images)
            loss = criterion(predictions, labels)[0].sum() / len(images)
            if not torch.isfinite(loss):
                raise ValueError("Non-finite loss")
            loss.backward()
            opt.step()
            losses.append(loss.item())
        history.append(float(np.mean(losses)))
        print(epoch + 1, history[-1], flush=True)
    out.mkdir(parents=True)
    model.save(str(out / "pilot.pt"))
    (out / "train.json").write_text(
        json.dumps(
            {
                "split": "train",
                "seed": 42,
                "device": device,
                "epochs": 4,
                "batch": 4,
                "lr": 0.00025,
                "branch": "cv3",
                "frames": len(stems),
                "loss": history,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    train(args.output, args.device)
