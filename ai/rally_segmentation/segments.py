import numpy as np


def suggest(time, xy, events):
    seen = np.flatnonzero(np.isfinite(xy).all(axis=1))
    if len(seen) < 2:
        return []
    cuts = np.diff(time[seen]) > 1.25
    for e in events:
        if e["kind"] == "bounce":
            i = np.searchsorted(seen, e["frame"])
            if i < len(cuts):
                cuts[i] = True
    rallies = []
    contacts = {e["frame"] for e in events if e["kind"] == "bounce"}
    for group, span in enumerate(np.split(seen, np.flatnonzero(cuts) + 1)):
        if (
            group > 0
            and seen[np.searchsorted(seen, span[0]) - 1] in contacts
            and time[span[-1]] - time[span[0]] < 1.25
            and not any(
                e["kind"] == "hit" and span[0] <= e["frame"] <= span[-1] for e in events
            )
        ):
            continue
        if len(span) < 5 or time[span[-1]] - time[span[0]] < 0.45:
            continue
        if np.linalg.norm(np.ptp(xy[span], axis=0)) < 0.04:
            continue
        # End ranges are exclusive, avoid overlaps when a new rally starts immediately.
        start = max(rallies[-1][1] if rallies else 0, float(time[span[0]]))
        end = float(time[span[-1]] + np.median(np.diff(time)))
        if end > start:
            rallies.append([round(start, 5), round(end, 5)])
    return rallies
