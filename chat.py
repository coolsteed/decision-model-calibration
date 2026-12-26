"""Separate free-text probability reports, one-shot draws and within-message sequences."""

from run import CASES, ROUTER, collect, post

MODEL = "google/gemini-2.5-flash-lite"


def jobs():
    for name, c in CASES.items():

        def make(kind, i, prompt, name=name, c=c):
            return {
                "key": f"{kind}/{name}/{i}",
                "case": name,
                "kind": kind,
                "request": {
                    "model": MODEL,
                    "temperature": 0 if kind == "report" else 1,
                    "max_tokens": 256 if kind != "single" else 8,
                    "messages": [
                        {"role": "user", "content": c["state"] + " " + prompt}
                    ],
                },
            }

        yield make(
            "report",
            0,
            "Give the probability of each of these outcomes in this exact order: "
            + ", ".join(c["outcomes"])
            + ". Return only a JSON array of decimal numbers summing to 1.",
        )
        if name not in ["fair", "coin20", "unif6"]:
            continue
        codes = "1, 2, 3, 4, 5, 6" if name == "unif6" else "H (Heads), T (Tails)"
        for i in range(150):
            yield make(
                "single",
                i,
                f"Simulate one random draw. Possible outputs: {codes}. Return only one character.",
            )
        for i in range(20):
            yield make(
                "sequence",
                i,
                f"Simulate 64 independent draws from this process. Use these codes: {codes}. Return only the 64 characters in a single uninterrupted string.",
            )


if __name__ == "__main__":
    collect(
        list(jobs()),
        lambda job: post(ROUTER + "chat/completions", job["request"]),
        "results/chat.jsonl",
        8,
    )
