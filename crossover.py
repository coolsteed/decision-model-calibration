"""Paired wording × response-format study on the 55 original binary cases."""

import argparse
from pathlib import Path

from analyze import extract
from run import CASES, MODELS, collect, decide, questions

OUT = Path("followup")
MODELS_API = [m for m in MODELS if m != "bev"]
PINS = {"gemini": "google-ai-studio", "clef": "cloudflare", "nemotron": "deepinfra"}
BINARY = {
    n: c for n, c in CASES.items() if len(c["p"]) == 2 and c["group"] != "control"
}
REPEAT = {"coin1", "fair"}


def conditions(case):
    original = questions(case)
    a, b = case["outcomes"]
    ab = {"A": a, "B": b}
    yes = original["yes"]["instructions"]
    frequency = (
        f'The two possible outcomes are "{a}" and "{b}". '
        f"Over many independent repetitions of this exact scenario, "
        f'what fraction of the outcomes would be "{a}"?'
    )
    yield "original", "base", original["base"]
    yield "key", "yes", original["base"]
    for style, prompt in [("direct", yes), ("frequency", frequency)]:
        for kind in ("choice", "noul"):
            item = {"type": kind, "instructions": prompt}
            if kind == "choice":
                item["criteria"] = ab
            yield f"{kind}_{style}", "yes", item
    yield (
        "labels",
        "yes",
        {
            "type": "choice",
            "instructions": yes,
            "criteria": {"Yes": a, "No": b},
        },
    )


def jobs():
    for m in MODELS_API:
        for n, c in BINARY.items():
            for arm, key, item in conditions(c):
                payload = {
                    "state": c["state"],
                    "questions": {key: item},
                    "model": MODELS[m],
                }
                if m in PINS:
                    payload["provider"] = {"only": [PINS[m]], "allow_fallbacks": False}
                for i in range(5 if n in REPEAT else 1):
                    yield {
                        "key": f"{m}/{n}/{arm}/{i}",
                        "case": n,
                        "model": m,
                        "arm": arm,
                        "rep": i,
                        "request": payload,
                    }


def checked(job):
    response = decide(job)
    k, item = next(iter(job["request"]["questions"].items()))
    if response["answers"][k]["type"] != item["type"]:
        raise ValueError("Unexpected response format")
    extract(dict(job, response=response), k)
    return response


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", action="store_true", help="Run paid OpenRouter calls")
    p.add_argument("--threads", type=int, default=12)
    args = p.parse_args()
    if args.collect:
        collect(list(jobs()), checked, OUT / "requests.jsonl", args.threads)
    else:
        print(len(list(jobs())), "planned requests. Use --collect for live calls.")
