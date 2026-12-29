import hashlib
import json
import os
import shutil
import time
import tomllib
from datetime import date
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from ai.comparison.sessions import trend
from ai.homography.court import court
from backend.auth import current_user, owned_video
from backend.db import (
    ROOT,
    Analysis,
    Ownership,
    Session,
    TrainingSession,
    Video,
    revision,
)
from backend.tasks import local_lock, queue

routes = APIRouter()
BUSY = ("queued", "shuttle", "players", "report", "render")


class Landing(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    time: float = Field(ge=0)
    pixel: tuple[float, float]
    opponent_hit: float | None = None
    outcome: Literal["miss", "other", "uncertain"] = "uncertain"


class ResponseWindow(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    hit: float = Field(ge=0)
    onset: float | None = None
    end: float


class Settings(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    corners: list[tuple[float, float]] = Field(min_length=4, max_length=4)
    side: Literal["near", "far"]
    day: date
    rallies: list[tuple[float, float]] | None = Field(default=None, max_length=1000)
    switches: list[float] = Field(default_factory=list, max_length=40)
    hits: list[float] = Field(default_factory=list, max_length=5000)
    other_hits: list[float] = Field(default_factory=list, max_length=5000)
    other_responses: list[ResponseWindow] = Field(default_factory=list, max_length=2000)
    responses: list[ResponseWindow] = Field(default_factory=list, max_length=2000)
    recording: str = Field(default="", max_length=120)
    landings: list[Landing] = Field(default_factory=list, max_length=1000)
    base: tuple[float, float] = (2.59, 10.05)
    radius: float = Field(default=0.75, gt=0, le=4)

    def check(self, v):
        court(self.corners, v.width, v.height)
        if (
            self.switches != sorted(set(self.switches))
            or self.hits != sorted(set(self.hits))
            or any(not 0 <= t < v.duration_s for t in self.switches + self.hits)
        ):
            raise ValueError("Bad timestamps")
        if not (0 <= self.base[0] <= 5.18 and 6.7 <= self.base[1] <= 13.4):
            raise ValueError("Invalid base")
        last = 0
        for start, end in self.rallies or []:
            if not last <= start < end <= v.duration_s + 0.02 or any(
                start < s < end for s in self.switches
            ):
                raise ValueError("Invalid rally boundaries")
            last = end
        if (
            self.other_hits != sorted(set(self.other_hits))
            or any(not 0 <= t < v.duration_s for t in self.other_hits)
            or set(self.hits) & set(self.other_hits)
        ):
            raise ValueError("Invalid hit assignment")
        for responses, hits in (
            (self.responses, self.hits),
            (self.other_responses, self.other_hits),
        ):
            last = 0
            for m in responses:
                if (
                    not last <= m.hit < m.end <= v.duration_s + 0.001
                    or (m.onset is not None and not m.hit <= m.onset < m.end)
                    or any(m.hit < s < m.end for s in self.switches + hits)
                    or (
                        self.rallies is not None
                        and not any(a <= m.hit < m.end <= b for a, b in self.rallies)
                    )
                ):
                    raise ValueError("Invalid response interval")
                last = m.end
        for m in self.landings:
            if (
                m.time > v.duration_s
                or not (0 <= m.pixel[0] <= v.width and 0 <= m.pixel[1] <= v.height)
                or (m.opponent_hit is not None and not 0 <= m.opponent_hit < m.time)
                or (
                    m.opponent_hit is not None
                    and any(m.opponent_hit < s <= m.time for s in self.switches)
                )
            ):
                raise ValueError("Invalid landing")


def status(row):
    if not row:
        return None
    return {
        "state": row.status,
        "progress": row.progress,
        "summary": row.summary,
        "settings": row.settings,
        "version": row.active,
        "stale": time.time() - row.modified > 600,
    }


class Cancelled(Exception):
    pass


def change(key, token, report=None, **values):
    with Session.begin() as db:
        affected = db.execute(
            update(Analysis)
            .where(
                Analysis.video_id == key,
                Analysis.token == token,
                Analysis.status.in_(BUSY),
            )
            .values(modified=time.time(), **values)
        ).rowcount
        if not affected:
            raise Cancelled()
        if report is not None:
            db.add(revision(key, token, report))


def link_file(src, dst):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def fingerprint(path):
    if not Path(path).is_file():
        return None
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@queue.task
def process_match(key, token):
    with local_lock:
        directory = ROOT / key
        folder = directory / token
        with Session.begin() as db:
            if not db.execute(
                update(Analysis)
                .where(
                    Analysis.video_id == key,
                    Analysis.token == token,
                    Analysis.status == "queued",
                )
                .values(status="shuttle", modified=time.time())
            ).rowcount:
                return
            row = db.get(Analysis, key)
            v = db.get(Video, key)
        try:
            folder.mkdir()
            old = directory / row.active if row.active else None
            prior = (
                json.loads((old / "report.json").read_text(encoding="utf8"))
                if old
                else {}
            )
            from ai.movement_analysis.report import save_report
            from ai.shuttle.overlay import render
            from ai.shuttle.track import track
            from ai.tracking.extract import extract

            device = os.getenv("POSE_DEVICE", "cpu")
            n = max(v.duration_s * v.fps, 1)

            def stage(name, start, amount):
                change(key, token, status=name, progress=start)
                return lambda count: change(
                    key, token, progress=start + min(amount, int(amount * count / n))
                )

            notify = stage("shuttle", 1, 40)
            pose = tomllib.loads(
                Path(os.getenv("POSE_CONFIG", "experiments/pose.toml")).read_text()
            )["weights"]
            versions = {
                "pose": fingerprint(pose),
                "shuttle": fingerprint("models/tracknetv3.pt"),
                "events": fingerprint("models/events.joblib"),
                "thresholds": fingerprint("models/events.json"),
                "rally": fingerprint("models/rally_bfmd.joblib") or "rules-only",
            }
            previous = prior.get("summary", {}).get("models", {})
            reuse_shuttle = old and previous.get("shuttle") == versions["shuttle"]
            if reuse_shuttle:
                link_file(old / "shuttle.csv", folder / "shuttle.csv")
            else:
                track(directory / "original", folder / "shuttle.csv", device, notify)
            notify = stage("players", 42, 44)
            same = (
                old
                and previous.get("pose") == versions["pose"]
                and prior["config"]["corners"] == row.settings["corners"]
            )
            if same:
                link_file(old / "players.csv", folder / "players.csv")
                weights = prior.get("weights", "unknown")
            else:
                weights = extract(
                    directory / "original",
                    folder / "players.csv",
                    row.settings["corners"],
                    notify,
                    device,
                )
            stage("report", 87, 0)
            report = save_report(folder, row.settings, v.width, v.height)
            report["weights"] = weights
            report["summary"]["models"] = versions
            (folder / "report.json").write_text(
                json.dumps(report, allow_nan=False, ensure_ascii=False), encoding="utf8"
            )
            notify = stage("render", 89, 10)
            if (
                same
                and reuse_shuttle
                and "players" in prior
                and prior["config"]["switches"] == row.settings["switches"]
                and prior.get("landings") == report["landings"]
                and prior.get("events") == report["events"]
            ):
                link_file(old / "tracked.mp4", folder / "tracked.mp4")
            else:
                render(directory / "original", folder, report, notify)
            change(
                key,
                token,
                status="done",
                report=report,
                active=token,
                progress=100,
                summary=report["summary"],
            )
        except Cancelled:
            shutil.rmtree(folder, ignore_errors=True)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            try:
                change(key, token, status="failed")
            except Cancelled:
                return
            raise


@routes.post("/videos/{video_id}/analysis", status_code=202)
def submit(data: Settings, background: BackgroundTasks, v=owned_video):
    try:
        data.check(v)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    token = str(uuid4())
    values = {
        "token": token,
        "settings": data.model_dump(mode="json"),
        "progress": 0,
        "modified": time.time(),
        "status": "queued",
    }
    try:
        with Session.begin() as db:
            if db.get(Analysis, v.id):
                if not db.execute(
                    update(Analysis)
                    .where(Analysis.video_id == v.id, Analysis.status.not_in(BUSY))
                    .values(**values)
                ).rowcount:
                    raise HTTPException(409, "In progress")
            else:
                db.add(Analysis(video_id=v.id, **values))
    except IntegrityError as exc:
        raise HTTPException(409, "In progress") from exc
    if os.getenv("REDIS_URL"):
        try:
            process_match.delay(v.id, token)
        except Exception as exc:
            change(v.id, token, status="failed")
            raise HTTPException(503, "Queue unavailable") from exc
    else:
        background.add_task(process_match.run, v.id, token)
    return {"state": "queued"}


@routes.post("/videos/{video_id}/cancel")
def cancel(v=owned_video):
    with Session.begin() as db:
        row = db.get(Analysis, v.id)
        if not row or row.status not in BUSY:
            raise HTTPException(409)
        change_token = row.token
    try:
        change(v.id, change_token, status="cancelled")
    except Cancelled as exc:
        raise HTTPException(409) from exc
    return {"ok": True}


@routes.get("/videos/{video_id}/analysis/{name}")
def artifact(name: str, v=owned_video):
    if name not in (
        "players.csv",
        "shuttle.csv",
        "trajectory.csv",
        "tracked.mp4",
        "report.json",
    ):
        raise HTTPException(404)
    with Session() as db:
        row = db.get(Analysis, v.id)
        if not row or not row.active:
            raise HTTPException(404)
    return FileResponse(
        ROOT / v.id / row.active / name,
        filename=name if name.endswith(".csv") else None,
        headers={"Cache-Control": "private, no-store"},
    )


@routes.get("/videos/{video_id}/sessions")
def versions(v=owned_video):
    with Session() as db:
        return db.scalars(
            select(TrainingSession)
            .where(TrainingSession.video_id == v.id)
            .order_by(TrainingSession.created_at.desc())
        ).all()


@routes.get("/progress")
def progress(period: Literal["week", "month"] = "week", account=current_user):
    with Session() as db:
        rows = db.scalars(
            select(Analysis)
            .join(Ownership, Ownership.video_id == Analysis.video_id)
            .where(Ownership.account_id == account, Analysis.status == "done")
        ).all()
        return trend([(r.settings["day"], r.summary) for r in rows], period)
