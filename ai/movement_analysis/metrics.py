"""Floor-plane measurements. Never project airborne shuttle samples into court metres."""

import numpy as np

from ai.homography.court import HALF, LENGTH, WIDTH, project, zone


def rnd(value):
    return round(float(value), 3) if np.isfinite(value) else None


def metrics(t, points, observed, start, end, base, radius, hits, opponent_hits=()):
    a, b = np.searchsorted(t, [start, end])
    time = t[a:b]
    path = points[a:b]
    valid = np.isfinite(path).all(axis=1)
    dt = np.diff(time)
    ds = np.linalg.norm(np.diff(path, axis=0), axis=1)
    ok = valid[:-1] & valid[1:] & (dt > 0) & (dt <= 0.2) & (ds <= dt * 13)
    duration = dt[ok].sum()
    distance = ds[ok].sum()
    xy = path[:-1][ok]
    weights = dt[ok]

    def share(mask):
        return rnd(100 * weights[mask].sum() / duration) if duration else None

    heat = np.histogram2d(
        xy[:, 1],
        xy[:, 0],
        bins=(6, 4),
        range=((HALF, LENGTH), (0, WIDTH)),
        weights=weights,
    )[0]
    inside = np.linalg.norm(path - base, axis=1) <= radius
    returns = []
    for k, hit in enumerate(hits):
        if not start <= hit < end:
            continue
        i = int(np.searchsorted(time, hit))
        if i >= len(time) or not valid[i] or inside[i]:
            continue
        limit = min(
            [end, *hits[k + 1 : k + 2], *[x for x in opponent_hits if hit < x < end]]
        )
        for j in range(i + 1, len(time)):
            if not ok[j - 1] or time[j] >= limit:
                break
            if inside[j]:
                returns.append({"hit": hit, "return_s": rnd(time[j] - hit)})
                break
    stride = max(1, len(time) // 400)
    sampled = []
    for i in range(0, len(time), stride):
        if i and not ok[i - stride : i].all():
            sampled.append(None)
        if valid[i]:
            sampled.append([rnd(time[i]), rnd(path[i, 0]), rnd(path[i, 1])])
    return {
        "start": start,
        "end": end,
        "distance_m": rnd(distance) if duration else None,
        "valid_s": rnd(duration),
        "speed_m_s": rnd(distance / duration) if duration else None,
        "valid_ratio": rnd(duration / (end - start)),
        "observed_ratio": rnd(observed[a:b].mean()) if b > a else None,
        "left_pct": share(xy[:, 0] < WIDTH / 2),
        "front_pct": share(xy[:, 1] < HALF * 1.5),
        "coverage_pct": rnd(np.count_nonzero(heat) * 100 / heat.size)
        if duration
        else None,
        "heat": heat.round(3).tolist(),
        "returns": returns,
        "path": sampled,
    }


def aggregate(rallies):
    total = sum(r["distance_m"] or 0 for r in rallies)
    seconds = sum(r["valid_s"] for r in rallies)
    active = sum(r["end"] - r["start"] for r in rallies)
    heat = sum((np.array(r["heat"]) for r in rallies), np.zeros((6, 4)))
    returns = [e["return_s"] for r in rallies for e in r["returns"]]

    def avg(key):
        return (
            rnd(sum((r[key] or 0) * r["valid_s"] for r in rallies) / seconds)
            if seconds
            else None
        )

    return {
        "active_s": rnd(active),
        "valid_s": rnd(seconds),
        "distance_m": rnd(total) if seconds else None,
        "speed_m_s": rnd(total / seconds) if seconds else None,
        "m_per_min": rnd(60 * total / seconds) if seconds else None,
        "valid_ratio": rnd(seconds / active) if active else None,
        "left_pct": avg("left_pct"),
        "front_pct": avg("front_pct"),
        "heat": heat.round(3).tolist(),
        "coverage_pct": rnd(np.count_nonzero(heat) * 100 / 24) if seconds else None,
        "return_s": rnd(np.mean(returns)) if returns else None,
        "return_count": len(returns),
        "rally_count": len(rallies),
        "avg_rally_s": rnd(active / len(rallies)) if rallies else None,
    }


def landing(matrix, pixel, time, t, paths, side, confirmed=False, opponent_hit=None):
    xy = project(matrix, [pixel])[0]
    if not np.isfinite(xy).all():
        raise ValueError("Invalid floor point")
    i = int(np.argmin(abs(t - time)))
    info = {
        "time": time,
        "pixel": list(pixel),
        "projected_m": [rnd(v) for v in xy],
        "zone": zone(xy, side),
        "confirmed": confirmed,
        "side": side,
        "gap_m": None,
        "available_s": None,
        "closing_m": None,
        "start_gap_m": None,
    }
    if not confirmed or info["zone"] in ("ngoài sân", "sân đối thủ"):
        return info
    path = paths[side]
    if abs(t[i] - time) > 0.08 or not np.isfinite(path[i]).all():
        return info
    gap = np.linalg.norm(xy - path[i])
    info["foot_m"] = [rnd(v) for v in path[i]]
    info["gap_m"] = rnd(gap)
    if opponent_hit is not None:
        if not 0 <= opponent_hit < time:
            raise ValueError("Opponent hit must precede contact")
        first = int(np.argmin(abs(t - opponent_hit)))
        info["available_s"] = rnd(time - opponent_hit)
        if (
            abs(t[first] - opponent_hit) <= 0.08
            and first < i
            and np.isfinite(path[first : i + 1]).all()
            and np.all(np.diff(t[first : i + 1]) <= 0.2)
        ):
            initial = np.linalg.norm(xy - path[first])
            info["start_foot_m"] = [rnd(v) for v in path[first]]
            info["start_gap_m"] = rnd(initial)
            info["closing_m"] = rnd(initial - gap)
    return info
