"""Measure 0.2s forecast residuals against projected box bottoms, not ground truth feet."""

import json
from pathlib import Path

import cv2
import joblib
import numpy as np
import pandas as pd

from ai.homography.court import project
from ai.training.fetch_events import ROOT


def measure():
    kit = Path("results/kit28/results")
    model = joblib.load(kit / "gap_model.joblib")
    samples = pd.read_csv(kit / "samples.csv")
    matches = pd.read_csv(kit / "matches.csv").set_index("id")
    rows = []
    for n in (10, 11, 12):
        d = json.loads((ROOT / f"{n:02}_court.json").read_bytes())
        if d["match_name"] != matches.loc[n, "match"]:
            raise ValueError("Mismatched session")
        boundary = np.float32(
            [
                d["court"][k]
                for k in ("top_left", "top_right", "bottom_right", "bottom_left")
            ]
        )
        matrix = cv2.getPerspectiveTransform(
            boundary, np.float32([[0, 0], [6.1, 0], [6.1, 13.4], [0, 13.4]])
        )
        scale = np.array([d["resolution"][k] for k in ("width", "height")]) / 100
        s = samples[samples.match == n]
        xy = s[["x", "y"]].to_numpy()
        target = project(matrix, (xy + s[["dx", "dy"]].to_numpy()) * scale)
        for method, offset in [
            ("hold", 0),
            ("extrapolate", s[["dx1", "dy1"]].to_numpy()),
            ("forest", model.predict(s[model.feature_names_in_])),
        ]:
            error = np.linalg.norm(
                project(matrix, (xy + offset) * scale) - target, axis=1
            )
            rows.append(
                pd.DataFrame(
                    {
                        "method": method,
                        "side": np.where(s.top == 1, "far", "near"),
                        "error": error,
                    }
                )
            )
    df = pd.concat(rows, ignore_index=True)
    result = df.groupby(["method", "side"]).error.agg(
        count="size", mean_m="mean", rmse_m=lambda e: np.sqrt(np.mean(e**2))
    )
    result.to_csv("results/assessment/forecast.csv")
    print(result)


if __name__ == "__main__":
    measure()
