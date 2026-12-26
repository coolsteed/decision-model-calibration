"""Separate one-question calls to isolate response format and arithmetic."""

import sys

from run import CASES, MODELS, collect, decide, questions


def jobs(models):
    for model in models:
        for name, c in CASES.items():
            q = questions(c)
            state = c["state"]
            if "yes" in q:
                key = "yes"
                single = {"yes": q["yes"]}
            else:
                key = "given"
                single = {"base": q["base"]}
                state += (
                    " The exact outcome probabilities, rounded to six decimals, are: "
                    + "; ".join(
                        f"{label}: {p:.6f}" for label, p in zip(c["outcomes"], c["p"])
                    )
                    + "."
                )
            body = {"state": state, "questions": single}
            if model != "bev":
                body["model"] = MODELS[model]
            yield {
                "key": f"{model}/{name}/{key}",
                "case": name,
                "model": model,
                "request": body,
            }


if __name__ == "__main__":
    local = "--local" in sys.argv
    models = ["bev"] if local else [m for m in MODELS if m != "bev"]
    collect(
        list(jobs(models)),
        decide,
        "results/" + ("bev_" if local else "") + "diag.jsonl",
        1 if local else 9,
    )
