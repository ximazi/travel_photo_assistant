"""Prepare a text-only Gemini order preflight request; never makes network calls."""
import argparse
import json
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "assets/schemas/portrait_quality_review.four_axis.schema.json"
ORDERS = {
    "evidence-first": ["version", "status", "evidence_by_axis", "scores", "fatal_flaws"],
    "score-first": ["version", "status", "scores", "evidence_by_axis", "fatal_flaws"],
}
DROP_FOR_WIRE = {"$schema", "allOf", "pattern", "minLength"}
LITERAL_FIELDS = {
    "type", "required", "additionalProperties", "minimum", "maximum", "minItems", "maxItems",
}


def to_wire(node):
    result = {}
    for key, value in node.items():
        if key in DROP_FOR_WIRE:
            continue
        if key == "const":
            if not isinstance(value, str):
                raise ValueError("expected a string const")
            result.update(type="string", enum=[value])
        elif key == "enum":
            result[key] = list(value)
        elif key in ("oneOf", "anyOf"):
            result["anyOf"] = [to_wire(branch) for branch in value]
        elif key == "properties":
            result[key] = {name: to_wire(prop) for name, prop in value.items()}
        elif key == "items":
            result[key] = to_wire(value)
        elif key in LITERAL_FIELDS:
            result[key] = value
        else:
            raise ValueError(f"unreviewed schema keyword: {key}")
    return result


def request_body(project_schema, order):
    branches = project_schema["oneOf"]
    if {b["properties"]["status"]["const"] for b in branches} != {"ok", "abstain"} or len(branches) != 2:
        raise ValueError("expected disjoint ok and abstain branches")
    wire = to_wire(project_schema)
    ok, = (b for b in wire["anyOf"] if b["properties"]["status"]["enum"] == ["ok"])
    if set(ORDERS[order]) != set(ok["properties"]):
        raise ValueError("unexpected ok fields")
    ok["propertyOrdering"] = list(ORDERS[order])
    return {
        "contents": [{"role": "user", "parts": [{"text":
            "This is a synthetic serialization test, not a photo review. "
            "Return the ok branch. Use integer 5 and nonempty dummy region "
            "and observation text for each of the four axes. No fatal flaws."
        }]}],
        "generationConfig": {
            "temperature": 0, "maxOutputTokens": 1024,
            "responseMimeType": "application/json", "responseJsonSchema": wire,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order", choices=ORDERS)
    args = parser.parse_args()
    body = request_body(json.loads(SCHEMA.read_text(encoding="utf-8")), args.order)
    print(json.dumps(body, separators=(",", ":"), ensure_ascii=True))


if __name__ == "__main__":
    main()
