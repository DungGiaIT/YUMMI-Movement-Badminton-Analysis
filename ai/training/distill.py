"""Experimental coordinate-only teacher distillation, without COCO visibility targets."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F
from ultralytics import YOLO
from ultralytics.cfg import get_cfg
from ultralytics.utils.loss import v8DetectionLoss

from ai.training.head import batch
from ai.training.pilot import DATA, SIDES


def targets(stems, lookup, device):
    out = []
    for stem in stems:
        for side in SIDES:
            entry = lookup[stem, side]
            points = entry["keypoints"]
            if points is None:
                out.append(np.zeros((17, 3)))
                continue
            p = np.array(points, dtype=float)
            if (
                p.shape != (17, 3)
                or not np.isfinite(p).all()
                or not ((p[:, 2] >= 0) & (p[:, 2] <= 1)).all()
            ):
                raise ValueError(stem)
            x, y, r, b = entry["bbox"]
            inside = (p[:, 0] >= x) & (p[:, 0] <= r) & (p[:, 1] >= y) & (p[:, 1] <= b)
            p[:, 2] *= inside
            p[:, :2] = p[:, :2] * 0.5 + [0, 12]
            out.append(p)
    return torch.tensor(np.stack(out), device=device, dtype=torch.float32).reshape(
        len(stems), 2, 17, 3
    )


def coordinate_loss(predictions, labels, criterion, teacher):
    # Use the detector's positive anchors only. Teacher scores weight regression,
    # but never populate a visibility channel or a supervised evaluation set.
    with torch.no_grad():
        (fg, indices, _, anchors, strides), _, _ = (
            criterion.get_assigned_targets_and_loss(predictions, labels)
        )
        bi, ai = torch.where(fg)
        goal = teacher[bi, indices[bi, ai]]
    raw = predictions["kpts"].transpose(1, 2)[bi, ai].reshape(-1, 17, 3)
    xy = (raw[:, :, :2] * 2 + anchors[ai, None, :] - 0.5) * strides[ai, None, :]
    weights = goal[:, :, 2].square()
    delta = F.smooth_l1_loss(xy, goal[:, :, :2], reduction="none", beta=3).mean(dim=-1)
    return (delta * weights).sum() / weights.sum().clamp_min(1)


def fit(folder, device):
    out = folder / "distilled.pt"
    if out.exists():
        raise FileExistsError(out)
    with (DATA / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 100 or any(r["split"] != "train" for r in rows):
        raise ValueError("Unexpected split")
    lookup = {
        (r["stem"], r["side"]): r
        for r in json.loads((DATA / "proposals/singles.json").read_text())
    }
    torch.manual_seed(42)
    torch.set_num_threads(4)
    model = YOLO(str(folder / "pilot.pt"))
    net = model.model.to(device).eval()
    args = net.args
    net.args = get_cfg()
    criterion = v8DetectionLoss(net)
    net.args = args
    net.requires_grad_(False)
    pose = net.model[-1].cv4
    pose.requires_grad_(True)
    opt = torch.optim.Adam(pose.parameters(), lr=0.00005)
    rng = np.random.default_rng(42)
    history = []
    for epoch in range(2):
        order = rng.permutation([r["stem"] for r in rows])
        losses = []
        for j in range(0, 100, 4):
            stems = order[j : j + 4]
            images, labels = batch(stems, device)
            goal = targets(stems, lookup, device)
            opt.zero_grad(set_to_none=True)
            _, pred = net(images)
            loss = coordinate_loss(pred, labels, criterion, goal)
            if not torch.isfinite(loss):
                raise ValueError("Non-finite loss")
            loss.backward()
            opt.step()
            losses.append(loss.item())
        history.append(float(np.mean(losses)))
        print(epoch + 1, history[-1], flush=True)
    model.save(str(out))
    (folder / "distill.json").write_text(
        json.dumps(
            {
                "teacher": "yolo11s-pose crops",
                "source": "pilot.pt",
                "split": "train",
                "seed": 42,
                "epochs": 2,
                "device": device,
                "batch": 4,
                "lr": 0.00005,
                "branch": "cv4",
                "loss": history,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    fit(args.folder, args.device)
