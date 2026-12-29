import math
from dataclasses import dataclass
from pathlib import Path

import av


@dataclass(frozen=True)
class Metadata:
    width: int
    height: int
    fps: float
    duration_s: float
    codec: str


def inspect_video(path: Path) -> Metadata:
    """Read container metadata and verify the first decoded frame."""
    try:
        with av.open(str(path), options={"protocol_whitelist": "file"}) as container:
            if not {"mov", "matroska", "avi"}.intersection(
                container.format.name.split(",")
            ):
                raise ValueError("Unsupported container")
            stream = container.streams.video[0]
            fps = float(stream.average_rate or 0)
            duration = (
                float(stream.duration * stream.time_base)
                if stream.duration
                else (container.duration or 0) / av.time_base
            )
            w, h = stream.codec_context.width, stream.codec_context.height
            if min(w, h) < 360 or max(w, h) > 4096 or w * h > 4096 * 2160:
                raise ValueError("Expected 360p to 4K video")
            if not 10 <= fps <= 120:
                raise ValueError("Expected 10 to 120 FPS")
            if not math.isfinite(duration) or not 0.5 <= duration <= 7200:
                raise ValueError("Expected 0.5 seconds to 2 hours")
            frame = next(container.decode(stream))
            if frame.rotation:
                raise ValueError("Normalize video rotation before upload")
            return Metadata(w, h, fps, duration, stream.codec_context.name)
    except (
        av.FFmpegError,
        IndexError,
        StopIteration,
        OSError,
        ZeroDivisionError,
    ) as exc:
        raise ValueError("Cannot decode video") from exc
