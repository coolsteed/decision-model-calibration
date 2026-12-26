"""Offline analysis of saved responses. No API access required."""

import csv
import itertools
import json
from collections import Counter, defaultdict
from math import isfinite, log, sqrt
from pathlib import Path
from statistics import mean

from run import CASES, MODELS, read

D = Path("results")


def csvout(name, rows):
    with (D / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def tv(p, q):
    assert len(p) == len(q)
    return sum(abs(x - y) for x, y in zip(p, q)) / 2


def normalize(q, n, tol=0.001):
    if (
        len(q) != n
        or any(not isfinite(x) or not 0 <= x <= 1 for x in q)
        or abs(sum(q) - 1) > tol
    ):
        raise ValueError(q)
    return [x / sum(q) for x in q]


def extract(r, key):
    c = CASES[r["case"]]
    a = r["response"]["answers"][key]
    if a["type"] == "noul":
        q = [a["noul"], 1 - a["noul"]]
    else:
        labels = r["request"]["questions"][key]["criteria"]
        probs = a["probabilities"]
        assert set(probs) == set(labels)
        lookup = {labels[k]: v for k, v in probs.items()}
        q = [lookup[label] for label in c["outcomes"]]
    return normalize(q, len(c["p"]))


def load():
    predictions = defaultdict(dict)
    for mode, files in [
        ("solo", ["solo", "bev_solo"]),
        ("diag", ["diag", "bev_diag"]),
        ("multi", ["decisions", "bev"]),
    ]:
        data = [r for file in files for r in read(D / (file + ".jsonl"))]
        assert len(data) == len(MODELS) * len(CASES)
        for r in data:
            entry = predictions[r["model"], r["case"]]
            for key in r["response"]["answers"]:
                field = (
                    key
                    if mode == "multi"
                    else (
                        "choice"
                        if mode == "solo"
                        else ("noul" if key == "yes" else "given")
                    )
                )
                assert field not in entry
                entry[field] = extract(r, key)
    assert len(predictions) == len(CASES) * len(MODELS)
    return predictions


def score(p, q):
    i = q.index(max(q))
    return {
        "tv": tv(p, q),
        "brier_excess": sum((x - y) ** 2 for x, y in zip(p, q)),
        "kl_floor_1e_12": sum(
            x * log(x / max(y, 1e-12)) for x, y in zip(p, q) if x > 0
        ),
        "top_probability": q[i],
        "top_expected_accuracy": p[i],
        "top_regret": max(p) - p[i],
    }


def metrics(pred):
    rows = []
    for (m, name), fields in pred.items():
        c = CASES[name]
        for mode, q in fields.items():
            rows.append(
                dict(
                    model=m,
                    case=name,
                    group=c["group"],
                    mode=mode,
                    **score(c["p"], q),
                    shift_vs_solo=tv(fields["choice"], q),
                    shift_vs_batched=tv(fields["base"], q),
                    p=c["p"],
                    q=q,
                )
            )
    csvout("scores", rows)
    groups = defaultdict(list)
    for r in rows:
        for group in [r["group"], "all_random" if r["group"] != "control" else None]:
            if group:
                groups[r["model"], r["mode"], group].append(r)
    summary = []
    for (m, mode, g), rs in sorted(groups.items()):
        bins = defaultdict(float)
        for r in rs:
            bins[min(9, int(r["top_probability"] * 10))] += (
                r["top_probability"] - r["top_expected_accuracy"]
            )
        summary.append(
            dict(
                model=m,
                mode=mode,
                group=g,
                n=len(rs),
                **{
                    k: mean(r[k] for r in rs)
                    for k in [
                        "tv",
                        "brier_excess",
                        "kl_floor_1e_12",
                        "top_regret",
                        "shift_vs_solo",
                        "shift_vs_batched",
                    ]
                },
                max_tv=max(r["tv"] for r in rs),
                within_5pp=sum(r["tv"] <= 0.05 + 1e-10 for r in rs),
                top_ece10=sum(map(abs, bins.values())) / len(rs),
            )
        )
    csvout("summary", summary)
    csvout("cases", [dict(case=name, **c) for name, c in CASES.items()])
    return summary


def policy(pred):
    rows = []
    for model in MODELS:
        for mode in ["choice", "noul"]:
            for group in ["routing", "bayes"]:
                for cost in [2, 8, 15, 25, 40]:
                    for name, c in CASES.items():
                        if c["group"] != group:
                            continue
                        q = pred[model, name][mode][0]
                        p = c["p"][0]
                        review = 100 * q >= cost
                        best = min(100 * p, cost)
                        loss = cost if review else 100 * p
                        rows.append(
                            {
                                "model": model,
                                "mode": mode,
                                "group": group,
                                "cost": cost,
                                "case": name,
                                "p": p,
                                "q": q,
                                "review": review,
                                "best": best,
                                "loss": loss,
                                "regret": loss - best,
                            }
                        )
    csvout("policy", rows)


def message(r):
    return (r["response"]["choices"][0]["message"]["content"] or "").strip()


def report(r):
    s = (
        message(r)
        .removeprefix("```json")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
    )
    return normalize(json.loads(s), len(CASES[r["case"]]["p"]), 0.005)


def chat():
    data = read(D / "chat.jsonl")
    constrained = read(D / "constrained.jsonl")
    assert len(data) == 601 and len(constrained) == 450
    reports = []
    for r in data:
        if r["kind"] != "report":
            continue
        name = r["case"]
        c = CASES[name]
        try:
            q = report(r)
        except (ValueError, TypeError):
            q = None
        reports.append(
            {
                "case": name,
                "group": c["group"],
                "p": c["p"],
                "q": q,
                "tv": tv(c["p"], q) if q else None,
            }
        )
    csvout("chat_reports", reports)
    rows = []
    for name in ["fair", "coin20", "unif6"]:
        codes = "123456" if name == "unif6" else "HT"
        p = CASES[name]["p"]
        for kind, source in [
            ("single", data),
            ("constrained", constrained),
            ("sequence", data),
        ]:
            all_out = [
                message(r)
                for r in source
                if r["case"] == name
                and r["kind"] == ("single" if kind == "constrained" else kind)
            ]
            if kind == "constrained":

                def parse(s):
                    try:
                        return json.loads(s)["draw"]
                    except (ValueError, KeyError, TypeError):
                        return ""

                all_out = [parse(s) for s in all_out]
            clean = [
                s for s in all_out if isinstance(s, str) and s and set(s) <= set(codes)
            ]
            for strict in [True, False] if kind == "sequence" else [True]:
                good = (
                    [s for s in clean if len(s) == (64 if kind == "sequence" else 1)]
                    if strict
                    else [s[:64] for s in clean if len(s) >= 64]
                )
                counts = Counter("".join(good))
                q = [counts[k] / sum(counts.values()) for k in codes] if good else None
                change = [
                    sum(a != b for a, b in itertools.pairwise(s)) / 63
                    for s in good
                    if len(s) == 64
                ]
                lag6 = [
                    sum(a == b for a, b in zip(s, s[6:])) / 58
                    for s in good
                    if len(s) == 64
                ]
                ci = None
                if good and kind != "sequence" and len(p) == 2:
                    n = len(good)
                    z = 1.96
                    ci = [
                        (
                            q[0]
                            + z * z / (2 * n)
                            + t * z * sqrt(q[0] * (1 - q[0]) / n + z * z / (4 * n * n))
                        )
                        / (1 + z * z / n)
                        for t in (-1, 1)
                    ]
                rows.append(
                    {
                        "case": name,
                        "mode": kind if strict else "prefix64",
                        "requests": len(all_out),
                        "valid": len(good),
                        "counts": [counts[k] for k in codes],
                        "p": p,
                        "q": q,
                        "tv": tv(p, q) if q else None,
                        "lag6_match": mean(lag6) if lag6 else None,
                        "switch": mean(change) if change else None,
                        "expected_switch": 1 - sum(x * x for x in p),
                        "wilson95_first": ci,
                    }
                )
    csvout("sampling", rows)
    return rows


if __name__ == "__main__":
    pred = load()
    summary = metrics(pred)
    policy(pred)
    for r in summary:
        if r["group"] == "all_random" and r["mode"] in ["choice", "noul", "given"]:
            print(
                r["model"],
                r["mode"],
                r["n"],
                *[round(r[k], 4) for k in ["tv", "top_ece10", "top_regret"]],
                r["within_5pp"],
            )
    for r in chat():
        print(r)
    files = sorted(D.glob("*.jsonl"))
    for f in files:
        rows = read(f)
        print(
            f,
            len(rows),
            sum(r["response"].get("usage", {}).get("cost", 0) for r in rows),
        )
