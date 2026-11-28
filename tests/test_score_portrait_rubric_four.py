import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from score_portrait_rubric_four import VERSION, WEIGHTS, evaluate, unique_object


def review():
    return {
        "version": VERSION, "status": "ok",
        "evidence_by_axis": {
            key: {"region": "center", "observation": "visible detail"} for key in WEIGHTS
        },
        "scores": dict(zip(WEIGHTS, (7, 6, 6, 8))),
        "fatal_flaws": [],
    }


class FourAxisRubricTests(unittest.TestCase):
    def test_weighting_example(self):
        self.assertEqual(evaluate(review())["weighted_total"], 6.65)

    def test_each_weight(self):
        for key, weight in WEIGHTS.items():
            r = review()
            r["scores"] = dict.fromkeys(WEIGHTS, 0)
            r["scores"][key] = 10
            self.assertEqual(evaluate(r)["weighted_total"], weight / 10)

    def test_unknown_is_not_zero(self):
        r = review()
        r["scores"]["portrait"] = None
        r["evidence_by_axis"]["portrait"]["region"] = None
        self.assertIsNone(evaluate(r)["weighted_total"])
        self.assertEqual(evaluate(r)["unassessable_axes"], ["portrait"])
        r["scores"]["portrait"] = 0
        r["evidence_by_axis"]["portrait"]["region"] = "center"
        self.assertEqual(evaluate(r)["weighted_total"], 4.20)

    def test_abstain(self):
        self.assertIsNone(evaluate({"version": VERSION, "status": "abstain",
                                    "reason": "No person visible"})["weighted_total"])

    def test_rejects_bad_score(self):
        for grade in (-1, 11, True, 7.0, "7"):
            with self.subTest(grade=grade), self.assertRaises(ValueError):
                r = review()
                r["scores"]["portrait"] = grade
                evaluate(r)

    def test_rejects_missing_or_mismatched_evidence(self):
        for grade, region, note in [(7, None, "x"), (None, "center", "x"),
                                    (7, "center", " "), (None, None, "")]:
            with self.subTest(grade=grade, region=region, note=note):
                r = review()
                r["scores"]["portrait"] = grade
                r["evidence_by_axis"]["portrait"] = {"region": region, "observation": note}
                with self.assertRaises(ValueError):
                    evaluate(r)

    def test_flags_are_not_a_second_deduction(self):
        r = review()
        r["fatal_flaws"] = [{"code": "underexposed_face", "region": "center",
                             "observation": "Shadows obscure the needed expression"}]
        self.assertEqual(evaluate(r)["weighted_total"], 6.65)
        r["fatal_flaws"].append(copy.deepcopy(r["fatal_flaws"][0]))
        with self.assertRaises(ValueError):
            evaluate(r)

    def test_rejects_extra_fields_and_duplicate_json_keys(self):
        r = review()
        r["weighted_total"] = 6.65
        with self.assertRaises(ValueError):
            evaluate(r)
        with self.assertRaises(ValueError):
            json.loads('{"score":0,"score":7}', object_pairs_hook=unique_object)

    def test_cli(self):
        cli = Path(__file__).resolve().parents[1] / "scripts/score_portrait_rubric_four.py"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "review.json"
            p.write_text(json.dumps(review()), encoding="utf-8")
            cmd = [sys.executable, str(cli), str(p)]
            run = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(run.stdout)["weighted_total"], 6.65)
            p.write_text('{"status":"ok","status":"abstain"}', encoding="utf-8")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
