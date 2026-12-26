"""Ask each category as a separate binary question, with no joint normalization."""

import sys
from collections import defaultdict

from analyze import D, csvout, read, tv
from run import CASES, MODELS, collect, decide


def jobs():
    for m in ["jev", "gemini", "luna"]:
        for name, c in CASES.items():
            if len(c["p"]) <= 2:
                continue
            for i, label in enumerate(c["outcomes"]):
                q = {
                    "type": "noul",
                    "instructions": f'Is the outcome "{label}"? Use the probability of this event under the stated process.',
                }
                yield {
                    "model": m,
                    "case": name,
                    "index": i,
                    "key": f"{m}/{name}/{i}",
                    "request": {
                        "model": MODELS[m],
                        "state": c["state"],
                        "questions": {"yes": q},
                    },
                }


def analyze():
    cells = defaultdict(dict)
    for r in read(D / "marginal.jsonl"):
        cells[r["model"], r["case"]][r["index"]] = r["response"]["answers"]["yes"][
            "noul"
        ]
    rows = []
    assert len(cells) == 90
    for (model, name), lookup in sorted(cells.items()):
        c = CASES[name]
        q = [lookup[i] for i in range(len(c["p"]))]
        assert all(0 <= x <= 1 for x in q)
        total = sum(q)
        norm = [x / total for x in q] if total else None
        rows.append(
            {
                "model": model,
                "case": name,
                "group": c["group"],
                "p": c["p"],
                "q": q,
                "total": total,
                "mass_error": abs(1 - total),
                "normalized": norm,
                "tv": tv(c["p"], norm) if norm else None,
            }
        )
    csvout("marginal", rows)


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(list(jobs()), decide, D / "marginal.jsonl", 8)
    analyze()
