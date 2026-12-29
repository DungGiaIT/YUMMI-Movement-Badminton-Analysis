"""Generate a self-contained review sheet for teacher proposals."""

import base64
import json
from pathlib import Path

import cv2

from ai.training.pilot import DATA, SIDES


def build():
    rows = json.loads((DATA / "proposals/singles.json").read_text())
    samples = {}
    for row in rows:
        key = row["stem"]
        if key not in samples:
            im = cv2.imread(str(DATA / f"images/train/{key}.png"))
            ok, jpeg = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 94])
            if not ok:
                raise ValueError(key)
            samples[key] = {"image": base64.b64encode(jpeg).decode(), "people": {}}
        samples[key]["people"][row["side"]] = row
    if not all(set(f["people"]) == set(SIDES) for f in samples.values()):
        raise ValueError("Need both people")
    template = Path(__file__).with_name("review.html").read_text(encoding="utf8")
    payload = json.dumps(samples, allow_nan=False).replace("<", r"\u003c")
    (DATA / "review.html").write_text(
        template.replace("__SAMPLES__", payload), encoding="utf8"
    )


if __name__ == "__main__":
    build()
