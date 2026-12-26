"""Render the standalone Chinese follow-up report from saved responses."""

import json
from pathlib import Path
from statistics import mean

from compare import GROUPS
from crossover import BINARY, OUT
from crossover_analysis import ARMS, analyze
from wording_check import STYLES, analyze_check, variants


def study(*, export=False):
    rows, summaries, values, records = analyze(export=export)
    check_rows, extra = analyze_check(export=export)
    calls = records + extra
    assert len({r["response"]["id"] for r in calls}) == len(calls) == 4284
    assert (
        len(
            {
                (r["response"]["provider"], r["response"]["model"])
                for r in calls
                if r["model"] == "jev"
            }
        )
        == 1
    )
    wording = []
    for style in STYLES:
        prompt = next(
            q["instructions"] for s, k, q in variants(BINARY["coin1"]) if s == style
        )
        item = {"style": style, "prompt": prompt}
        for kind in ("choice", "noul"):
            subset = [
                r for r in check_rows if r["style"] == style and r["kind"] == kind
            ]
            assert len(subset) == 55
            item[kind] = mean(r["mae"] for r in subset)
            item["coin_" + kind] = next(
                r["prediction_pct"] for r in subset if r["case"] == "coin1"
            )
        wording.append(item)
    return rows, summaries, values, records, extra, wording


if __name__ == "__main__":
    rows, summaries, values, records, extra, wording = study(export=True)
    calls = records + extra
    payload = {
        "wording": wording,
        "rows": rows,
        "summary": summaries,
        "cases": BINARY,
        "groups": GROUPS,
        "arms": ARMS,
        "samples": {"/".join(k): v for k, v in values.items()},
        "cost": sum(r["response"]["usage"]["cost"] for r in calls),
        "requests": {
            r["case"] + "/" + r["arm"]: r["request"]
            for r in records
            if r["model"] == "jev" and r["rep"] == 0
        },
    }
    template = Path("crossover.template.html").read_text(encoding="utf-8")
    (OUT / "choice-noul.html").write_text(
        template.replace(
            "/*DATA*/",
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace(
                "<", r"\u003c"
            ),
        ),
        encoding="utf-8",
    )
