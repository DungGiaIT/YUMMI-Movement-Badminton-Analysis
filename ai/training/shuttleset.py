"""Download pinned stroke annotations only. Preserve the source coordinate frame."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

REV = "45517f7d4cb936b03f3eabf939cc7959d39226fe"
REPO = "wywyWang/CoachAI-Projects"
ROOT = Path("datasets/processed/shuttleset")


def fetch(item):
    name = item["path"]
    path = ROOT / Path(name).relative_to("ShuttleSet/set")
    path.parent.mkdir(exist_ok=True, parents=True)
    for attempt in range(4):
        try:
            if path.exists():
                data = path.read_bytes()
            else:
                r = requests.get(
                    f"https://raw.githubusercontent.com/{REPO}/{REV}/{name}", timeout=40
                )
                r.raise_for_status()
                data = r.content
            digest = hashlib.sha1(
                f"blob {len(data)}\0".encode() + data, usedforsecurity=False
            ).hexdigest()
            if digest != item["sha"]:
                raise ValueError(f"Mismatch: {path}")
            if not path.exists():
                path.write_bytes(data)
            return path
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def prepare():
    r = requests.get(
        f"https://api.github.com/repos/{REPO}/git/trees/{REV}?recursive=1", timeout=30
    )
    r.raise_for_status()
    items = [
        i
        for i in r.json()["tree"]
        if i["path"].startswith("ShuttleSet/set/") and i["path"].endswith(".csv")
    ]
    if len(items) != 106:
        raise ValueError("Incomplete file list")
    with ThreadPoolExecutor(5) as pool:
        files = list(pool.map(fetch, items))
    matches = pd.read_csv(ROOT / "match.csv").set_index("video")
    sets = []
    for file in files:
        if file.parent == ROOT:
            continue
        rows = pd.read_csv(file)
        rows["match_id"] = int(matches.loc[file.parent.name, "id"])
        rows["set_id"] = int(file.stem[-1])
        sets.append(rows)
    df = pd.concat(sets, ignore_index=True)
    keys = ["match_id", "set_id", "rally"]
    df.to_csv(ROOT / "strokes.csv", index=False)
    usable = df.dropna(
        subset=[
            *keys,
            "frame_num",
            "type",
            "player_location_x",
            "player_location_y",
            "opponent_location_x",
            "opponent_location_y",
        ]
    )
    usable.groupby(
        ["type", "player_location_area", "opponent_location_area"], dropna=False
    ).size().rename("count").to_csv(ROOT / "context.csv")
    summary = {
        "revision": REV,
        "matches": int(df.match_id.nunique()),
        "sets": len(sets),
        "rows": len(df),
        "rallies": df.groupby(keys).ngroups,
        "both_positions_and_type": len(usable),
    }
    print(summary)
    (ROOT / "audit.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    prepare()
