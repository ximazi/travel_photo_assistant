"""Offline research gate for region evidence. Not a pixel or aesthetic validator."""

import argparse
import json
import re
import unicodedata
from pathlib import Path

CUES = {
    "real_person_detail": "verified_person",
    "fabricated_material_or_support": "not_person",
    "visibly_empty": "not_person",
    "insufficient_detail": "uncertain",
}
LOCATIONS = {
    "top_left", "top_center", "top_right",
    "middle_left", "center", "middle_right",
    "bottom_left", "bottom_center", "bottom_right", "whole_crop",
}


def normalized(text):
    return "_".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


PLACEHOLDERS = frozenset(map(normalized, [
    *CUES, *CUES.values(), *LOCATIONS,
    "n/a", "none", "unknown", "unclear", "not sure",
    "no evidence", "insufficient evidence", "cannot tell", "cannot determine",
]))


def audit(obj):
    """Check the visible evidence contract; never claim that the pixels support it."""
    def fail(reason):
        return {"state": "invalid", "reason": reason}

    if not isinstance(obj, dict) or set(obj) != {"evidence", "location", "cue_type"}:
        return fail("unexpected_fields")
    if list(obj) != ["evidence", "location", "cue_type"]:
        return fail("unexpected_order")
    evidence, location, cue = obj["evidence"], obj["location"], obj["cue_type"]
    if not isinstance(cue, str) or cue not in CUES:
        return fail("invalid_cue")
    if not isinstance(location, str) or location not in LOCATIONS:
        return fail("invalid_location")
    if not isinstance(evidence, str):
        return fail("invalid_evidence")
    evidence = evidence.strip()
    key = normalized(evidence)
    if not key or key in PLACEHOLDERS:
        return fail("placeholder_evidence")
    # English-only diagnostic. Closed sentences avoid obvious length-cap truncation.
    # This is a syntax check only; even well-formed text can hallucinate.
    if not 5 <= len(key.split("_")) <= 20 or len(evidence) >= 200 or not evidence.endswith("."):
        return fail("incomplete_or_overlong_evidence")
    if location == "whole_crop" and cue in {"real_person_detail", "fabricated_material_or_support"}:
        return fail("nonlocal_evidence")
    return {
        "state": "needs_visual_review",
        "proposed_decision": CUES[cue],
        "location": location,
        "evidence": evidence,
    }


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_path", type=Path)
    args = parser.parse_args()
    try:
        obj = json.loads(args.json_path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
        result = audit(obj)
    except (OSError, UnicodeError, ValueError, RecursionError):
        result = {"state": "invalid", "reason": "unreadable_or_invalid_json"}
    print(json.dumps(result, ensure_ascii=False))
    return 2 if result["state"] == "invalid" else 0


if __name__ == "__main__":
    raise SystemExit(main())
