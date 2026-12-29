import csv
import itertools
import json
from pathlib import Path

import numpy as np

from ai.comparison.sessions import by_duration
from ai.homography.court import LENGTH, WIDTH, court
from ai.movement_analysis.evidence import assess, tracking
from ai.movement_analysis.metrics import aggregate, landing, metrics
from ai.rally_segmentation.forest import predict
from ai.rally_segmentation.segments import suggest
from ai.shuttle.events import detect_events
from ai.smoothing.path import smooth


def load_arrays(folder):
    flight = np.genfromtxt(
        folder / "shuttle.csv", delimiter=",", skip_header=1, ndmin=2
    )
    t = flight[:, 1]
    with (folder / "players.csv").open() as f:
        header = next(csv.reader(f))
    cols = [
        header.index(k)
        for k in ("time_s", "near_x_m", "near_y_m", "far_x_m", "far_y_m")
    ]
    players = np.genfromtxt(
        folder / "players.csv", delimiter=",", skip_header=1, usecols=cols, ndmin=2
    )
    if (
        len(t) < 2
        or len(t) != len(players)
        or not np.allclose(t, players[:, 0], atol=1e-5, rtol=0)
        or not np.all(np.diff(t) > 0)
    ):
        raise ValueError("Video timelines do not match")
    return flight, t, players


def missing_intervals(t, normalized):
    """Bounded short occlusions for manual replay. No synthetic shuttle location."""
    good = np.flatnonzero(np.isfinite(normalized).all(axis=1))
    gaps = []
    for before, after in itertools.pairwise(good):
        if after - before >= 3 and t[after] - t[before] <= 0.35:
            gaps.append([float(t[before + 1]), float(t[after - 1])])
    return gaps


