"""Validate one four-axis portrait review and compute its weighted total. Offline."""
import argparse
import json
from pathlib import Path

VERSION = "portrait-rubric-four-v0.1"
WEIGHTS = {"portrait": 35, "composition": 30, "lighting": 20, "vibe": 15}
FLAWS = {"background_photobomber", "underexposed_face"}


def exact_keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError(f"expected fields: {', '.join(expected)}")


def nonblank(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonblank text")


def evaluate(review):
    if not isinstance(review, dict) or review.get("version") != VERSION:
        raise ValueError("unsupported review version")
    status = review.get("status")
    if status == "abstain":
        exact_keys(review, ("version", "status", "reason"))
        nonblank(review["reason"])
        return {"version": VERSION, "status": status, "weighted_total": None}
    if status != "ok":
        raise ValueError("invalid status")
    exact_keys(review, ("version", "status", "evidence_by_axis", "scores", "fatal_flaws"))
    evidence, scores = review["evidence_by_axis"], review["scores"]
    exact_keys(evidence, WEIGHTS)
    exact_keys(scores, WEIGHTS)
    missing = []
    hundredths = 0
    for axis, weight in WEIGHTS.items():
        grade = scores[axis]
        item = evidence[axis]
        exact_keys(item, ("region", "observation"))
        nonblank(item["observation"])
        if grade is None:
            if item["region"] is not None:
                raise ValueError("unassessable axis requires null region")
            missing.append(axis)
        else:
            if type(grade) is not int or not 0 <= grade <= 10:
                raise ValueError("score must be null or integer 0-10")
            nonblank(item["region"])
            hundredths += grade * weight
    flaws = review["fatal_flaws"]
    if not isinstance(flaws, list):
        raise ValueError("fatal_flaws must be a list")
    seen = set()
    for item in flaws:
        exact_keys(item, ("code", "region", "observation"))
        code = item["code"]
        if not isinstance(code, str) or code not in FLAWS or code in seen:
            raise ValueError("unknown or duplicate flaw code")
        seen.add(code)
        nonblank(item["region"])
        nonblank(item["observation"])
    return {
        "version": VERSION, "status": status,
        "weighted_total": None if missing else hundredths / 100,
        "unassessable_axes": missing,
    }


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()
    try:
        response = json.loads(args.review.read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_object)
        result = evaluate(response)
    except (ValueError, OSError) as error:
        parser.exit(2, f"invalid review: {error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
}
