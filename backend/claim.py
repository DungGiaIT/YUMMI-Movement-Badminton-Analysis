"""Local operator assignment of selected unowned videos after account registration."""

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from backend.db import ROOT, Account, Analysis, Ownership, Session, Video, revision


def import_demo(db, video):
    from ai.movement_analysis.report import save_report
    from ai.training.pilot import DEMO

    directory = ROOT / video.id
    with (directory / "original").open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != DEMO:
            return
    source = Path("results/shuttle")
    reviewed = Path("results/assessment/report.json")
    previous = json.loads(
        (reviewed if reviewed.exists() else source / "report.json").read_bytes()
    )
    cfg = previous["config"]
    cfg["day"] = video.created_at.date().isoformat()
    token = str(uuid4())
    folder = directory / token
    folder.mkdir()
    try:
        for name in ("tracked.mp4", "players.csv", "shuttle.csv"):
            shutil.copyfile(
                (
                    reviewed.parent
                    if reviewed.exists() and (reviewed.parent / name).is_file()
                    else source
                )
                / name,
                folder / name,
            )
        report = save_report(folder, cfg, video.width, video.height)
        report["weights"] = "models/yolo11n-pose.pt"
        if previous["summary"].get("models"):
            report["summary"]["models"] = previous["summary"]["models"]
        db.add(revision(video.id, token, report))
        (folder / "report.json").write_text(
            json.dumps(report, allow_nan=False), encoding="utf8"
        )
        db.add(
            Analysis(
                video_id=video.id,
                token=token,
                status="done",
                progress=100,
                modified=time.time(),
                settings=cfg,
                summary=report["summary"],
                active=token,
            )
        )
        db.flush()
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("email")
    p.add_argument(
        "--demo",
        action="store_true",
        help="Import the analyzed demo for the exact known file only",
    )
    p.add_argument("ids", nargs="+", type=UUID)
    args = p.parse_args()
    with Session.begin() as db:
        owner = db.scalar(select(Account).where(Account.email == args.email.lower()))
        if not owner:
            raise SystemExit("Register this account first")
        keys = list(dict.fromkeys(map(str, args.ids)))
        for key in keys:
            if not db.get(Video, key) or db.get(Ownership, key):
                raise SystemExit("Unknown video or already assigned")
        for key in keys:
            db.add(Ownership(video_id=key, account_id=owner.id))
            if args.demo:
                import_demo(db, db.get(Video, key))
    print("Assigned", len(keys), "videos")
