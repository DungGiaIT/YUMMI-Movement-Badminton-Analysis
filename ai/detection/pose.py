"""Stream YOLO11 pose detections into an annotated MP4 and a frame-indexed CSV."""

import argparse
import csv
import json
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

import av
import numpy as np

from ai.preprocessing.video import inspect_video

FIELDS = [
    "frame",
    "time_s",
    "detection",
    "confidence",
    "x1",
    "y1",
    "x2",
    "y2",
    "foot_x",
    "foot_y",
    "foot_source",
]
FIELDS += [f"kp{i}_{axis}" for i in range(17) for axis in ("x", "y", "confidence")]


def rows(result, index, time_s):
    boxes = result.boxes
    if not len(boxes):
        yield [index, time_s] + [""] * (len(FIELDS) - 2)
        return
    points = result.keypoints.data.cpu().numpy()
    for det, (box, score, pose) in enumerate(
        zip(boxes.xyxy.tolist(), boxes.conf.tolist(), points, strict=True)
    ):
        left, _, right, bottom = box
        ankles = pose[15:17]
        valid = ankles[ankles[:, 2] >= 0.5, :2]
        foot = valid.mean(axis=0) if len(valid) else ((left + right) / 2, bottom)
        yield [
            index,
            time_s,
            det,
            score,
            *box,
            *foot,
            "ankle" if len(valid) else "box",
            *pose.flatten(),
        ]


def run(video: Path, output: Path, config: dict, model=None):
    meta = inspect_video(video)
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if model is None:
        from ultralytics import YOLO

        weights = Path(config["weights"])
        if not weights.is_file():
            raise FileNotFoundError(weights)
        model = YOLO(str(weights), task="pose")
    output.parent.mkdir(parents=True, exist_ok=True)
    count = detections = 0
    with TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp)
        with (
            av.open(str(video), options={"protocol_whitelist": "file"}) as src,
            av.open(str(folder / "annotated.mp4"), "w") as dst,
            (folder / "coordinates.csv").open("w", newline="", encoding="utf8") as file,
        ):
            stream = src.streams.video[0]
            encoder = dst.add_stream("libx264", rate=stream.average_rate)
            encoder.codec_context.width, encoder.codec_context.height = (
                meta.width + meta.width % 2,
                meta.height + meta.height % 2,
            )
            encoder.codec_context.pix_fmt = "yuv420p"
            encoder.codec_context.options = {"preset": "veryfast", "crf": "21"}
            encoder.codec_context.time_base = stream.time_base
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            for i, frame in enumerate(src.decode(stream)):
                if i == 0:
                    start = frame.pts
                pts = frame.pts - start
                result = model.predict(
                    frame.to_ndarray(format="bgr24"),
                    classes=[0],
                    device=config["device"],
                    conf=config["confidence"],
                    imgsz=config["image_size"],
                    verbose=False,
                )[0]
                writer.writerows(
                    rows(result, i, round(float(pts * stream.time_base), 6))
                )
                annotated = np.ascontiguousarray(result.plot())
                out = av.VideoFrame.from_ndarray(annotated, format="bgr24")
                out.pts, out.time_base = pts, stream.time_base
                dst.mux(encoder.encode(out))
                count += 1
                detections += len(result.boxes)
                if count == config["max_frames"]:
                    break
            dst.mux(encoder.encode())
        if not count:
            raise ValueError("No decoded frames")
        summary = {"frames": count, "detections": detections, "config": config}
        (folder / "run.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
        folder.rename(output)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--config", type=Path, default=Path("experiments/pose.toml"))
    parser.add_argument("--device")
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    settings = tomllib.loads(args.config.read_text())
    if args.device:
        settings["device"] = args.device
    if args.max_frames is not None:
        if args.max_frames < 1:
            parser.error("--max-frames must be positive")
        settings["max_frames"] = args.max_frames
    print(run(args.video, args.output, settings))
