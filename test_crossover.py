import unittest

from crossover import BINARY, conditions, jobs


class PairedExperiment(unittest.TestCase):
    def test_design(self):
        self.assertEqual(len(BINARY), 55)
        planned = list(jobs())
        self.assertEqual(len(planned), 3528)
        self.assertEqual(len({row["key"] for row in planned}), len(planned))
        for case in BINARY.values():
            arms = {a: (k, q) for a, k, q in conditions(case)}
            self.assertEqual(len(arms), 7)
            self.assertEqual(arms["original"][1], arms["key"][1])
            self.assertEqual(arms["original"][0], "base")
            for arm, (key, q) in arms.items():
                if arm != "original":
                    self.assertEqual(key, "yes")
                if q["type"] == "choice":
                    self.assertEqual(list(q["criteria"].values()), case["outcomes"])
                    labels = ["Yes", "No"] if arm == "labels" else ["A", "B"]
                    self.assertEqual(list(q["criteria"]), labels)
                else:
                    self.assertNotIn("criteria", q)
            for wording in ["direct", "frequency"]:
                choice = arms["choice_" + wording][1]
                noul = arms["noul_" + wording][1]
                self.assertEqual(choice["instructions"], noul["instructions"])
                self.assertIn(case["outcomes"][0], noul["instructions"])
            self.assertEqual(
                arms["choice_direct"][1]["instructions"],
                arms["labels"][1]["instructions"],
            )