def build(folder: Path, config, width, height):
    matrix = court(config["corners"], width, height)
    flight, t, players = load_arrays(folder)
    normalized = flight[:, 2:4] / [width, height]
    events = detect_events(t, normalized)
    paths = {}
    masks = {}
    cuts = np.searchsorted(t, config["switches"])
    for side, k in [("near", 1), ("far", 3)]:
        pieces = [
            smooth(t[part], players[part, k : k + 2])
            for part in np.split(np.arange(len(t)), cuts)
            if part.size
        ]
        paths[side] = np.vstack([p[0] for p in pieces])
        masks[side] = np.concatenate([p[1] for p in pieces])
    a_near = np.searchsorted(config["switches"], t, side="right") % 2 == 0
    user_near = (np.searchsorted(config["switches"], t, side="right") % 2 == 0) == (
        config["side"] == "near"
    )
    seen = np.where(user_near, masks["near"], masks["far"])
    with (folder / "trajectory.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "time_s",
                "near_x",
                "near_y",
                "near_flag",
                "far_x",
                "far_y",
                "far_flag",
                "my_side",
                "near_player",
                "far_player",
                "A_x_m",
                "A_y_m",
                "B_x_m",
                "B_y_m",
            ]
        )
        for i, time in enumerate(t):
            row = [time]
            for s in ("near", "far"):
                p = paths[s][i]
                row.extend(
                    [*p.round(4), "observed" if masks[s][i] else "interpolated"]
                    if np.isfinite(p).all()
                    else ["", "", "missing"]
                )
            order = ("near", "far") if a_near[i] else ("far", "near")
            coords = [
                round(float(v), 4) if np.isfinite(v) else ""
                for side in order
                for v in paths[side][i]
            ]
            writer.writerow(
                [
                    *row,
                    "near" if user_near[i] else "far",
                    *("AB" if a_near[i] else "BA"),
                    *coords,
                ]
            )
    ranges = config["rallies"]
    forest_path = Path("models/rally_bfmd.joblib")
    alternatives = []
    if forest_path.is_file():
        for a, b in predict(t, normalized, forest_path):
            edges = [a, *(s for s in config["switches"] if a < s < b), b]
            alternatives.extend(itertools.pairwise(edges))
    if ranges is None:
        ranges = []
        for a, b in suggest(t, normalized, events):
            edges = [a, *(s for s in config["switches"] if a < s < b), b]
            ranges.extend(itertools.pairwise(edges))
    endtime = float(t[-1] + np.median(np.diff(t)))
    prev = 0
    for a, b in ranges:
        if (
            a < prev
            or b <= a
            or b > endtime + 0.02
            or any(a < sw < b for sw in config["switches"])
        ):
            raise ValueError("Bad rally interval or side switch inside rally")
        prev = b
    owner = "A" if config["side"] == "near" else "B"
    players = {}
    for label, near in (("A", a_near), ("B", ~a_near)):
        prefix = "" if label == owner else "other_"
        positions = np.where(
            near[:, None], paths["near"], [WIDTH, LENGTH] - paths["far"]
        )
        visible = np.where(near, masks["near"], masks["far"])
        settings = {
            **config,
            "hits": config.get(prefix + "hits", []),
            "responses": config.get(prefix + "responses", []),
        }
        opponent_marks = config.get(("other_" if label == owner else "") + "hits", [])
        rallies = [
            metrics(
                t,
                positions,
                visible,
                a,
                b,
                config["base"],
                config["radius"],
                settings["hits"],
                opponent_marks + [m["hit"] for m in settings["responses"]],
            )
            for a, b in ranges
        ]
        items = [
            item for r in rallies for item in assess(r, t, positions, visible, settings)
        ]
        totals = aggregate(rallies)
        reactions = [r["reaction_s"] for r in items if r["reaction_s"] is not None]
        totals["reaction_s"] = (
            round(float(np.mean(reactions)), 3) if reactions else None
        )
        totals["unassigned_responses"] = len(settings["responses"]) - len(items)
        players[label] = {
            "summary": totals,
            "rallies": rallies,
            "evidence": items,
            "tracking": tracking(t, {label: visible})[label],
        }
    stats = players[owner]["rallies"]
    evidence = players[owner]["evidence"]
    for e in events:
        i = e["frame"]
        e["time"] = float(t[i])
        if e["kind"] == "bounce":
            point = flight[i, 2:4]
            e.update(
                landing(
                    matrix,
                    point,
                    e["time"],
                    t,
                    paths,
                    "near" if user_near[i] else "far",
                )
            )
    verified = []
    for mark in config["landings"]:
        i = int(np.argmin(abs(t - mark["time"])))
        if mark["time"] > endtime or not (
            0 <= mark["pixel"][0] <= width and 0 <= mark["pixel"][1] <= height
        ):
            raise ValueError("Mark outside video")
        info = landing(
            matrix,
            mark["pixel"],
            mark["time"],
            t,
            paths,
            "near" if user_near[i] else "far",
            True,
            mark["opponent_hit"],
        )
        start_idx = (
            i
            if mark["opponent_hit"] is None
            else int(np.argmin(abs(t - mark["opponent_hit"])))
        )
        info["interpolated"] = not bool(seen[start_idx : i + 1].all())
        if mark["outcome"] == "miss" and info["zone"] in ("ngoài sân", "sân đối thủ"):
            verified.append({**info, "outcome": "uncertain"})
            continue
        verified.append({**info, "outcome": mark["outcome"]})
    summary = dict(players[owner]["summary"])
    summary["buckets"] = by_duration(stats)
    summary["shuttle_ratio"] = round(float(np.isfinite(normalized[:, 0]).mean()), 4)
    summary["frames"] = len(t)
    summary["tracking"] = {k: round(float(v.mean()), 4) for k, v in masks.items()}
    summary["reviewed_responses"] = len(evidence)
    summary["unassigned_responses"] = len(config.get("responses", [])) - len(evidence)
    summary["measurement_version"] = "court-3-ab"
    summary["player"] = owner
    summary["players"] = {k: v["summary"] for k, v in players.items()}
    return {
        "config": config,
        "players": players,
        "events": events,
        "gaps": missing_intervals(t, normalized),
        "landings": verified,
        "rallies": stats,
        "experimental_ranges": alternatives,
        "tracking": tracking(t, masks),
        "evidence": evidence,
        "summary": summary,
        "duration": endtime,
    }


def save_report(folder, config, width, height):
    report = build(folder, config, width, height)
    (folder / "report.json").write_text(
        json.dumps(report, allow_nan=False, ensure_ascii=False), encoding="utf8"
    )
    return report
