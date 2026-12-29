"""Prepare reproducible evidence and blank review forms for the authorized example."""

import csv
import json
import shutil
from pathlib import Path

from ai.movement_analysis.report import save_report
from ai.shuttle.overlay import render
from ai.training.pilot import CUT, DEMO, START, source
from ai.training.train_events import read
from backend.match import fingerprint


def run():
    root = Path("results/shuttle")
    out = Path("results/assessment")
    out.mkdir(exist_ok=True)
    shutil.copyfile(root / "shuttle.csv", out / "shuttle.csv")
    # Exclude the manually verified opening close-up, retaining original timestamps.
    with (
        (root / "players.csv").open() as src,
        (out / "players.csv").open("w", newline="") as dst,
    ):
        rows = csv.reader(src)
        writer = csv.writer(dst)
        writer.writerow(next(rows))
        for index, row in enumerate(rows):
            writer.writerow(row if index >= CUT else row[:2] + [""] * (len(row) - 2))
    cfg = json.loads((root / "report.json").read_bytes())["config"]
    mark = cfg["landings"][0]
    _, _, refs = read(1)
    before = [x for x in refs["hit"] if START <= x < START + round(mark["time"] * 30)]
    if abs((before[-1] - START) / 30 - mark["opponent_hit"]) > 0.001:
        raise ValueError("Wrong reference hit")
    # Leave onset unknown. A stroke timestamp cannot establish movement onset.
    cfg["hits"] = [round((before[-2] - START) / 30, 6)]
    cfg["responses"] = [
        {
            "hit": round(mark["opponent_hit"], 6),
            "onset": None,
            "end": round(mark["time"], 6),
        }
    ]
    cfg["recording"] = "demo_kapal.mp4 | 1280x720 | 30 fps"
    report = save_report(out, cfg, 1280, 720)
    report["summary"]["models"] = {
        key: fingerprint("models/" + name)
        for key, name in [
            ("pose", "yolo11n-pose.pt"),
            ("shuttle", "tracknetv3.pt"),
            ("events", "events.joblib"),
            ("thresholds", "events.json"),
            ("rally", "rally_bfmd.joblib"),
        ]
    }
    (out / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf8",
    )
    render(source(DEMO), out, report, lambda _: None)
    for reviewer in ("A", "B"):
        path = out / f"ratings_{reviewer}.csv"
        if path.exists():
            continue
        with path.open("x", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "segment_id",
                    "rater_id",
                    "criterion",
                    "label",
                    "reason",
                    "start_s",
                    "end_s",
                ]
            )
            for criterion in ("recovery", "reaction", "directness", "positioning"):
                writer.writerow(
                    [
                        "bfmd01-r1-final",
                        reviewer,
                        criterion,
                        "",
                        "",
                        (before[-2] - START) / 30,
                        mark["time"],
                    ]
                )
    print(
        report["summary"]["tracking"], report["experimental_ranges"], report["evidence"]
    )


if __name__ == "__main__":
    run()
