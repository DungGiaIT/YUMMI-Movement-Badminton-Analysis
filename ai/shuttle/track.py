import argparse
import csv
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import av
import cv2
import numpy as np
import torch

from ai.shuttle.network import TrackNet


def resize(frame):
    return cv2.resize(
        frame.to_ndarray(format="rgb24"), (512, 288), interpolation=cv2.INTER_AREA
    )


def background(path):
    with av.open(str(path), options={"protocol_whitelist": "file"}) as src:
        stream = src.streams.video[0]
        frames = []
        for second in np.linspace(
            0, min(90, (src.duration or 1000000) / av.time_base) * 0.98, 21
        ):
            try:
                src.seek(int(second * av.time_base), backward=True)
                frames.append(resize(next(src.decode(stream))))
            except (av.FFmpegError, StopIteration):
                break
    if not frames:
        raise ValueError("No readable frames")
    return np.median(frames, axis=0).astype(np.uint8)


def location(heat, width, height):
    _, score, _, (x, y) = cv2.minMaxLoc(heat)
    if score < 0.5:
        return "", "", round(score, 4)
    # Refine the strongest peak locally, without merging distant alternatives.
    left, top = max(0, x - 4), max(0, y - 4)
    region = heat[top : y + 5, left : x + 5]
    v, u = np.where(region >= 0.5)
    return (
        round(float((left + u.mean() + 0.5) * width / 512), 2),
        round(float((top + v.mean() + 0.5) * height / 288), 2),
        round(score, 4),
    )


@torch.inference_mode()
def track(path, output, device="cpu", progress=None):
    if device.isdigit():
        device = "cuda:" + device
    if device == "cpu":
        torch.set_num_threads(min(6, torch.get_num_threads()))
    net = TrackNet(27, 8)
    net.load_state_dict(
        torch.load("models/tracknetv3.pt", map_location="cpu", weights_only=True)
    )
    net = net.eval().to(device, memory_format=torch.channels_last)
    bg = background(path)
    output.parent.mkdir(exist_ok=True, parents=True)
    tmp = NamedTemporaryFile(dir=output.parent, mode="w", newline="", delete=False)  # noqa: SIM115 - closed before atomic replace on Windows
    try:
        with tmp, av.open(str(path), options={"protocol_whitelist": "file"}) as src:
            s = src.streams.video[0]
            writer = csv.writer(tmp)
            writer.writerow(["frame", "time_s", "x", "y", "score"])
            batch = []

            def flush():
                images = (
                    [bg] + [r[2] for r in batch] + [batch[-1][2]] * (8 - len(batch))
                )
                tensor = (
                    torch.from_numpy(np.concatenate(images, axis=-1))
                    .permute(2, 0, 1)
                    .unsqueeze(0)
                    .to(device, dtype=torch.float32)
                    / 255
                )
                heat = net(tensor)[0].cpu().numpy()
                for (idx, stamp, _), mask in zip(batch, heat, strict=False):
                    writer.writerow(
                        [
                            idx,
                            round(stamp, 6),
                            *location(
                                mask, s.codec_context.width, s.codec_context.height
                            ),
                        ]
                    )
                if progress:
                    progress(batch[-1][0] + 1)
                batch.clear()

            for i, frame in enumerate(src.decode(s)):
                if i == 0:
                    start = frame.time
                batch.append((i, frame.time - start, resize(frame)))
                if len(batch) == 8:
                    flush()
            if batch:
                flush()
        os.replace(tmp.name, output)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--device", default="cpu")
    args = p.parse_args()
    track(args.video, args.output, args.device)
