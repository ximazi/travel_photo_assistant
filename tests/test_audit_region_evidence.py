import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_region_evidence.py"
spec = importlib.util.spec_from_file_location("audit_region_evidence", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def receipt(evidence="A bundle of twigs extends from the tied sleeve.", location="top_right",
            cue="fabricated_material_or_support"):
    return {"evidence": evidence, "location": location, "cue_type": cue}


class EvidenceTests(unittest.TestCase):
    def test_structured_does_not_mean_grounded(self):
        result = module.audit(receipt())
        self.assertEqual(result["state"], "needs_visual_review")
        self.assertEqual(result["proposed_decision"], "not_person")

    def test_all_observed_enum_placeholders_fail_even_with_location(self):
        for cue in module.CUES:
            for evidence in (cue, cue.replace("_", " ").upper() + "."):
                with self.subTest(evidence=evidence):
                    self.assertEqual(module.audit(receipt(evidence, cue=cue))["reason"], "placeholder_evidence")

    def test_empty_placeholder(self):
        for evidence in ("", "   ", "N/A.", "Unknown."):
            self.assertEqual(module.audit(receipt(evidence))["reason"], "placeholder_evidence")

    def test_nonstring_fields(self):
        for key in ("location", "evidence", "cue_type"):
            obj = receipt()
            obj[key] = []
            self.assertEqual(module.audit(obj)["state"], "invalid")

    def test_no_unsolicited_score(self):
        obj = {**receipt(), "decision": "verified_person", "score": 7}
        self.assertEqual(module.audit(obj)["reason"], "unexpected_fields")

    def test_raw_order(self):
        self.assertEqual(module.audit(dict(reversed(list(receipt().items()))))["reason"], "unexpected_order")

    def test_truncated_evidence(self):
        self.assertEqual(module.audit(receipt("The narrow shape at the upper edge appears"))["reason"],
                         "incomplete_or_overlong_evidence")

    def test_location_for_decisive_figure_cues(self):
        self.assertEqual(module.audit(receipt(location="whole_crop"))["reason"], "nonlocal_evidence")

    def test_limited_visibility_is_not_absence(self):
        result = module.audit(receipt("Blur hides the material and the crop ends before the feet.",
                                      "whole_crop", "insufficient_detail"))
        self.assertEqual(result["proposed_decision"], "uncertain")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "evidence.json"
            for raw, exit_code in [(json.dumps(receipt()), 0), ('{"evidence":"abc","evidence":"def"}', 2)]:
                p.write_text(raw, encoding="utf8")
                proc = subprocess.run([sys.executable, str(SCRIPT), str(p)], capture_output=True, text=True)
                self.assertEqual(proc.returncode, exit_code)
                self.assertIn("state", json.loads(proc.stdout))


if __name__ == "__main__":
    unittest.main()
