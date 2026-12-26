"""Exploratory second run for Jev. Cross the outcome list with the wording."""

import sys
from collections import defaultdict
from statistics import mean

from analyze import extract
from crossover import BINARY, OUT, REPEAT, checked, conditions
from crossover_analysis import save
from run import MODELS, collect, read

STYLES = ("direct", "paraphrase", "list_direct", "frequency", "list_frequency")


def variants(c):
    old = {a: q for a, _, q in conditions(c)}
    a, b = c["outcomes"]
    prefix = f'The two possible outcomes are "{a}" and "{b}". '
    direct = old["noul_direct"]["instructions"]
    full = old["noul_frequency"]["instructions"]
    assert full.startswith(prefix)
    prompts = {
        "direct": direct,
        "paraphrase": direct.replace("Is the outcome ", "Will the outcome be "),
        "list_direct": prefix + direct,
        "frequency": full.removeprefix(prefix),
        "list_frequency": full,
    }
    for style, prompt in prompts.items():
        for kind in ["choice", "noul"]:
            q = dict(old[f"{kind}_direct"], instructions=prompt)
            yield style, kind, q
    yield "direct", "labels", old["labels"]
    yield "direct", "original_text", old["key"]


def jobs():
    for n, c in BINARY.items():
        for style, kind, item in variants(c):
            payload = {
                "state": c["state"],
                "questions": {"yes": item},
                "model": MODELS["jev"],
            }
            for i in range(5 if n in REPEAT else 1):
                yield {
                    "key": f"jev/{n}/{style}/{kind}/{i}",
                    "case": n,
                    "model": "jev",
                    "style": style,
                    "kind": kind,
                    "rep": i,
                    "request": payload,
                }


def analyze_check(*, export=True):
    records = read(OUT / "wording.jsonl")
    data = {r["key"]: r for r in records}
    assert len(data) == len(list(jobs())) == len(records) == 756
    q = defaultdict(list)
    for job in jobs():
        rec = data[job["key"]]
        assert all(rec[k] == v for k, v in job.items())
        q[rec["style"], rec["kind"], rec["case"]].append(100 * extract(rec, "yes")[0])
    routes = {(r["response"]["model"], r["response"]["provider"]) for r in records}
    assert len(routes) == 1
    if export:
        print(routes, "USD", sum(r["response"]["usage"]["cost"] for r in records))
    rows = []
    for style, kind, item in variants(BINARY["coin1"]):
        errors = []
        for n, c in BINARY.items():
            values = q[style, kind, n]
            p = c["p"][0] * 100
            loss = mean(abs(x - p) for x in values)
            errors.append(loss)
            rows.append(
                {
                    "style": style,
                    "kind": kind,
                    "case": n,
                    "truth_pct": p,
                    "prediction_pct": mean(values),
                    "mae": loss,
                }
            )
        if not export:
            continue
        samples = q[style, kind, "coin1"]
        print(
            style, kind, "MAE", round(mean(errors), 3), "coin1", mean(samples), samples
        )
    if export:
        save("wording_cases", rows)
    return rows, records


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(list(jobs()), checked, OUT / "wording.jsonl", 10)
    analyze_check()
