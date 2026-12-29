"""Draw measured points, short flight trails and unconfirmed floor candidates."""

import csv
from bisect import bisect_left, bisect_right
from collections import deque

import av
import cv2


def markers(report, times):
    """Prefer reviewed contacts over nearby proposals, even inside tracking gaps."""
    labels = {}
    confirmed = sorted(report.get("landings", []), key=lambda m: m["time"])
    stamps = [m["time"] for m in confirmed]
    for e in report["events"]:
        if e["kind"] != "bounce":
            continue
        i = e["frame"]
        pos = bisect_left(stamps, times[i] - 0.35)
        if pos == len(stamps) or stamps[pos] > times[i] + 0.35:
            labels[i] = (e["pixel"], "Check floor contact", (70, 70, 255))
    for m in confirmed:
        at = bisect_left(times, m["time"])
        idx = min(
            range(max(0, at - 1), min(len(times), at + 1)),
            key=lambda i: abs(times[i] - m["time"]),
        )
        x, y = m["projected_m"]
        text = f"Floor ({x:.2f}, {y:.2f}) m"
        if m["gap_m"] is not None:
            text += f"   Foot gap ~{m['gap_m']:.2f} m"
        labels[idx] = (m["pixel"], text, (100, 255, 140))
    return labels


def render(video, folder, report, progress):
    with (folder / "shuttle.csv").open() as file:
        events = markers(report, [float(row["time_s"]) for row in csv.DictReader(file)])
    with (
        av.open(str(video), options={"protocol_whitelist": "file"}) as src,
        av.open(str(folder / "tracked.mp4"), "w") as dst,
        (folder / "players.csv").open() as a,
        (folder / "shuttle.csv").open() as b,
    ):
        stream = src.streams.video[0]
        enc = dst.add_stream("libx264", rate=stream.average_rate)
        c = enc.codec_context
        c.width = stream.codec_context.width + (stream.codec_context.width % 2)
        c.height = stream.codec_context.height + (stream.codec_context.height % 2)
        c.time_base = stream.time_base
        c.options = {"preset": "veryfast", "crf": "20"}
        c.pix_fmt = "yuv420p"
        trail = deque(maxlen=16)
        marker = None
        for i, (frame, players, ball) in enumerate(
            zip(src.decode(stream), csv.DictReader(a), csv.DictReader(b), strict=True)
        ):
            if i == 0:
                start = frame.pts
            im = frame.to_ndarray(format="bgr24")
            stamp = float(ball["time_s"])
            swapped = bisect_right(report["config"]["switches"], stamp) % 2
            for s, label in zip(
                ("near", "far"), "BA" if swapped else "AB", strict=True
            ):
                color = (255, 110, 20) if label == "A" else (10, 110, 255)
                if not players[s + "_x_px"]:
                    continue
                x, y, r, d = [
                    int(float(players[s + "_" + k]))
                    for k in ("left", "top", "right", "bottom")
                ]
                cv2.rectangle(im, (x, y), (r, d), color, 3)
                left = max(0, min(c.width - 42, (x + r) // 2 - 21))
                top = max(0, y - 36)
                cv2.rectangle(im, (left, top), (left + 42, top + 35), color, -1)
                cv2.putText(
                    im,
                    label,
                    (left + 11, top + 27),
                    0,
                    0.95,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.circle(
                    im,
                    tuple(int(float(players[s + "_" + k])) for k in ("x_px", "y_px")),
                    5,
                    color,
                    -1,
                )
                for p, q in [
                    (5, 6),
                    (5, 7),
                    (7, 9),
                    (6, 8),
                    (8, 10),
                    (5, 11),
                    (6, 12),
                    (11, 12),
                    (11, 13),
                    (13, 15),
                    (12, 14),
                    (14, 16),
                ]:
                    labels = [f"{s}_kp{k}_" for k in (p, q)]
                    if all(float(players[k + "conf"]) >= 0.5 for k in labels):
                        cv2.line(
                            im,
                            *[
                                tuple(
                                    int(float(players[k + axis])) for axis in ("x", "y")
                                )
                                for k in labels
                            ],
                            color,
                            2,
                            cv2.LINE_AA,
                        )
            if ball["x"]:
                point = tuple(int(float(ball[k])) for k in ("x", "y"))
                trail.append((stamp, point))
                for when, pt in trail:
                    if stamp - when < 0.32:
                        cv2.circle(im, pt, 3, (0, 185, 255), -1)
                cv2.circle(im, point, 10, (5, 255, 255), 2, cv2.LINE_AA)
            else:
                trail.clear()
            if i in events:
                coords, label, ink = events[i]
                marker = (stamp, tuple(round(v) for v in coords))
            if marker and stamp - marker[0] < 0.85:
                cv2.drawMarker(im, marker[1], ink, cv2.MARKER_TILTED_CROSS, 32, 3)
                scale = min(0.8, im.shape[1] / max(1, 20 * len(label)))
                cv2.rectangle(
                    im,
                    (0, im.shape[0] - 43),
                    (im.shape[1], im.shape[0]),
                    (32, 18, 10),
                    -1,
                )
                cv2.putText(
                    im,
                    label,
                    (10, im.shape[0] - 13),
                    0,
                    scale,
                    ink,
                    2,
                    cv2.LINE_AA,
                )
            output = av.VideoFrame.from_ndarray(im, format="bgr24")
            output.pts, output.time_base = frame.pts - start, stream.time_base
            dst.mux(enc.encode(output))
            if i % 30 == 0:
                progress(i + 1)
        dst.mux(enc.encode())
