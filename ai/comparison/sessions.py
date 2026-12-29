from collections import defaultdict
from datetime import date


def trend(rows, period):
    grouped = defaultdict(list)
    for when, summary in rows:
        d = date.fromisoformat(when)
        y, w, _ = d.isocalendar()
        key = f"{y}-W{w:02d}" if period == "week" else d.strftime("%Y-%m")
        grouped[key].append(summary)
    result = []
    for label, items in sorted(grouped.items()):
        seconds = sum(r["valid_s"] for r in items)
        if not seconds:
            continue
        distance = sum(r["distance_m"] or 0 for r in items)
        result.append(
            {
                "period": label,
                "sessions": len(items),
                "distance_m": round(distance, 2),
                "m_per_min": round(distance * 60 / seconds, 2),
                "valid_s": round(seconds, 2),
            }
        )
    return result


def by_duration(rallies):
    values = {}
    for name, lo, hi in [
        ("<5 s", 0, 5),
        ("5–10 s", 5, 10),
        ("≥10 s", 10, float("inf")),
    ]:
        group = [
            r for r in rallies if lo <= r["end"] - r["start"] < hi and r["valid_s"]
        ]
        seconds = sum(r["valid_s"] for r in group)
        values[name] = {
            "n": len(group),
            "m_per_min": round(sum(r["distance_m"] for r in group) * 60 / seconds, 2)
            if seconds
            else None,
        }
    return values
