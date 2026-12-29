import numpy as np
import pytest
import torch

from ai.training.compare import matched
from ai.training.distill import targets
from ai.training.head import batch
from ai.training.pilot import SIDES, bbox, xyxy


def test_percent_box_roundtrip():
    label = bbox({"x": 25, "y": 10, "width": 10, "height": 50})
    np.testing.assert_allclose(xyxy(label, 1280, 720), [320, 72, 448, 432])
    with pytest.raises(ValueError):
        bbox({"x": 95, "y": 10, "width": 10, "height": 50})


def test_one_prediction_cannot_cover_two_players():
    b = [1, 2, 10, 20]
    assert len(matched([np.array(b), np.array(b)], np.array([b]))) == 1
    assert matched([np.array(b)], np.array([[100, 100, 120, 120]])) == {}
    assert matched([np.array(b)], []) == {}


def test_teacher_coordinates_mask_and_letterbox():
    points = [[30, 60, 0.75], [90, 120, 0.9]] + [[20, 40, 0.5]] * 15
    row = {"keypoints": points, "bbox": [10, 10, 80, 80]}
    tensor = targets(
        ["a"], {("a", SIDES[0]): row, ("a", SIDES[1]): {"keypoints": None}}, "cpu"
    )
    torch.testing.assert_close(tensor[0, 0, 0], torch.tensor([15, 42, 0.75]))
    assert tensor[0, 0, 1, 2] == 0
    assert tensor[0, 1].count_nonzero() == 0
    points[0][2] = float("nan")
    with pytest.raises(ValueError):
        targets(["a"], {("a", SIDES[0]): row}, "cpu")


def test_input_padding(tmp_path, monkeypatch):
    import cv2

    from ai.training import head

    monkeypatch.setattr(head, "DATA", tmp_path)
    for sub in ("images", "labels"):
        (tmp_path / sub / "train").mkdir(parents=True)
    cv2.imwrite(
        str(tmp_path / "images/train/example.png"),
        np.zeros((720, 1280, 3), dtype=np.uint8),
    )
    (tmp_path / "labels/train/example.txt").write_text("0 .5 .5 .3 .5\n0 .2 .3 .1 .3\n")
    images, labels = batch(["example"], "cpu")
    assert images.shape == (1, 3, 384, 640)
    assert labels["bboxes"][0, 1] == 0.5
    assert labels["bboxes"][0, 3] == 0.5 * 360 / 384
    assert images[0, 0, 11, 0] > 0 and images[0, 0, 12, 0] == 0
