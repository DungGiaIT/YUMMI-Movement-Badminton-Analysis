"""Retrieve the public BFMD singles annotation files, without match footage."""

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path("datasets/processed/bfmd_events")
FOLDERS = {
    "shuttle": "1VHsTrlQ4uDE3KSPTGZnsVCLUUT-DSSOv",
    "shots": "1X4kO3QP9JUaUAVvaDQHeXNpjYKsg80F9",
    "court": "1fe9YFm6acu0Zj9dj_Hwc7V7x1IHdJDQF",
}


def fetch(job):
    key, dest, expected = job
    if not dest.exists():
        r = requests.get(
            "https://drive.usercontent.google.com/download",
            params={"id": key, "export": "download"},
            timeout=90,
        )
        r.raise_for_status()
        parsed = r.json()
        if not isinstance(parsed, dict) or expected not in str(parsed)[:600]:
            raise ValueError(dest)
        dest.write_bytes(r.content)
    print(dest, flush=True)


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    matches = list(
        csv.DictReader(Path("datasets/bfmd_matches.csv").read_text().splitlines())
    )
    jobs = []
    for label, folder in FOLDERS.items():
        page = requests.get(
            "https://drive.google.com/drive/folders/" + folder, timeout=30
        )
        files = {
            name: key
            for key, name in re.findall(
                r'data-id="([^"]+)".*?<strong class="DNoYtb">(.*?)</strong>', page.text
            )
        }
        for m in matches:
            name = m["match"]
            key = files[name + ("_court" if label == "court" else "") + ".json"]
            jobs.append((key, ROOT / f"{int(m['id']):02d}_{label}.json", name))
    (ROOT / "files.json").write_text(
        json.dumps({p.name: key for key, p, _ in jobs}, indent=2)
    )
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, jobs))
