"""Exploratory follow-up. Use the same yes/no instructions with explicit Yes/No options."""

from analyze import D, csvout, load, tv
from run import CASES, MODELS, collect, decide, questions, read


def jobs():
    for model in ["jev", "gemini", "luna"]:
        for name, c in CASES.items():
            if len(c["p"]) != 2 or c["group"] == "control":
                continue
            yes = questions(c)["yes"]
            matched = {
                "type": "choice",
                "instructions": yes["instructions"],
                "criteria": {"Yes": c["outcomes"][0], "No": c["outcomes"][1]},
            }
            yield {
                "key": f"{model}/{name}",
                "model": model,
                "case": name,
                "request": {
                    "model": MODELS[model],
                    "state": c["state"],
                    "questions": {"yes": matched},
                },
            }
    for name in [
        "fair",
        "coin1",
        "coin20",
        "unif6",
        "pareto3",
        "route5",
        "markovHTHTHT",
    ]:
        c = CASES[name]
        for i in range(5):
            yield {
                "key": f"jev/{name}/{i}",
                "model": "jev",
                "case": name,
                "request": {
                    "model": MODELS["jev"],
                    "state": c["state"],
                    "questions": {"base": questions(c)["base"]},
                },
            }


def analyze():
    from analyze import extract

    main = load()
    rows = []
    for r in read(D / "match.jsonl"):
        m, name = r["model"], r["case"]
        kind = next(iter(r["request"]["questions"]))
        q = extract(r, kind)
        p = CASES[name]["p"]
        rows.append(
            {
                "model": m,
                "case": name,
                "mode": kind,
                "tv": tv(p, q),
                "q": q,
                "p": p,
                "delta": tv(q, main[m, name]["noul" if kind == "yes" else "choice"]),
            }
        )
    csvout("matched", rows)


if __name__ == "__main__":
    import sys

    if "--collect" in sys.argv:
        collect(list(jobs()), decide, D / "match.jsonl", 6)
    analyze()
