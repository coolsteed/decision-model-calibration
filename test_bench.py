import json
import math
import unittest

from analyze import CASES, D, extract, load, normalize, read, score, tv
from cases import questions
from chat import jobs as chat_jobs
from constrained import structured
from diagnostic import jobs as diagnostics
from marginal import jobs as marginals
from match import jobs as matches
from run import MODELS


class Benchmark(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(len(CASES), 91)
        self.assertEqual(sum(c["group"] != "control" for c in CASES.values()), 85)
        for c in CASES.values():
            normalize(c["p"], len(c["outcomes"]), 1e-12)
            self.assertEqual(len(set(c["outcomes"])), len(c["p"]))
        self.assertEqual(CASES["bin2_50"]["p"], [0.25, 0.5, 0.25])
        self.assertAlmostEqual(CASES["hyper5"]["p"][1], 5 / 9)
        self.assertAlmostEqual(
            CASES["pois2"]["p"][-1], 1 - (1 + 2 + 2 + 8 / 6) * math.exp(-2)
        )
        self.assertAlmostEqual(CASES["norm0_1"]["p"][0], 0.02275013)
        self.assertAlmostEqual(CASES["exp0.5"]["p"][-1], math.exp(-8))
        self.assertAlmostEqual(CASES["pareto3"]["p"][-1], 1 / 512)
        self.assertAlmostEqual(CASES["alert1"]["p"][0], 1 / 12)
        self.assertEqual(CASES["betaHHHHHH"]["p"][0], 7 / 8)
        self.assertEqual(CASES["markovHTHTHT"]["p"][0], 0.2)
        self.assertEqual(CASES["iidHTHTHT"]["p"][0], 0.5)

    def test_metrics(self):
        p = CASES["coin20"]["p"]
        self.assertEqual(tv(p, p), 0)
        self.assertAlmostEqual(tv([0.35, 0.65], p), 0.15)
        self.assertAlmostEqual(score(p, [0.35, 0.65])["brier_excess"], 0.045)
        self.assertAlmostEqual(score(p, [0.35, 0.65])["top_regret"], 0)
        with self.assertRaises(ValueError):
            normalize([0.6, 0.5], 2)

    def test_semantic_alignment(self):
        c = CASES["cat0"]
        qs = questions(c)
        for key, q in qs.items():
            prob = {k: c["p"][c["outcomes"].index(v)] for k, v in q["criteria"].items()}
            row = {
                "case": "cat0",
                "request": {"questions": qs},
                "response": {
                    "answers": {key: {"type": "choice", "probabilities": prob}}
                },
            }
            self.assertAlmostEqual(tv(c["p"], extract(row, key)), 0)

    def test_saved_inputs(self):
        for file in ["solo", "bev_solo", "decisions", "bev"]:
            for row in read(D / (file + ".jsonl")):
                c = CASES[row["case"]]
                self.assertEqual(row["request"]["state"], c["state"])
                qs = questions(c)
                if "solo" in file:
                    qs = {"base": qs["base"]}
                self.assertEqual(
                    json.dumps(qs), json.dumps(row["request"]["questions"])
                )
        for file, jobs in [
            ("chat", chat_jobs()),
            ("constrained", structured()),
            ("match", matches()),
            ("marginal", marginals()),
            ("diag", diagnostics([m for m in MODELS if m != "bev"])),
            ("bev_diag", diagnostics(["bev"])),
        ]:
            expected = {r["key"]: r["request"] for r in jobs}
            rows = read(D / (file + ".jsonl"))
            self.assertEqual(len(rows), len(expected))
            for r in rows:
                self.assertEqual(r["request"], expected.pop(r["key"]))

    def test_complete(self):
        pred = load()
        self.assertEqual(len(pred), 819)
        for (m, n), r in pred.items():
            self.assertEqual(
                set(r),
                {"choice", "base", "order", "label", "alt"}
                | ({"noul", "yes"} if len(CASES[n]["p"]) == 2 else {"given"}),
            )


if __name__ == "__main__":
    unittest.main()
