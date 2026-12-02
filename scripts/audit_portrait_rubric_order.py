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


REQUEST_PROFILES = ("ollama-schema-order", "gemini-schema-order")


def reject_non_json_constant(value):
    raise ValueError(f"not a JSON number: {value}")


def normalized_request(raw, arm, profile):
    """Remove only the reviewed swap; retain all other mapping and list order."""
    body = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_non_json_constant)
    if profile == "ollama-schema-order":
        branches = body["format"]["oneOf"]
        is_ok = lambda status: status.get("const") == "ok"
    elif profile == "gemini-schema-order":
        branches = body["generationConfig"]["responseJsonSchema"]["anyOf"]
        is_ok = lambda status: status.get("enum") == ["ok"]
    else:
        raise ValueError("unknown request profile")
    if not isinstance(branches, list):
        raise ValueError("invalid request schema branches")
    ok, = (branch for branch in branches if is_ok(branch["properties"]["status"]))
    props = ok["properties"]
    if not isinstance(props, dict):
        raise ValueError("invalid ok properties")
    order = list(props) if profile == "ollama-schema-order" else ok["propertyOrdering"]
    if (not isinstance(order, list) or len(order) != len(props)
            or set(order) != set(props) or not set(EXPECTED[arm]) <= set(order)):
        raise ValueError("invalid ok property order")
    if tuple(k for k in order if k in EXPECTED[arm]) != EXPECTED[arm]:
        return None
    index_a, index_b = (order.index(key) for key in EXPECTED[arm])
    if arm == "score_first":
        order[index_a], order[index_b] = order[index_b], order[index_a]
    if profile == "ollama-schema-order":
        ok["properties"] = {key: props[key] for key in order}
    else:
        ok["propertyOrdering"] = order
    return json.dumps(body, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def request_state(evidence_request, score_request, profile):
    if profile is None:
        return "unchecked"
    try:
        a = normalized_request(evidence_request, ARMS[0], profile)
        b = normalized_request(score_request, ARMS[1], profile)
    except (ValueError, TypeError, KeyError, AttributeError):
        return "invalid_request"
    if a is None or b is None:
        return "request_order_mismatch"
    if a != b:
        return "other_request_difference"
    return "equivalent_except_order"


def audit(evidence_request, evidence_response, score_request, score_response, *, profile=None):
    receipts = {
        arm: {"request_sha256": sha256(request), **response_receipt(response, arm)}
        for arm, request, response in zip(
            ARMS, (evidence_request, score_request), (evidence_response, score_response)
        )
    }
    request_digests = {r["request_sha256"] for r in receipts.values()}
    request_check = request_state(evidence_request, score_request, profile)
    response_order_contrast = all(r["state"] == "matched" for r in receipts.values())
    return {
        "request_profile": profile,
        "request_state": request_check,
        "response_order_contrast": response_order_contrast,
        "controlled_order_contrast": request_check == "equivalent_except_order"
        and response_order_contrast and len(request_digests) == 2,
        "distinct_request_bytes": len(request_digests) == 2,
        "observed_contrast": len(request_digests) == 2
        and response_order_contrast,
        "arms": receipts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence_request", "evidence_response", "score_request", "score_response"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--request-profile", choices=REQUEST_PROFILES)
    args = parser.parse_args()
    try:
        result = audit(args.evidence_request.read_bytes(), args.evidence_response.read_bytes(),
                       args.score_request.read_bytes(), args.score_response.read_bytes(),
                       profile=args.request_profile)
    except OSError as error:
        parser.exit(2, f"unable to read receipt files: {error}\n")
    print(json.dumps(result))
    exit_metric = "controlled_order_contrast" if args.request_profile else "observed_contrast"
    return 0 if result[exit_metric] else 1


if __name__ == "__main__":
    raise SystemExit(main())
