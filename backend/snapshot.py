"""Offline SQLite backup and recovery to a fresh folder. Stop local writers first."""

import argparse
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path


def inventory(root):
    result = {}
    for item in sorted(root.rglob("*")):
        if item.is_symlink() or item.is_junction():
            raise ValueError("Links are not supported")
        if item.is_file() and item != root / "manifest.json":
            with item.open("rb") as stream:
                result[item.relative_to(root).as_posix()] = hashlib.file_digest(
                    stream, "sha256"
                ).hexdigest()
    return result


def verify(root):
    if inventory(root) != json.loads((root / "manifest.json").read_bytes()):
        raise ValueError("Checksum mismatch")
    db = sqlite3.connect((root / "coach.db").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        if (
            db.execute("pragma integrity_check").fetchall() != [("ok",)]
            or db.execute("pragma foreign_key_check").fetchall()
        ):
            raise ValueError("Database integrity check failed")
        for key, size, active in db.execute(
            "select v.id,v.size_bytes,m.active from videos v left join match_analysis m on v.id=m.video_id"
        ):
            directory = root / "storage" / key
            if (directory / "original").stat().st_size != size:
                raise ValueError("Original size mismatch")
            if active:
                for name in (
                    "report.json",
                    "shuttle.csv",
                    "trajectory.csv",
                    "players.csv",
                    "tracked.mp4",
                ):
                    if not (directory / active / name).is_file():
                        raise ValueError("Missing analysis artifact")
    finally:
        db.close()


def backup(database, storage, target):
    if target.resolve().is_relative_to(storage.resolve()) or not storage.is_dir():
        raise ValueError("Use an existing storage directory and a separate backup path")
    target.mkdir(parents=True, exist_ok=False)
    source = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    dest = sqlite3.connect(target / "coach.db")
    try:
        if source.execute(
            "select 1 from match_analysis where status not in ('done','failed','cancelled') union all select 1 from videos where status in ('running','queued') limit 1"
        ).fetchone():
            raise ValueError("Finish or cancel pending tasks before backup")
        source.backup(dest)
        dest.execute("delete from logins")
        dest.commit()
    finally:
        source.close()
        dest.close()
    shutil.copytree(storage, target / "storage", symlinks=True)
    (target / "manifest.json").write_text(
        json.dumps(inventory(target), indent=2), encoding="utf8"
    )
    verify(target)


def restore(source, target):
    if target.resolve().is_relative_to(source.resolve()):
        raise ValueError("Use a separate destination")
    verify(source)
    shutil.copytree(source, target)
    verify(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--restore", type=Path)
    args = parser.parse_args()
    if args.restore:
        restore(args.restore, args.target)
    else:
        backup(Path("coach.db"), Path("storage"), args.target)
    print("Verified", args.target)
