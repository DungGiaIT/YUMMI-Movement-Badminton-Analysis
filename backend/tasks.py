import logging
import os
import tomllib
from pathlib import Path
from threading import Lock

from celery import Celery
from sqlalchemy import update

from ai.detection.pose import run
from backend.db import ROOT, Session, Video

queue = Celery("coach", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))
queue.conf.task_publish_retry = False
queue.conf.include = ["backend.match"]
local_lock = Lock()


def transition(key, allowed, status):
    with Session.begin() as db:
        return db.execute(
            update(Video)
            .where(Video.id == key, Video.status.in_(allowed))
            .values(status=status)
        ).rowcount


@queue.task
def analyze(key: str):
    with local_lock:
        if not transition(key, ["queued"], "running"):
            return
        try:
            path = Path(os.getenv("POSE_CONFIG", "experiments/pose.toml"))
            config = tomllib.loads(path.read_text(encoding="utf8"))
            config["device"] = os.getenv("POSE_DEVICE", "cpu")
            run(ROOT / key / "original", ROOT / key / "pose", config)
        except Exception:
            logging.getLogger(__name__).exception("Pose job failed for %s", key)
            transition(key, ["running"], "failed")
            raise
        transition(key, ["running"], "complete")
