"""Only assess observable events. Skill labels require independent reviewers."""

import numpy as np


def gaps(t, observed):
    stops = np.r_[t, t[-1] + np.median(np.diff(t))]
    runs = np.flatnonzero(np.diff(np.r_[False, ~observed, False])).reshape(-1, 2)
    return [[round(float(stops[i]), 5), round(float(stops[j]), 5)] for i, j in runs]


def assess(r, t, points, observed, cfg):
    start, end = r["start"], r["end"]
    hits = [x for x in cfg["hits"] if start <= x < end]
    contacts = [m for m in cfg.get("responses", []) if start <= m["hit"] < end]
    findings = []
    for n, mark in enumerate(contacts):
        hit = mark["hit"]
        stop = min(
            [
                end,
                mark["end"],
                *[x for x in hits if x > hit],
                *[x["hit"] for x in contacts[n + 1 : n + 2]],
            ]
        )
        if mark["end"] > stop:
            continue
        onset = mark.get("onset")
        row = {
            "opponent_s": hit,
            "until_s": stop,
            "reaction_s": None,
            "directness_pct": None,
            "base": "unknown",
            "quality": "insufficient",
            "label": "Uncertain",
        }
        previous = max(
            (x for x in hits if (n == 0 or x > contacts[n - 1]["hit"]) and x < hit),
            default=None,
        )
        nearest = int(np.searchsorted(t, hit))
        nearest = min(
            range(max(0, nearest - 1), min(len(t), nearest + 1)),
            key=lambda j: abs(t[j] - hit),
        )
        row["base_gap_m"] = (
            round(float(np.linalg.norm(points[nearest] - cfg["base"])), 3)
            if observed[nearest] and abs(t[nearest] - hit) <= 0.06
            else None
        )
        if previous is not None:
            a, b = np.searchsorted(t, [previous, hit])
            section = points[a:b]
            if (
                len(section) > 1
                and observed[a:b].all()
                and np.all(np.diff(t[a:b]) <= 0.2)
                and np.all(
                    np.linalg.norm(np.diff(section, axis=0), axis=1)
                    <= 13 * np.diff(t[a:b])
                )
            ):
                inside = np.linalg.norm(section - cfg["base"], axis=1) <= cfg["radius"]
                row["base"] = (
                    "already_inside"
                    if inside[0]
                    else "returned"
                    if inside.any()
                    else "outside"
                )
                row["own_hit_s"] = previous
        if onset is not None and hit <= onset < stop:
            row["reaction_s"] = round(onset - hit, 3)
            a, b = np.searchsorted(t, [onset, stop])
            path = points[a:b]
            dt = np.diff(t[a:b])
            d = np.linalg.norm(np.diff(path, axis=0), axis=1)
            if (
                len(d) >= 2
                and np.all((dt <= 0.2) & (d <= dt * 13))
                and observed[a:b].all()
            ):
                row["quality"] = "observed"
                if d.sum() >= 0.2:
                    row["directness_pct"] = round(
                        float(100 * np.linalg.norm(path[-1] - path[0]) / d.sum()), 2
                    )
        findings.append(row)
    r["evidence"] = findings
    r["assessment"] = "Uncertain"
    return findings


def tracking(t, masks):
    return {
        side: {
            "observed_ratio": round(float(mask.mean()), 4),
            "missing_intervals": gaps(t, mask),
        }
        for side, mask in masks.items()
    }
