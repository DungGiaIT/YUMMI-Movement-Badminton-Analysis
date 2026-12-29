"""Create a training-only pilot using the verified BFMD game 1 rally 1 excerpt."""

import csv
import hashlib
import json
from pathlib import Path

import av
import cv2
import numpy as np

KIT = Path("results/kit28")
DATA = Path("datasets/processed/pilot28")
DEMO = "1f784dd3ea1442b86cb619a9fddb88fa68d06713e8b59a43e10bc65f1e2c3f7d"
RECORDING = "faa66d8b50abb5dfcc0f039eb500e1a81e2d00320f6dce1bd61b8e9574c677bc"
START = 16192
CUT = 15
SIDES = ("Top_Player", "Bottom_Player")


def source(digest):
    for path in Path("storage").glob("*/original"):
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() == digest:
                return path
    raise FileNotFoundError(f"Missing authorized upload {digest}")


def bbox(row):
    x, y, w, h = (float(row[k]) / 100 for k in ("x", "y", "width", "height"))
    if not (0 <= x < x + w <= 1 and 0 <= y < y + h <= 1):
        raise ValueError("Invalid BFMD box")
    return [x + w / 2, y + h / 2, w, h]


def xyxy(box, width, height):
    x, y, w, h = box
    return np.array(
        [
            (x - w / 2) * width,
            (y - h / 2) * height,
            (x + w / 2) * width,
            (y + h / 2) * height,
        ]
    )


def tracks():
    def read(name):
        obj = json.loads((KIT / f"data/01_{name}.json").read_bytes())
        return obj[0] if isinstance(obj, list) else obj

    meta = read("meta")
    labels = read("box")
    if meta["match_name"] not in labels["data"]["video"] or meta["games"]["game1"][
        "rallies"
    ][0] != {"start": START, "end": START + 638}:
        raise ValueError("Unexpected BFMD version")
    return {
        r["value"]["labels"][0]: {
            v["frame"] - START: bbox(v)
            for v in r["value"]["sequence"]
            if v["enabled"] and START + CUT <= v["frame"] < START + 638
        }
        for r in labels["annotations"][0]["result"]
    }


def sample(digest, indices):
    with av.open(str(source(digest))) as video:
        stream = video.streams.video[0]
        if digest == DEMO and (stream.frames != 638 or stream.average_rate != 30):
            raise ValueError("Wrong video timeline")
        for i, frame in enumerate(video.decode(stream)):
            if i == 0:
                origin = frame.pts
            if i in indices:
                yield (
                    i,
                    float((frame.pts - origin) * stream.time_base),
                    frame.to_ndarray(format="bgr24"),
                )


def prepare():
    boxes = tracks()
    for name in ("images/train", "labels/train", "review"):
        (DATA / name).mkdir(exist_ok=True, parents=True)
    with (DATA / "manifest.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "stem",
                "session",
                "frame",
                "time_s",
                "bfmd_frame",
                "split",
                "source_sha256",
            ]
        )
        for i, t, im in sample(DEMO, set(np.linspace(CUT, 637, 100, dtype=int))):
            stem = f"kapal_{i:04d}"
            writer.writerow([stem, "bfmd01", i, t, i + START, "train", DEMO])
            if not cv2.imwrite(str(DATA / f"images/train/{stem}.png"), im):
                raise OSError(stem)
            lines = []
            for side in SIDES:
                b = boxes[side][i]
                lines.append("0 " + " ".join(f"{v:.8f}" for v in b))
                x, y, r, bottom = xyxy(b, 1280, 720).round().astype(int)
                cv2.rectangle(im, (x, y), (r, bottom), (0, 255, 70), 3)
            (DATA / f"labels/train/{stem}.txt").write_text("\n".join(lines) + "\n")
            if not cv2.imwrite(str(DATA / f"review/{stem}.jpg"), im):
                raise OSError(stem)


if __name__ == "__main__":
    prepare()
