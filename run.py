"""Run with Python 3.10+; no third-party client dependencies."""

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import random
import time
from pathlib import Path
from urllib import error, request

from cases import CASES, questions

MODELS = {
    "jev": "typesafe/jev-1.16",
    "kev": "jaredpalmer/kev-4b",
    "clef": "cloudflare/clef-flash",
    "nemotron": "nvidia/nemotron-3.5-decision-8b",
    "gemini": "google/gemini-decision-2",
    "luna": "openai/gpt-6-luna-decisions",
    "liquid": "liquid/d1.3",
    "ms": "microsoft/microsoft-decision-1.1",
    "bev": "local/bev-decider-0.4b",
}
ROUTER = "https://openrouter.ai/api/v1/"


def post(url, payload):
    headers = {"Content-Type": "application/json"}
    if url.startswith(ROUTER):
        headers["Authorization"] = "Bearer " + os.environ["OPENROUTER_API_KEY"]
    req = request.Request(url, json.dumps(payload).encode(), headers)
    for attempt in range(3):
        try:
            with request.urlopen(req, timeout=60) as response:
                data = json.load(response)
            if "error" in data:
                raise ValueError(str(data["error"])[:250])
            return data
        except error.HTTPError as ex:
            if ex.code not in {408, 429, 500, 502, 503, 504} or attempt == 2:
                raise ValueError(f"HTTP {ex.code}: {ex.read()[:250]}") from ex
        except (error.URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** (attempt + 1))


def collect(jobs, worker, dest, threads):
    dest = Path(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    done = {}
    if dest.exists():
        done = {row["key"]: row["request"] for row in read(dest)}
    todo = []
    for job in jobs:
        if job["key"] in done:
            if json.dumps(done[job["key"]]) != json.dumps(job["request"]):
                raise ValueError("Request changed. Choose another output path.")
        else:
            todo.append(job)
    random.Random(42).shuffle(todo)
    print(dest, len(todo), "pending", flush=True)
    failed = 0
    with dest.open("a") as out, concurrent.futures.ThreadPoolExecutor(threads) as pool:
        tasks = {pool.submit(worker, job): job for job in todo}
        for i, task in enumerate(concurrent.futures.as_completed(tasks), 1):
            job = tasks[task]
            try:
                result = task.result()
            except (OSError, ValueError, KeyError) as ex:
                failed += 1
                print("Failed", job["key"], str(ex)[:280], flush=True)
                continue
            row = dict(job, response=result, time=dt.datetime.now(dt.timezone.utc).isoformat())
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            if i % 100 == 0:
                print(i, "attempted", flush=True)
    if failed:
        raise SystemExit(f"{failed} jobs failed. Re-run to resume.")


def read(path):
    with open(path) as file:
        return [json.loads(line) for line in file]


def decide(job):
    url = (
        "http://127.0.0.1:8008/v1/systemone"
        if job["model"] == "bev"
        else ROUTER + "decisions"
    )
    result = post(url, job["request"])
    if set(result.get("answers", {})) != set(job["request"]["questions"]):
        raise ValueError(str(result)[:200])
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", choices=MODELS, default=["jev"])
    ap.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--out", default="results/decisions.jsonl")
    ap.add_argument("--solo", action="store_true")
    args = ap.parse_args()
    jobs = []
    for model in args.models:
        for name in args.cases:
            c = CASES[name]
            qs = questions(c)
            if args.solo:
                qs = {"base": qs["base"]}
            body = {"state": c["state"], "questions": qs}
            if model != "bev":
                body["model"] = MODELS[model]
            jobs.append(
                {
                    "key": f"{model}/{name}",
                    "model": model,
                    "case": name,
                    "request": body,
                }
            )
    collect(jobs, decide, args.out, args.threads)
