"""Offline checks for the published reports and the GitHub landing pages."""

import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORTS = ("calibration-report.html", "calibration-report.en.html")


def embedded_data(name):
    html = (ROOT / name).read_text(encoding="utf-8")
    start = '<script type="application/json" id="data">'
    return json.loads(html.split(start, 1)[1].split("</script>", 1)[0])


class PublishedReports(unittest.TestCase):
    def test_language_parity(self):
        zh, en = map(embedded_data, REPORTS)
        for key in ("cases", "models", "raw", "chat", "paired"):
            self.assertTrue(zh[key] == en[key], f"Translation changed {key}")
        for name, other in (REPORTS, REPORTS[::-1]):
            html = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(f'href="{other}"', html, name)

    def test_archived_requests(self):
        # Preserve option order and the multiplicity of identical API calls.
        archived = Counter()
        for path in (ROOT / "results").glob("*.jsonl"):
            with path.open(encoding="utf-8") as records:
                for line in records:
                    archived[json.dumps(json.loads(line)["request"])] += 1
        data = embedded_data(REPORTS[1])
        displayed = Counter()
        for models in data["raw"].values():
            for entries in models.values():
                for kind, value in entries.items():
                    if kind not in ("q", "parts", "repeats", "matched"):
                        displayed[json.dumps(value[0])] += 1
        for cases in data["chat"].values():
            for entry in cases.values():
                displayed[json.dumps(entry["body"])] += entry["count"]
        self.assertEqual(archived.total(), 4125)
        self.assertEqual((archived - displayed).total(), 0, "Missing requests")
        self.assertEqual((displayed - archived).total(), 0, "Extra requests")

    def test_paired_requests_and_answers(self):
        rounds = embedded_data(REPORTS[1])["paired"]["rounds"]
        for phase, path, count in [
            ("paired", "requests.jsonl", 3528),
            ("wording", "wording.jsonl", 756),
        ]:
            archived, included = Counter(), Counter()
            with (ROOT / "followup" / path).open(encoding="utf-8") as records:
                for line in records:
                    r = json.loads(line)
                    pair = [r["request"], r["response"]["answers"]]
                    archived[json.dumps(pair)] += 1
            for cases in rounds[phase].values():
                for cells in cases.values():
                    for item in cells.values():
                        for answers in item["answers"]:
                            included[json.dumps([item["request"], answers])] += 1
            self.assertEqual(archived.total(), count)
            self.assertTrue(archived == included, phase)

    def test_document_links(self):
        for path in [*ROOT.glob("*.md"), ROOT / "followup/README.md"]:
            content = path.read_text(encoding="utf-8")
            for link in re.findall(r'(?:\]\(|src=")([^)"]+)', content):
                if not link.startswith(("https://", "http://", "#")):
                    self.assertTrue(
                        (path.parent / link.split("#")[0]).exists(),
                        f"{path.name} → {link}",
                    )


if __name__ == "__main__":
    unittest.main()
