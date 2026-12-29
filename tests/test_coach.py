import csv
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

import av
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from ai.detection.pose import FIELDS, rows, run
from ai.preprocessing.video import inspect_video

sandbox = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + Path(sandbox.name, "test.db").as_posix()
os.environ["STORAGE_DIR"] = sandbox.name
os.environ["REDIS_URL"] = ""

from backend import main, tasks


def make_clip(path, fps=20, n=12, width=640, height=360):
    writer = cv2.VideoWriter(
        str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    assert writer.isOpened()
    for i in range(n):
        writer.write(np.full((height, width, 3), i, dtype=np.uint8))
    writer.release()
    return path


@pytest.mark.parametrize("options", [{"fps": 5}, {"n": 3}, {"height": 180}])
def test_reject_invalid(tmp_path, options):
    with pytest.raises(ValueError):
        inspect_video(make_clip(tmp_path / "invalid.mp4", **options))


class EmptyModel:
    def predict(self, image, **kwargs):
        return [SimpleNamespace(boxes=[], plot=lambda: image)]


def test_export(tmp_path):
    video = make_clip(tmp_path / "test.mp4")
    dest = tmp_path / "pose"
    settings = {"device": "cpu", "confidence": 0.35, "image_size": 640, "max_frames": 0}
    stats = run(video, dest, settings, EmptyModel())
    assert stats["frames"] == 12 and not stats["detections"]
    with av.open(str(dest / "annotated.mp4")) as media:
        assert len(list(media.decode(video=0))) == 12
    with (dest / "coordinates.csv").open() as file:
        data = list(csv.DictReader(file))
    assert len(data) == 12 and data[-1]["time_s"] == "0.55" and not data[0]["detection"]
    with pytest.raises(FileExistsError):
        run(video, dest, settings, EmptyModel())


@pytest.mark.parametrize(
    "score,expected", [(0.9, [6, 8, "ankle"]), (0.1, [5, 10, "box"])]
)
def test_feet(score, expected):
    points = np.zeros((1, 17, 3))
    points[0, 15:] = [[5, 8, score], [7, 8, score]]

    class Boxes:
        xyxy = np.array([[0, 0, 10, 10]])
        conf = np.array([0.9])

        def __len__(self):
            return 1

    result = SimpleNamespace(
        boxes=Boxes(),
        keypoints=SimpleNamespace(
            data=SimpleNamespace(cpu=lambda: SimpleNamespace(numpy=lambda: points))
        ),
    )
    row = next(rows(result, 1, 0.1))
    assert len(row) == len(FIELDS) and row[8:11] == expected


def test_api(tmp_path, monkeypatch):
    monkeypatch.setattr(
        tasks, "run", lambda path, out, cfg: run(path, out, cfg, EmptyModel())
    )
    with TestClient(main.app) as client:
        register(client)
        assert (
            client.post(
                "/videos?name=x.mp4", headers={"Origin": "https://example.org"}
            ).status_code
            == 403
        )
        assert client.get("/health").json()["database"] == "sqlite"
        assert client.post("/videos?name=x.exe", content=b"x").status_code == 415
        assert client.post("/videos?name=x.mp4", content=b"bad").status_code == 422
        assert client.get("/videos").json() == []
        data = make_clip(tmp_path / "clip.mp4").read_bytes()
        response = client.post("/videos?name=../clip.mp4", content=data)
        assert response.status_code == 201
        video = response.json()
        assert video["name"] == "clip.mp4" and video["fps"] == 20
        url = "/videos/" + video["id"]
        assert client.get(url + "/files/coordinates.csv").status_code == 404
        assert client.post(url + "/pose").status_code == 202
        assert client.get("/videos").json()[0]["status"] == "complete"
        assert client.post(url + "/pose").status_code == 409
        assert client.get(url + "/files/coordinates.csv").text.startswith(
            "frame,time_s"
        )
        assert client.get(url + "/files/original").status_code == 404
        monkeypatch.setattr(main, "LIMIT", 10)
        assert client.post("/videos?name=x.mp4", content=data).status_code == 413


def test_queue_worker(tmp_path, monkeypatch):
    from threading import Event

    from celery.contrib.testing.worker import start_worker

    ready = Event()

    def handle_clip(path, output, config):
        run(path, output, config, EmptyModel())
        ready.set()

    monkeypatch.setattr(tasks, "run", handle_clip)
    monkeypatch.setenv("REDIS_URL", "memory://")
    monkeypatch.setitem(tasks.queue.conf, "broker_url", "memory://")
    with TestClient(main.app) as client:
        register(client)
        uploaded = client.post(
            "/videos?name=async.mp4",
            content=make_clip(tmp_path / "async.mp4").read_bytes(),
        ).json()
        url = "/videos/" + uploaded["id"]
        with start_worker(tasks.queue, perform_ping_check=False, pool="solo"):
            assert client.post(url + "/pose").status_code == 202
            assert ready.wait(8)
        assert client.get(url + "/files/run.json").json()["frames"] == 12


def test_queue_offline(tmp_path, monkeypatch):
    def offline(*args):
        raise ConnectionError

    monkeypatch.setattr(tasks.analyze, "delay", offline)
    monkeypatch.setenv("REDIS_URL", "memory://")
    with TestClient(main.app) as client:
        register(client)
        uploaded = client.post(
            "/videos?name=offline.mp4",
            content=make_clip(tmp_path / "offline.mp4").read_bytes(),
        ).json()
        assert client.post("/videos/" + uploaded["id"] + "/pose").status_code == 503
        assert (
            next(c for c in client.get("/videos").json() if c["id"] == uploaded["id"])[
                "status"
            ]
            == "failed"
        )


def register(client):
    from uuid import uuid4

    data = {"email": str(uuid4()) + "@example.org", "password": "Test-password-2026"}
    assert client.post("/auth/register", json=data).status_code == 201
    return data


def test_isolation_and_account(tmp_path):
    with TestClient(main.app) as c:
        assert c.get("/videos").status_code == 401
        account = register(c)
        assert (
            c.post("/auth/profile", json={"name": "Trainer", "hand": "left"}).json()[
                "name"
            ]
            == "Trainer"
        )
        uploaded = c.post(
            "/videos?name=a.mp4&title=Singles",
            content=make_clip(tmp_path / "a.mp4").read_bytes(),
        ).json()
        assert c.get("/videos").json()[0]["title"] == "Singles"
        url = "/videos/" + uploaded["id"]
        assert c.get(url + "/frame?t=0.2").content.startswith(b"\xff\xd8")
        assert c.get(url + "/frame?t=-1").status_code == 422
        assert (
            c.get(url + "/original", headers={"Range": "bytes=0-30"}).status_code == 206
        )
        assert (
            c.post(
                url + "/analysis",
                json={"corners": [[0, 0]] * 4, "side": "near", "day": "2026-12-28"},
            ).status_code
            == 422
        )
        assert c.post("/auth/logout").status_code == 200
        assert c.get("/auth/me").status_code == 401
        register(c)
        assert c.get("/videos").json() == []
        for tail in (
            "/original",
            "/frame?t=0",
            "/analysis/report.json",
            "/files/annotated.mp4",
        ):
            assert c.get(url + tail).status_code == 404
        assert c.post(url + "/pose").status_code == 404
        assert c.delete(url).status_code == 404
        assert c.post("/auth/login", json=account).status_code == 200
        assert c.get("/auth/me").json()["name"] == "Trainer"
        assert c.get("/auth/me").json()["hand"] == "left"
        assert c.delete(url).status_code == 200
        assert c.get(url + "/original").status_code == 404


def test_match_recompute_and_duplicate_delivery(tmp_path, monkeypatch):
    from ai.movement_analysis import report
    from ai.shuttle import overlay, track
    from ai.tracking import extract
    from backend.match import process_match

    def flight(video, out, *args):
        out.write_text(
            "frame,time_s,x,y,score\n"
            + "".join(f"{i},{i / 20},{100 + 5 * i},240,1\n" for i in range(12))
        )

    def people(video, out, *args):
        out.write_text(
            "time_s,near_x_m,near_y_m,far_x_m,far_y_m\n"
            + "".join(f"{i / 20},{1 + i / 20},10,1,3\n" for i in range(12))
        )
        return "fixture"

    monkeypatch.setattr(track, "track", flight)
    monkeypatch.setattr(extract, "extract", people)
    monkeypatch.setattr(report, "detect_events", lambda *_: [])
    monkeypatch.setattr(
        overlay,
        "render",
        lambda src, folder, *args: (folder / "tracked.mp4").write_bytes(
            src.read_bytes()
        ),
    )
    with TestClient(main.app) as c:
        register(c)
        key = c.post(
            "/videos?name=test.mp4",
            content=make_clip(tmp_path / "match.mp4").read_bytes(),
        ).json()["id"]
        url = "/videos/" + key + "/analysis"
        cfg = {
            "day": "2026-12-28",
            "corners": [[50, 20], [550, 20], [550, 320], [50, 320]],
            "side": "near",
            "rallies": [[0, 0.6]],
        }
        assert c.post(url, json=cfg).status_code == 202
        a = c.get("/videos").json()[0]["analysis"]
        assert a["state"] == "done" and a["summary"]["speed_m_s"] == 1
        process_match.run(key, a["version"])
        assert c.get(url + "/tracked.mp4").status_code == 200
        monkeypatch.setattr(track, "track", lambda *_: pytest.fail("cache missed"))
        cfg["landings"] = [
            {"time": 0.5, "pixel": [300, 240], "opponent_hit": 0.1, "outcome": "miss"}
        ]
        assert c.post(url, json=cfg).status_code == 202
        assert c.get(url + "/report.json").json()["landings"][0]["available_s"] == 0.4
        assert c.get("/progress").json()[0]["m_per_min"] == 60
        assert len(c.get("/videos/" + key + "/sessions").json()) == 2
        cfg["responses"] = [{"hit": 0.15, "onset": 0.12, "end": 0.55}]
        assert c.post(url, json=cfg).status_code == 422
        cfg["responses"] = [{"hit": 0.1, "onset": 0.15, "end": 0.55}]
        cfg["recording"] = "fixed"
        assert c.post(url, json=cfg).status_code == 202
        history = c.get("/videos/" + key + "/sessions").json()
        assert len(history) == 3 and history[0]["settings"]["recording"] == "fixed"
        assert history[0]["evidence"][0]["reaction_s"] == 0.05
        assert history[0]["summary"]["tracking"]["near"] == 1
        pair = c.get(url + "/report.json").json()["players"]
        assert pair["A"]["evidence"][0]["reaction_s"] == 0.05
        assert not pair["B"]["evidence"]
        assert (
            c.post(url, json={**cfg, "hits": [0.2], "other_hits": [0.2]}).status_code
            == 422
        )
        cfg.update(
            responses=[], landings=[], switches=[0.3], rallies=[[0, 0.3], [0.3, 0.6]]
        )
        assert c.post(url, json=cfg).status_code == 202
        rallies = c.get(url + "/report.json").json()["rallies"]
        assert [r["speed_m_s"] for r in rallies] == [1, 0]
        rows = list(csv.DictReader(c.get(url + "/trajectory.csv").text.splitlines()))
        assert rows[5]["near_player"] == "A"
        assert rows[6]["near_player"] == "B" and rows[6]["A_x_m"] == rows[6]["far_x"]
        assert c.post(url, json={**cfg, "side": "far"}).status_code == 202
        data = c.get(url + "/report.json").json()
        assert data["players"]["B"]["rallies"] == data["rallies"]
        assert [r["speed_m_s"] for r in data["rallies"]] == [0, 1]
        assert len(c.get("/progress").json()) == 1
        register(c)
        assert c.get("/videos/" + key + "/sessions").status_code == 404
        assert c.get("/progress").json() == []
        assert c.post(url, json=cfg).status_code == 404
