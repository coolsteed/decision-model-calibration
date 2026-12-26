"""Recompute every paired contrast from the recorded, shuffled API calls."""

import csv
import json
from collections import defaultdict
from math import isclose
from statistics import mean

from analyze import extract
from compare import GROUPS
from crossover import BINARY, MODELS_API, OUT, REPEAT, conditions, jobs
from run import read

ARMS = [arm for arm, _, _ in conditions(BINARY["coin1"])]
CONTRASTS = {
    "original_gap": ("original", "noul_direct"),
    "key_change": ("original", "key"),
    "rewrite_original": ("key", "choice_direct"),
    "format_direct": ("choice_direct", "noul_direct"),
    "format_frequency": ("choice_frequency", "noul_frequency"),
    "rewrite_choice": ("choice_direct", "choice_frequency"),
    "rewrite_noul": ("noul_direct", "noul_frequency"),
    "label_change": ("choice_direct", "labels"),
    "format_yesno": ("labels", "noul_direct"),
}


def save(file, rows):
    with (OUT / (file + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load_data():
    records = read(OUT / "requests.jsonl")
    by_key = {r["key"]: r for r in records}
    assert len(by_key) == len(records) == len(list(jobs())) == 3528
    assert len({r["response"]["id"] for r in records}) == len(records)
    values = defaultdict(list)
    routes = defaultdict(set)
    for job in jobs():
        r = by_key[job["key"]]
        for key in job:
            assert json.dumps(job[key]) == json.dumps(r[key]), job["key"]
        m, n, arm = r["model"], r["case"], r["arm"]
        response = r["response"]
        routes[m].add((response["model"], response["provider"]))
        k, item = next(iter(r["request"]["questions"].items()))
        assert response["answers"][k]["type"] == item["type"]
        values[m, n, arm].append(extract(r, k)[0] * 100)
    assert all(len(v) == 1 for v in routes.values()), routes
    return values, {m: next(iter(v)) for m, v in routes.items()}, records


def contrast(values, m, n):
    p = BINARY[n]["p"][0] * 100
    q = {k: mean(values[m, n, k]) for k in ARMS}
    loss = {k: mean(abs(x - p) for x in values[m, n, k]) for k in ARMS}
    row = {f"mae_{arm}": x for arm, x in loss.items()}
    for label, (a, b) in CONTRASTS.items():
        row[label] = loss[a] - loss[b]
        row[f"movement_{label}"] = abs(q[a] - q[b])
    row["format_average"] = (row["format_direct"] + row["format_frequency"]) / 2
    row["interaction"] = row["format_direct"] - row["format_frequency"]
    row["movement_format"] = (
        row["movement_format_direct"] + row["movement_format_frequency"]
    ) / 2
    row["movement_wording"] = (
        row["movement_rewrite_choice"] + row["movement_rewrite_noul"]
    ) / 2
    assert isclose(
        row["original_gap"],
        row["key_change"] + row["rewrite_original"] + row["format_direct"],
        abs_tol=1e-9,
    )
    return row


def analyze(*, export=True):
    values, routes, records = load_data()
    rows, repeats, summaries, families = [], [], [], []
    for m in MODELS_API:
        metrics = {}
        for n, c in BINARY.items():
            metrics[n] = contrast(values, m, n)
            rows.append(
                {
                    "model": m,
                    "case": n,
                    "group": c["group"],
                    "truth_pct": c["p"][0] * 100,
                    **{f"q_{a}": mean(values[m, n, a]) for a in ARMS},
                    **metrics[n],
                }
            )
            if n in REPEAT:
                for a in ARMS:
                    samples = values[m, n, a]
                    repeats.append(
                        {
                            "model": m,
                            "case": n,
                            "arm": a,
                            "mean_pct": mean(samples),
                            "min_pct": min(samples),
                            "max_pct": max(samples),
                            **{f"rep_{i}": x for i, x in enumerate(samples)},
                        }
                    )

        def average(names, metrics=metrics):
            return {k: mean(metrics[n][k] for n in names) for k in metrics["coin1"]}

        all_metrics = average(list(BINARY))
        omitted = []
        for g in GROUPS:
            names = [n for n, c in BINARY.items() if c["group"] == g]
            if not names:
                continue
            families.append({"model": m, "group": g, "n": len(names), **average(names)})
            omitted.append(
                average([n for n in BINARY if n not in names])["format_average"]
            )
        summaries.append(
            {
                "model": m,
                "version": routes[m][0],
                "provider": routes[m][1],
                **all_metrics,
                "leave_group_min": min(omitted),
                "leave_group_max": max(omitted),
            }
        )
    if not export:
        return rows, summaries, values, records
    for name, data in [
        ("cases", rows),
        ("repeat", repeats),
        ("summary", summaries),
        ("families", families),
    ]:
        save(name, data)
    print(
        len(records),
        "requests, cost USD",
        sum(r["response"]["usage"]["cost"] for r in records),
    )
    for m in summaries:
        print(
            m["model"],
            *(
                f"{m[k]:.2f}"
                for k in [
                    "original_gap",
                    "key_change",
                    "rewrite_original",
                    "format_direct",
                    "format_frequency",
                    "format_yesno",
                    "leave_group_min",
                    "leave_group_max",
                ]
            ),
        )
    return rows, summaries, values, records


if __name__ == "__main__":
    analyze()
