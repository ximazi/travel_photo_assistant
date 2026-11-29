"""Audit the serialized output-order contrast for a matched four-axis A/B pair."""
import argparse
import hashlib
import json
from pathlib import Path

from score_portrait_rubric_four import evaluate, unique_object

ARMS = ("evidence_first", "score_first")
EXPECTED = {
    "evidence_first": ("evidence_by_axis", "scores"),
    "score_first": ("scores", "evidence_by_axis"),
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def response_receipt(raw, arm):
    receipt = {"response_sha256": sha256(raw), "observed_order": None}
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        result = evaluate(parsed)
    except ValueError:
        return {**receipt, "state": "invalid"}
    if result["status"] == "abstain":
        return {**receipt, "state": "abstain"}
    order = tuple(field for field in parsed if field in EXPECTED[arm])
    return {
        **receipt, "observed_order": list(order),
        "state": "matched" if order == EXPECTED[arm] else "order_mismatch",
    }


def audit(evidence_request, evidence_response, score_request, score_response):
    receipts = {
        arm: {"request_sha256": sha256(request), **response_receipt(response, arm)}
        for arm, request, response in zip(
            ARMS, (evidence_request, score_request), (evidence_response, score_response)
        )
    }
    request_digests = {r["request_sha256"] for r in receipts.values()}
    return {
        "distinct_request_bytes": len(request_digests) == 2,
        "observed_contrast": len(request_digests) == 2
        and all(r["state"] == "matched" for r in receipts.values()),
        "arms": receipts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence_request", "evidence_response", "score_request", "score_response"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        result = audit(args.evidence_request.read_bytes(), args.evidence_response.read_bytes(),
                       args.score_request.read_bytes(), args.score_response.read_bytes())
    except OSError as error:
        parser.exit(2, f"unable to read receipt files: {error}\n")
    print(json.dumps(result))
    return 0 if result["observed_contrast"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
