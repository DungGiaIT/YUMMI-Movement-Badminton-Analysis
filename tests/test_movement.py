import numpy as np
import pytest

from ai.comparison.sessions import by_duration, trend
from ai.homography.court import court, project, zone
from ai.movement_analysis.evidence import assess, gaps
from ai.movement_analysis.metrics import aggregate, landing, metrics
from ai.movement_analysis.report import missing_intervals
from ai.rally_segmentation.forest import intervals
from ai.rally_segmentation.segments import suggest
from ai.shuttle.overlay import markers
from ai.smoothing.path import smooth
from ai.training.train_events import score

CORNERS = [[50, 20], [550, 20], [550, 320], [50, 320]]


def test_replay_short_occlusion_only():
    xy = np.zeros((20, 2))
    xy[2:5] = np.nan
    xy[7:18] = np.nan
    assert missing_intervals(np.arange(20) / 30, xy) == [[2 / 30, 4 / 30]]


def test_reaction_recovery_and_occlusion():
    t = np.arange(12) / 10
    p = np.column_stack([t, np.full(len(t), 10)])
    seen = np.ones(len(t), bool)
    cfg = {
        "hits": [0],
        "responses": [{"hit": 0.5, "onset": 0.6, "end": 1.1}],
        "base": [0.3, 10],
        "radius": 0.05,
    }
    r = {"start": 0, "end": 1.2}
    row = assess(r, t, p, seen, cfg)[0]
    assert row["base"] == "returned" and row["reaction_s"] == 0.1
    assert row["directness_pct"] == 100 and row["label"] == "Uncertain"
    seen[[3, 7]] = False
    assert gaps(t, seen) == [[0.3, 0.4], [0.7, 0.8]]
    missing = assess(r, t, p, seen, cfg)[0]
    assert missing["base"] == "unknown" and missing["directness_pct"] is None
    cfg["responses"][0]["onset"] = None
    assert assess(r, t, p, seen, cfg)[0]["reaction_s"] is None
    assert not metrics(t, p, seen, 0, 1.2, [0.7, 10], 0.05, [0], [0.5])["returns"]


def test_rally_forest_intervals():
    t = np.arange(30) / 10
    p = np.zeros(30)
    p[:9] = 1
    p[3] = 0
    p[20:] = 1
    assert intervals(t, p, 0.5, 3) == [[0, 0.9], [2, 3]]


def test_contact_edit_in_missing_frame():
    r = {
        "events": [{"kind": "bounce", "frame": 1, "pixel": [75, 90]}],
        "landings": [
            {"time": 0.19, "pixel": [78, 95], "projected_m": [1, 10], "gap_m": 2.1}
        ],
    }
    result = markers(r, [0, 0.1, 0.2, 0.3])
    assert list(result) == [2]
    assert result[2][0] == [78, 95] and "2.10" in result[2][1]


def test_projection_and_orientation():
    h = court(CORNERS, 640, 360)
    np.testing.assert_allclose(project(h, [[300, 170]]), [[2.59, 6.7]], atol=1e-6)
    assert zone([1, 10], "near") == zone([4.18, 3.4], "far")
    assert zone([1, 3], "near") == "sân đối thủ"
    with pytest.raises(ValueError):
        court(CORNERS[::-1], 640, 360)


def test_confirmed_contact_and_missing_player():
    t = np.arange(5) / 10
    near = np.column_stack([1 + t, np.full(5, 10.0)])
    args = (np.eye(3), [1, 10], 0.4, t, {"near": near}, "near")
    assert landing(*args)["gap_m"] is None
    m = landing(*args, True, 0)
    assert m["closing_m"] == -0.4 and m["available_s"] == 0.4
    near[2] = np.nan
    assert landing(*args, True, 0)["closing_m"] is None
    assert (
        landing(np.eye(3), [1, 3], 0.4, t, {"near": near}, "near", True, 0)["gap_m"]
        is None
    )


def test_motion_time_and_recovery():
    t = np.arange(11) / 10
    p = np.column_stack([1 + t, np.full(11, 10.0)])
    p[1] = np.nan
    p[6:9] = np.nan
    path, obs = smooth(t, p)
    assert not obs[1] and path[1, 0] == pytest.approx(1.1)
    assert np.isnan(path[6:9]).all()
    r = metrics(t, path, obs, 0, 1.1, [1.4, 10], 0.05, [0, 0.5])
    assert r["returns"] == [{"hit": 0, "return_s": 0.4}]
    assert r["speed_m_s"] == 1 and r["valid_s"] == 0.6
    assert np.sum(r["heat"]) == pytest.approx(0.6)
    assert aggregate([r])["m_per_min"] == 60
    assert by_duration([r])["<5 s"]["n"] == 1
    assert aggregate([])["speed_m_s"] is None


def test_weekly_weighted_comparison():
    rows = [
        ("2026-12-28", {"valid_s": 60, "distance_m": 100}),
        ("2027-01-01", {"valid_s": 30, "distance_m": 20}),
    ]
    assert trend(rows, "week")[0]["m_per_min"] == 80
    assert len(trend(rows, "month")) == 2


def test_rally_idle_and_rolling():
    t = np.arange(80) / 20
    xy = np.column_stack([t / 5, t / 6])
    xy[20:50] = np.nan
    assert suggest(t, xy, [{"kind": "bounce", "frame": 65}]) == [[0, 1], [2.5, 3.3]]
    assert suggest(t, np.zeros_like(xy), []) == []
    assert score([(4, 0.9), (6, 0.9)], [5]).tolist() == [1, 2, 1, 1]
