import numpy as np
from scipy.signal import savgol_filter


def smooth(time, raw, max_gap=0.20):
    points = raw.astype(float).copy()
    observed = np.isfinite(points).all(axis=1)
    indices = np.flatnonzero(observed)
    if len(indices) < 2:
        return points, observed
    spans = np.split(indices, np.flatnonzero(np.diff(time[indices]) > max_gap) + 1)
    for span in spans:
        if len(span) < 2:
            continue
        start, end = span[0], span[-1]
        ts = time[start : end + 1]
        uniform = np.linspace(ts[0], ts[-1], len(ts))
        step = (ts[-1] - ts[0]) / (len(ts) - 1)
        size = min(int(0.27 / step) // 2 * 2 + 1, (len(ts) - 1) // 2 * 2 + 1)
        for axis in range(2):
            v = np.interp(uniform, time[span], points[span, axis])
            if size >= 5:
                v = savgol_filter(v, size, 2)
            points[start : end + 1, axis] = np.interp(ts, uniform, v)
    return points, observed
