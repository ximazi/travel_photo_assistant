import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_score_portrait_rubric_four import review, VERSION
from audit_portrait_rubric_order import audit, sha256


def outputs():
    result = review()
    first = json.dumps(result).encode()
    control = dict(result)
    control["evidence_by_axis"] = control.pop("evidence_by_axis")
    return first, json.dumps(control).encode()


def requests():
    return b'{"evidence_by_axis":{},"scores":{}}', b'{"scores":{},"evidence_by_axis":{}}'


class OutputOrderTests(unittest.TestCase):
    def test_contrast_with_distinct_wire_order(self):
        er, sr = requests()
        ev, sc = outputs()
        self.assertEqual(json.loads(er), json.loads(sr))
        self.assertNotEqual(sha256(er), sha256(sr))
        self.assertTrue(audit(er, ev, sr, sc)["observed_contrast"])

    def test_same_response_order_fails_in_both_directions(self):
        er, sr = requests()
        for raw in outputs():
            result = audit(er, raw, sr, raw)
            self.assertFalse(result["observed_contrast"])
            self.assertIn("order_mismatch", {a["state"] for a in result["arms"].values()})

    def test_identical_request_bytes_fail(self):
        ev, sc = outputs()
        result = audit(b"a", ev, b"a", sc)
        self.assertFalse(result["observed_contrast"])
        self.assertFalse(result["distinct_request_bytes"])

    def test_invalid_and_abstain_remain_in_receipts(self):
        abstain = json.dumps({"version": VERSION, "status": "abstain",
                              "reason": "no one visible"}).encode()
        for bad in (b'{"status":"ok","status":"ok"}', b'\xff', b'{}'):
            result = audit(b"a", bad, b"b", abstain)
            self.assertFalse(result["observed_contrast"])
            self.assertEqual(result["arms"]["evidence_first"]["state"], "invalid")
            self.assertEqual(result["arms"]["score_first"]["state"], "abstain")

    def test_cli_uses_raw_files_and_exit_status(self):
        cli = Path(__file__).resolve().parents[1] / "scripts/audit_portrait_rubric_order.py"
        er, sr = requests()
        ev, sc = outputs()
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / str(i) for i in range(4)]
            for p, data in zip(paths, (er, ev, sr, sc)):
                p.write_bytes(data)
            cmd = [sys.executable, str(cli), *map(str, paths)]
            run = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertTrue(json.loads(run.stdout)["observed_contrast"])
            paths[-1].write_bytes(ev)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)


class RequestEquivalenceTests(unittest.TestCase):
    def bodies(self, profile):
        base = json.loads((Path(__file__).resolve().parents[1] /
                           "assets/schemas/portrait_quality_review.four_axis.schema.json")
                          .read_text(encoding="utf-8"))
        if profile == "gemini-schema-order":
            from prepare_gemini_portrait_order_probe import request_body
            return [request_body(base, order) for order in ("evidence-first", "score-first")]
        import copy
        other = copy.deepcopy(base)
        ok, = (b for b in other["oneOf"] if b["properties"]["status"]["const"] == "ok")
        props = ok["properties"]
        keys = list(props)
        a, b = keys.index("evidence_by_axis"), keys.index("scores")
        keys[a], keys[b] = keys[b], keys[a]
        ok["properties"] = {k: props[k] for k in keys}
        return [{"model": "local-dev", "format": schema, "options": {"temperature": 0},
                 "messages": [{"role": "user", "images": ["mock-base64"]}]}
                for schema in (base, other)]

    def result(self, pair, profile):
        ev, sc = outputs()
        e, s = [x if isinstance(x, bytes) else json.dumps(x, indent=2).encode() for x in pair]
        return audit(e, ev, s, sc, profile=profile)

    def test_controls_for_both_native_profiles(self):
        for profile in ("ollama-schema-order", "gemini-schema-order"):
            pair = self.bodies(profile)
            with self.subTest(profile=profile):
                self.assertTrue(self.result(pair, profile)["controlled_order_contrast"])
                self.assertEqual(self.result(pair[::-1], profile)["request_state"],
                                 "request_order_mismatch")

    def test_fails_on_temperature_photo_and_array_drift(self):
        for field in ("temperature", "images", "messages"):
            pair = self.bodies("ollama-schema-order")
            for b in pair:
                b["messages"].append({"role": "system", "content": "unchanged"})
            if field == "temperature":
                pair[1]["options"]["temperature"] = 1
            elif field == "images":
                pair[1]["messages"][0]["images"][0] = "different-mock-image"
            else:
                pair[1]["messages"].reverse()
            result = self.result(pair, "ollama-schema-order")
            self.assertTrue(result["response_order_contrast"])
            self.assertFalse(result["controlled_order_contrast"])
            self.assertEqual(result["request_state"], "other_request_difference")

    def test_rejects_duplicate_nonfinite_or_unrelated_requests(self):
        for bad in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{}'):
            pair = self.bodies("ollama-schema-order")
            pair[1] = bad
            self.assertEqual(self.result(pair, "ollama-schema-order")["request_state"],
                             "invalid_request")

    def test_legacy_output_contrast_does_not_claim_request_control(self):
        result = self.result(requests(), None)
        self.assertEqual(result["request_state"], "unchecked")
        self.assertTrue(result["observed_contrast"])
        self.assertFalse(result["controlled_order_contrast"])

    def test_gemini_changed_text_fails_strict_cli_despite_valid_response_order(self):
        pair = self.bodies("gemini-schema-order")
        pair[1]["contents"][0]["parts"][0]["text"] = "changed"
        ev, sc = outputs()
        with tempfile.TemporaryDirectory() as d:
            files = [Path(d) / str(i) for i in range(4)]
            for p, data in zip(files, (json.dumps(pair[0]).encode(), ev,
                                       json.dumps(pair[1]).encode(), sc)):
                p.write_bytes(data)
            cli = Path(__file__).resolve().parents[1] / "scripts/audit_portrait_rubric_order.py"
            run = subprocess.run([sys.executable, str(cli), *map(str, files),
                                  "--request-profile", "gemini-schema-order"],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            result = json.loads(run.stdout)
            self.assertTrue(result["response_order_contrast"])
            self.assertEqual(result["request_state"], "other_request_difference")
