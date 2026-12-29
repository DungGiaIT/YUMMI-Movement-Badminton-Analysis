import csv
import os
import tomllib
from pathlib import Path

import av
import numpy as np

from ai.homography.court import court
from ai.tracking.players import Singles


def extract(video, out, corners, progress, device):
    import torch
    from ultralytics import YOLO

    cfg = tomllib.loads(
        Path(os.getenv("POSE_CONFIG", "experiments/pose.toml")).read_text()
    )
    weights = Path(cfg["weights"])
    if not weights.is_file():
        raise FileNotFoundError(weights)
    if device == "cpu":
        torch.set_num_threads(min(5, torch.get_num_threads()))
    net = YOLO(str(weights))
    with (
        av.open(str(video), options={"protocol_whitelist": "file"}) as src,
        out.open("w", newline="") as file,
    ):
        stream = src.streams.video[0]
        width, height = stream.codec_context.width, stream.codec_context.height
        tracker = Singles(
            court(corners, width, height), width, height, float(stream.average_rate)
        )
        # Crop side spectators while keeping the full vertical reach of both players.
        u, v = np.min(corners, axis=0), np.max(corners, axis=0)
        pad = (v[0] - u[0]) * 0.28
        left = max(0, int(u[0] - pad))
        right = min(width, int(v[0] + pad))
        top = max(0, int(u[1] - (v[1] - u[1]) * 0.58))
        writer = csv.writer(file)
        fields = [
            "track",
            "x_px",
            "y_px",
            "x_m",
            "y_m",
            "source",
            "confidence",
            "left",
            "top",
            "right",
            "bottom",
        ] + [f"kp{k}_{a}" for k in range(17) for a in ("x", "y", "conf")]
        writer.writerow(
            ["frame", "time_s"]
            + [f"{side}_{key}" for side in ("near", "far") for key in fields]
        )
        for i, frame in enumerate(src.decode(stream)):
            if i == 0:
                start = frame.time
            time = frame.time - start
            im = frame.to_ndarray(format="bgr24")[top:, left:right]
            result = net.predict(
                im, imgsz=960, conf=0.12, classes=[0], device=device, verbose=False
            )[0]
            with torch.inference_mode():
                result.boxes.data[:, [0, 2]] += left
                result.boxes.data[:, [1, 3]] += top
                if len(result.boxes):
                    result.keypoints.data[:, :, 0] += left
                    result.keypoints.data[:, :, 1] += top
            chosen = tracker.step(result, time)
            row = [i, round(time, 6)]
            for side in ("near", "far"):
                if side not in chosen:
                    row.extend([""] * len(fields))
                else:
                    pixel, xy, identity, method, conf, box, points = chosen[side]
                    row.extend(
                        [identity, *pixel, *xy, method, conf, *box, *points.flatten()]
                    )
            writer.writerow(row)
            if i % 15 == 0:
                progress(i + 1)
    return str(weights)
