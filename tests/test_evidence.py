from types import SimpleNamespace

import pytest

from ai.homography.court import court
from ai.tracking.players import Singles
from experiments.expert_agreement import evaluate


def test_separate_reviews_and_abstention():
    rows = [
        {
            "segment_id": str(i),
            "criterion": "base",
            "reason": "review",
            "label": label,
            "rater_id": rater,
        }
        for i, label in enumerate(
            ["Good", "Needs Improvement", "Acceptable", "Uncertain"]
        )
        for rater in ("A", "B")
    ]
    assert evaluate([])["status"] == "need_two_reviewers"
    result = evaluate(rows)
    assert result["paired"] == 4 and result["abstentions"] == 1 and result["kappa"] == 1
    with pytest.raises(ValueError):
        evaluate(rows + [rows[0]])


def test_court_tracking_spectator_overlap_gap():
    import torch

    matrix = court([[100, 50], [500, 50], [500, 350], [100, 350]], 640, 360)
    tracker = Singles(matrix, 640, 360, 30)

    def frame(t, boxes):
        b = torch.tensor(boxes, dtype=torch.float32).reshape(-1, 6)
        joints = torch.zeros(len(b), 17, 3)
        return tracker.step(
            SimpleNamespace(
                boxes=SimpleNamespace(data=b), keypoints=SimpleNamespace(data=joints)
            ),
            t,
        )

    near = [210, 100, 300, 290, 0.95, 0]
    far = [222, 70, 280, 135, 0.91, 0]
    spectator = [600, 15, 635, 175, 0.99, 0]
    first = frame(0, [near, far, spectator])
    assert set(first) == {"near", "far"}
    assert set(frame(1 / 30, [near, spectator])) == {"near"}
    back = frame(2 / 30, [far, near])
    assert back["far"][2] == first["far"][2] and back["near"][2] == first["near"][2]
    assert frame(3 / 30, []) == {}
    assert "near" not in frame(4 / 30, [[415, 70, 495, 310, 0.99, 0]])
