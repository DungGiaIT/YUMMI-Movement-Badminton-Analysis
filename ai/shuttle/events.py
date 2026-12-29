"""Local shuttle trajectory features. Events are proposals, never proof of a miss."""

from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

TYPES = ("hit", "bounce")


def features(points):
    """Input is a 30 Hz normalized image track with NaN gaps."""
    frames = np.flatnonzero(np.isfinite(points).all(axis=1))
    center = points[frames]
    cols = [center]
    for lag in (1, 2, 4, 7, 12, 20, 32):
        directions = []
        for sign in (-1, 1):
            index = frames + lag * sign
            indexed = points[np.clip(index, 0, len(points) - 1)]
            valid = (
                (index >= 0) & (index < len(points)) & np.isfinite(indexed).all(axis=1)
            )
            delta = np.where(valid[:, None], indexed - center, 0)
            cols.extend([valid[:, None], delta, np.linalg.norm(delta, axis=1)[:, None]])
            directions.append(delta)
        cols.append(directions[0] + directions[1])
    return frames, np.column_stack(cols).astype(np.float32)


def peaks(prob, cutoff, distance):
    smoothed = gaussian_filter1d(prob, 1.25)
    indices = find_peaks(np.r_[0, smoothed, 0], height=cutoff, distance=distance)[0] - 1
    return [(int(i), round(float(smoothed[i]), 4)) for i in indices]


def detect_events(time, xy, folder=Path("models")):
    import json

    import joblib

    # The classifier is produced locally by train_events, never from uploaded files.
    clf = joblib.load(folder / "events.joblib")
    settings = json.loads((folder / "events.json").read_text())
    grid = np.arange(0, time[-1] + 0.001, 1 / 30)
    idx = np.searchsorted(time, grid).clip(0, len(time) - 1)
    left = np.maximum(0, idx - 1)
    idx = np.where(abs(time[left] - grid) < abs(time[idx] - grid), left, idx)
    pts = xy[idx].copy()
    pts[np.abs(time[idx] - grid) > 0.055] = np.nan
    frames, X = features(pts)
    if not len(frames):
        return []
    prob = np.zeros((len(grid), 3))
    for i in range(0, len(frames), 5000):
        prob[frames[i : i + 5000]] = clf.predict_proba(X[i : i + 5000])
    events = []
    for j, label in enumerate(TYPES, 1):
        for k, score in peaks(
            prob[:, j], settings["cutoffs"][label], 6 if j == 1 else 18
        ):
            # Attach a proposal only to a visible sample within two 30Hz frames.
            window = np.arange(max(0, k - 2), min(len(grid), k + 3))
            p = window[prob[window, j].argmax()]
            if prob[p, j] > 0:
                events.append({"kind": label, "frame": int(idx[p]), "score": score})
    # For short clips a recording can stop before the full post-impact window.
    # Flag a weaker candidate only after a visible descending, decelerating flight.
    if not any(
        e["kind"] == "bounce" and time[-1] - time[e["frame"]] < 1.3 for e in events
    ):
        for k in range(max(5, len(grid) - 35), len(grid) - 3):
            if prob[k, 2] < 0.4 or not np.isfinite(pts[[k - 4, k, k + 3]]).all():
                continue
            down = pts[k, 1] - pts[k - 4, 1]
            after = pts[k + 3, 1] - pts[k, 1]
            if (
                down > 0.04
                and abs(after) < 0.42 * down
                and np.max(prob[k + 1 :, 1]) < 0.5
            ):
                events.append(
                    {
                        "kind": "bounce",
                        "frame": int(idx[k]),
                        "score": round(float(prob[k, 2]), 4),
                        "fallback": True,
                    }
                )
                break
    return sorted(events, key=lambda r: r["frame"])
