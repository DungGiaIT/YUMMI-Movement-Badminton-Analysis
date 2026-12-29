"""Optional activity detector on normalized shuttle tracks sampled at 10 Hz."""

import numpy as np
from scipy.ndimage import binary_closing, uniform_filter1d


def design(t, xy):
    grid = np.arange(0, t[-1] + 1e-6, 0.1)
    idx = np.searchsorted(t, grid).clip(0, len(t) - 1)
    left = np.maximum(0, idx - 1)
    idx = np.where(abs(t[left] - grid) < abs(t[idx] - grid), left, idx)
    pts = xy[idx].copy()
    pts[abs(t[idx] - grid) > 0.055] = np.nan
    seen = np.isfinite(pts).all(axis=1)
    step = np.linalg.norm(np.diff(pts, axis=0, prepend=pts[:1]), axis=1)
    values = np.column_stack(
        [seen, np.nan_to_num(step), np.nan_to_num(step) ** 2, step > 0.015, step > 0.1]
    )
    return grid, np.column_stack(
        [uniform_filter1d(values, n, axis=0, mode="nearest") for n in (5, 13, 29)]
    ).astype("float32")


def intervals(grid, prob, threshold, end):
    mask = np.asarray(prob) >= threshold
    mask |= binary_closing(mask, structure=np.ones(6))
    spans = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
    return [
        [round(float(grid[a]), 5), round(min(float(grid[b - 1] + 0.1), end), 5)]
        for a, b in spans
        if b - a >= 5
    ]


def predict(t, xy, model):
    import joblib

    forest, threshold = joblib.load(model)
    grid, x = design(t, xy)
    return intervals(
        grid,
        forest.predict_proba(x)[:, 1],
        threshold,
        float(t[-1] + np.median(np.diff(t))),
    )
