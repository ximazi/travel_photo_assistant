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
