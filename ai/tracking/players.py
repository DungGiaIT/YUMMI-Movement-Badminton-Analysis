"""Use ByteTrack association and select one on-court identity per half."""

from types import SimpleNamespace

import numpy as np

from ai.homography.court import HALF, LENGTH, WIDTH, project


class Singles:
    def __init__(self, matrix, width, height, fps):
        from ultralytics.trackers.byte_tracker import BYTETracker

        self.tracker = BYTETracker(
            SimpleNamespace(
                track_high_thresh=0.22,
                track_low_thresh=0.1,
                new_track_thresh=0.23,
                track_buffer=round(fps * 0.5),
                match_thresh=0.8,
                fuse_score=True,
            )
        )
        self.matrix = matrix
        self.shape = (height, width)
        self.last = {}

    def step(self, result, t):
        from ultralytics.engine.results import Boxes

        boxes = result.boxes.data.cpu().numpy()
        points = result.keypoints.data.cpu().numpy() if len(boxes) else []
        candidates = []
        for i, b in enumerate(boxes):
            ankles = points[i, 15:17]
            valid = ankles[ankles[:, 2] >= 0.5, :2]
            pixel = (
                valid.mean(axis=0)
                if len(valid)
                else np.array([(b[0] + b[2]) / 2, b[3]])
            )
            x, y = project(self.matrix, [pixel])[0]
            if -0.95 <= x <= WIDTH + 0.95 and -1.3 <= y <= LENGTH + 1.3:
                candidates.append(
                    (i, pixel, np.array([x, y]), "ankle" if len(valid) else "box")
                )
        kept = boxes[[c[0] for c in candidates]]
        tracked = self.tracker.update(Boxes(kept, self.shape))
        ids = {int(row[-1]): int(row[4]) for row in tracked}
        selected = {}
        for j, (i, pixel, xy, method) in enumerate(candidates):
            identity = ids.get(j)
            side = "near" if xy[1] >= HALF else "far"
            score = float(boxes[i, 4])
            if score < 0.22 and identity is None:
                continue
            prior = self.last.get(side)
            if prior and t - prior[0] < 0.45:
                delta = np.linalg.norm(xy - prior[1])
                if delta > 1 + 12 * (t - prior[0]):
                    continue
                score += (
                    0.4 * int(identity is not None and identity == prior[2])
                    - 0.2 * delta
                )
            if side not in selected or score > selected[side][0]:
                selected[side] = (
                    score,
                    (
                        pixel,
                        xy,
                        identity,
                        method,
                        float(boxes[i, 4]),
                        boxes[i, :4],
                        points[i],
                    ),
                )
        for side, (_, data) in selected.items():
            self.last[side] = (t, data[1], data[2])
        return {side: v[1] for side, v in selected.items()}
