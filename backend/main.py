import os
import shutil
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from sqlalchemy import delete, select, text
from starlette.concurrency import run_in_threadpool

from ai.preprocessing.video import inspect_video
from backend import auth, match
from backend.db import (
    ROOT,
    Analysis,
    Base,
    Ownership,
    Session,
    SessionName,
    TrainingSession,
    Video,
    engine,
)
from backend.tasks import analyze, transition

LIMIT = int(os.getenv("MAX_UPLOAD_MB", "1024")) * 1024**2
TYPES = {".mp4", ".mov", ".avi", ".mkv"}


@asynccontextmanager
async def lifespan(app):
    ROOT.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(title="Badminton AI Coach", lifespan=lifespan)
app.include_router(auth.routes)
app.include_router(match.routes)
origin = os.getenv("WEB_ORIGIN", "http://localhost:3000")


@app.middleware("http")
async def restrict_browser_writes(request: Request, call_next):
    if (
        request.method in ("POST", "DELETE")
        and request.headers.get("origin", origin) != origin
    ):
        return JSONResponse({"detail": "Unexpected browser origin"}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    with Session() as db:
        db.execute(text("SELECT 1"))
        vector = (
            db.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            )
            if engine.dialect.name == "postgresql"
            else None
        )
    return {"database": engine.dialect.name, "vector": vector}


@app.get("/videos")
def videos(account=auth.current_user):
    with Session() as db:
        rows = db.execute(
            select(Video, Analysis, SessionName.title)
            .outerjoin(SessionName, Video.id == SessionName.video_id)
            .join(Ownership, Video.id == Ownership.video_id)
            .outerjoin(Analysis, Video.id == Analysis.video_id)
            .where(Ownership.account_id == account)
            .order_by(Video.created_at.desc())
        )
        return [
            {
                **{c.name: getattr(video, c.name) for c in Video.__table__.columns},
                "analysis": match.status(analysis),
                "title": title or video.name,
            }
            for video, analysis, title in rows
        ]


def save(key, name, size, account, title=None):
    try:
        metadata = inspect_video(ROOT / key / "original")
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with Session.begin() as db:
        video = Video(id=key, name=name, size_bytes=size, **asdict(metadata))
        db.add(video)
        db.flush()
        db.add(Ownership(video_id=key, account_id=account))
        if title and title.strip():
            db.add(SessionName(video_id=key, title=title.strip()[:100]))
    return video


@app.post("/videos", status_code=201)
async def upload(
    request: Request, name: str, account=auth.current_user, title: str | None = None
):
    name = Path(name.replace(chr(92), "/")).name
    if len(name) > 255 or Path(name).suffix.lower() not in TYPES:
        raise HTTPException(415, "Use MP4, MOV, AVI or MKV")
    if int(request.headers.get("content-length", "0")) > LIMIT:
        raise HTTPException(413, "File too large")
    key = str(uuid4())
    directory = ROOT / key
    directory.mkdir()
    size = 0
    try:
        with (directory / "original").open("wb") as file:
            async for chunk in request.stream():
                size += len(chunk)
                if size > LIMIT:
                    raise HTTPException(413, "File too large")
                await run_in_threadpool(file.write, chunk)
        return await run_in_threadpool(save, key, name, size, account, title)
    except BaseException:
        shutil.rmtree(directory, ignore_errors=True)
        raise


@app.post("/videos/{video_id}/pose", status_code=202)
def enqueue(video_id: UUID, background: BackgroundTasks, owner_video=auth.owned_video):
    key = str(video_id)
    if not transition(key, ["uploaded", "failed"], "queued"):
        raise HTTPException(409, "Video missing or already submitted")
    if os.getenv("REDIS_URL"):
        try:
            analyze.delay(key)
        except Exception as exc:
            transition(key, ["queued"], "failed")
            raise HTTPException(503, "Queue unavailable") from exc
    else:
        background.add_task(analyze.run, key)
    return {"status": "queued"}


@app.get("/videos/{video_id}/files/{filename}")
def download(video_id: UUID, filename: str, owner_video=auth.owned_video):
    if filename not in {"annotated.mp4", "coordinates.csv", "run.json"}:
        raise HTTPException(404)
    with Session() as db:
        video = db.get(Video, str(video_id))
        if video is None or video.status != "complete":
            raise HTTPException(404)
    return FileResponse(ROOT / str(video_id) / "pose" / filename, filename=filename)


@app.get("/videos/{video_id}/original")
def original(v=auth.owned_video):
    return FileResponse(
        ROOT / v.id / "original",
        media_type="video/mp4"
        if v.name.lower().endswith((".mov", ".mp4"))
        else "application/octet-stream",
    )


@app.get("/videos/{video_id}/frame")
def frame(t: float, v=auth.owned_video):
    import av
    import cv2

    if not 0 <= t <= v.duration_s:
        raise HTTPException(422, "Invalid frame time")
    try:
        with av.open(
            str(ROOT / v.id / "original"), options={"protocol_whitelist": "file"}
        ) as src:
            stream = src.streams.video[0]
            target = next(src.decode(stream)).time + t
            src.seek(int(target / stream.time_base), stream=stream)
            selected = None
            for item in src.decode(stream):
                if selected is None or abs(item.time - target) < abs(
                    selected.time - target
                ):
                    selected = item
                if item.time >= target:
                    break
            if selected is not None:
                ok, encoded = cv2.imencode(".jpg", selected.to_ndarray(format="bgr24"))
                if ok:
                    return Response(encoded.tobytes(), media_type="image/jpeg")
    except (av.error.FFmpegError, StopIteration, TypeError) as exc:
        raise HTTPException(422, "Cannot seek frame") from exc
    raise HTTPException(422, "Cannot decode frame")


@app.delete("/videos/{video_id}")
def remove(v=auth.owned_video):
    with Session.begin() as db:
        analysis = db.get(Analysis, v.id)
        video = db.get(Video, v.id)
        if video.status in ("running", "queued") or (
            analysis and analysis.status in match.BUSY
        ):
            raise HTTPException(409, "Stop processing first")
        if analysis:
            db.delete(analysis)
        db.execute(delete(TrainingSession).where(TrainingSession.video_id == v.id))
        db.delete(db.get(Ownership, v.id))
        db.execute(delete(SessionName).where(SessionName.video_id == v.id))
        db.flush()
        db.delete(video)
    shutil.rmtree(ROOT / v.id)
    return {"ok": True}
