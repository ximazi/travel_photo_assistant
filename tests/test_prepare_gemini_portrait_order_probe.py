import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_gemini_portrait_order_probe import ORDERS, SCHEMA, request_body, to_wire


class GeminiWireTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def test_only_array_changes_on_wire(self):
        first, second = (request_body(self.schema, arm) for arm in ORDERS)
        self.assertNotEqual(json.dumps(first), json.dumps(second))
        for req, arm in zip((first, second), ORDERS):
            wire = req["generationConfig"]["responseJsonSchema"]
            self.assertEqual(wire["anyOf"][0].pop("propertyOrdering"), ORDERS[arm])
        self.assertEqual(first, second)

    def test_source_is_not_mutated_and_checks_remain_external(self):
        pinned = copy.deepcopy(self.schema)
        req = request_body(self.schema, "score-first")
        self.assertEqual(pinned, self.schema)
        wire = req["generationConfig"]["responseJsonSchema"]
        ok, abstain = wire["anyOf"]
        self.assertEqual(ok["properties"]["status"]["enum"], ["ok"])
        self.assertEqual(abstain["properties"]["status"]["enum"], ["abstain"])
        self.assertEqual(ok["properties"]["evidence_by_axis"]["type"], "object")
        self.assertEqual(set(ok["properties"]["evidence_by_axis"]["required"]),
                         {"portrait", "composition", "lighting", "vibe"})
        self.assertIs(ok["additionalProperties"], False)
        self.assertNotIn("allOf", ok)
        self.assertIn("allOf", self.schema["oneOf"][0])

    def test_offline_fixture_text_only(self):
        payload = request_body(self.schema, "evidence-first")
        self.assertEqual(set(payload["contents"][0]["parts"][0]), {"text"})
        self.assertEqual(payload["generationConfig"]["responseMimeType"], "application/json")
        self.assertNotIn("responseSchema", payload["generationConfig"])

    def test_unknown_schema_changes_are_not_silently_accepted(self):
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            to_wire({"not": {"type": "integer"}})
