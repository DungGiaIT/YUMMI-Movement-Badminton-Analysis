"""Compare two independently submitted reviews, keeping abstentions explicit."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, confusion_matrix, f1_score

LABELS = ("Good", "Acceptable", "Needs Improvement", "Uncertain")


def evaluate(rows):
    by_segment = {}
    raters = set()
    for row in rows:
        key = (row["segment_id"], row["criterion"])
        rater = row["rater_id"]
        ratings = by_segment.setdefault(key, {})
        if (
            not all(str(v).strip() for v in (*key, rater, row["reason"]))
            or row["label"] not in LABELS
            or rater in ratings
        ):
            raise ValueError("Invalid or duplicate expert rating")
        ratings[rater] = row["label"]
        raters.add(rater)
    if len(raters) != 2:
        return {"status": "need_two_reviewers", "ratings": len(rows)}
    a, b = sorted(raters)
    pairs = [(r[a], r[b]) for r in by_segment.values() if a in r and b in r]
    usable = [pair for pair in pairs if "Uncertain" not in pair]
    result = {
        "raters": [a, b],
        "paired": len(pairs),
        "unpaired": len(by_segment) - len(pairs),
        "abstentions": len(pairs) - len(usable),
        "labels": LABELS[:3],
    }
    if not usable:
        return {**result, "status": "no_decisive_pairs"}
    x, y = zip(*usable, strict=True)
    result["agreement"] = float(np.mean(np.array(x) == y))
    result["kappa"] = float(cohen_kappa_score(x, y)) if len(set(x + y)) > 1 else None
    result["confusion"] = confusion_matrix(x, y, labels=LABELS[:3]).tolist()
    result["reviewer_macro_f1"] = (
        float(f1_score(x, y, labels=LABELS[:3], average="macro", zero_division=0))
        if set(x + y) == set(LABELS[:3])
        else None
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "ratings",
        type=Path,
        nargs="?",
        default=Path("datasets/annotations/ratings.csv"),
    )
    with parser.parse_args().ratings.open(encoding="utf-8-sig") as file:
        print(json.dumps(evaluate(list(csv.DictReader(file))), indent=2))
