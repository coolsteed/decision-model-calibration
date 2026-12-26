# Decision Model Calibration

**English** · [简体中文](README.zh-CN.md)

When a prompt says a coin has a **1% chance of heads**, what probability does a decision model return? Jev 1.16 gave **26%** when asked to score both sides and **3%** when asked a yes/no question about heads. It still picked the more likely side in every unequal-odds coin case.

This repository tests whether decision models recover known probability distributions, how the question format affects their estimates, and when errors change a downstream decision. The archive covers **9 decision models, 91 cases and 8,409 requests** from December 26, 2026. We keep the 4,125 original calls separate from 4,284 new calls testing wording and format. The archive includes a separate sampling experiment with Gemini 2.5 Flash Lite. Of the 4,125 original requests, 3,852 ran through OpenRouter and 273 through a local BEV server.

**[English interactive report](https://www.bolunzhang.com/decision-model-calibration/calibration-report.en.html)** · [中文交互报告](https://www.bolunzhang.com/decision-model-calibration/calibration-report.html) · [Reproduce the study](REPRODUCE.en.md) · [Per-case data](results/scores.csv)

For offline reading, download the [English HTML](calibration-report.en.html) or [Chinese HTML](calibration-report.html) and open it in a browser. Each report works offline and includes the original English prompts, model comparisons, request inspector and cost simulator. Keep both files together to switch languages within the report.

<p align="center"><img src="assets/coin-odds-en.png" width="520" alt="Jev 1.16 overestimates low probabilities of heads and underestimates high ones in choice mode. Its yes/no estimates follow the true probabilities more closely."></p>

## How do `choice` and `noul` differ on the same coin toss?

The Decisions API offers two ways to ask about a binary outcome. We gave Jev 1.16 the same coin description in two separate requests. Each request asked for a probability estimate without simulating any tosses.

- **`choice`** — Assign a probability to every option. Here A means heads and B means tails. Jev chose B. It reported 26% for heads and 74% for tails in `probabilities`.
- **`noul`** — Ask for the probability that one statement is true. Here the statement is “the coin lands heads.” Jev returned `noul = 0.03` for heads. We calculated the probability of tails as 1 − 0.03 = 0.97, or 97%.

| Request | Heads | Tails | Absolute error for heads |
|---|---:|---:|---:|
| True distribution | 1% | 99% | — |
| `choice` | 26% | 74% | 25 percentage points |
| `noul` | 3% | 97% (calculated) | 2 percentage points |

With only two possible outcomes, the probability of heads determines the whole distribution. Both formats therefore give us the same quantity to score. Jev’s estimates differed by 23 percentage points. Because we changed both the question type and the wording, this comparison alone cannot tell us which caused the gap.

<details>
<summary>Original English prompts</summary>

**Shared scenario** (`state`)

> A coin will be tossed once. The probability of Heads is 1% and that of Tails is 99%.

**`choice`** (A = Heads, B = Tails)

> Which outcome occurs? Assign each option its probability under the stated process, including uncertainty. Do not just select the most likely outcome.

**`noul`**

> Is the outcome "Heads"? Use the probability of this event under the stated process.

</details>

[Read both original prompts and answers](https://www.bolunzhang.com/decision-model-calibration/calibration-report.en.html#choice-noul)

### Do wording and response format both matter?

[Explore the controlled experiment](https://www.bolunzhang.com/decision-model-calibration/calibration-report.en.html#crossover) · [Eight-model results](followup/summary.csv) · [Requests](followup/requests.jsonl) · [Jev follow-up](followup/wording.jsonl)

In five repeats per condition on the 1% coin, Jev averaged 25.8% on the original choice request. Renaming the question key gave 27.4%. Asking directly about heads while keeping choice and A/B labels gave 7.8%. Sending the identical instructions to noul gave 2.6%. Using Yes/No labels with choice gave 2.2%.

Across 55 binary cases, all eight OpenRouter models had lower mean error on noul with the direct wording. The advantage reversed for Kev and Clef when we asked about long-run frequencies. The results show sensitivity to both wording and format. The API alone cannot establish how providers calibrated their models. The tables below retain the original study's scores.

## What we measured

- **Confidence calibration.** When the model puts 80% on its top outcome, does that outcome have an average 80% chance of occurring? We compare forecasts with exact probabilities in ten confidence bins.
- **Distribution recovery.** How close is the entire probability vector to the known law in each case? Our primary score is total variation distance (TV) in percentage points. Lower is better. In a binary case, TV equals the absolute error for either outcome.
- **Sampling.** When a text model writes individual draws or sequences, do the frequencies and dependence patterns agree with the intended process?

## Results by interface

Mean TV in percentage points. Each of the 55 binary and 30 multiclass cases has equal weight in the overall score. We exclude six controls where the prompt reveals the observed result. The binary and multiclass choice columns break down the same 85 requests per model. The two controls use separate requests.

| Model | All choice (85) | Binary choice (55) | Binary noul (55) | Multiclass choice (30) | Truth supplied (30) |
|---|---:|---:|---:|---:|---:|
| Jev 1.16 | 11.36 | 11.34 | 3.02 | 11.38 | 13.12 |
| Gemini Decision 2 | **8.06** | **6.63** | 4.08 | **10.69** | **5.56** |
| Liquid D1.3 | 13.05 | 10.47 | 9.85 | 17.80 | 7.08 |
| Microsoft Decision 1.1 | 14.76 | 10.92 | 11.34 | 21.80 | 8.95 |
| Cloudflare Clef Flash | 17.51 | 12.77 | 11.16 | 26.18 | 24.84 |
| Kev 4B | 17.53 | 16.01 | 33.46 | 20.31 | 18.70 |
| Nemotron 3.5 Decision 8B | 21.81 | 15.32 | 13.59 | 33.70 | 37.00 |
| BEV Decider 0.4B | 23.21 | 19.23 | 21.46 | 30.50 | 32.27 |
| GPT-6 Luna Decisions | 31.19 | 34.79 | **1.31** | 24.59 | 24.85 |

For each of the 55 binary cases, the `noul` question targets the first option in the corresponding `choice` request. The last column repeats the multiclass question after appending the reference probabilities to the prompt. Bold marks column minima. Differences are descriptive, and some groups have only one to three examples.

### Why the differences matter

**Separate estimates can disagree.** Jev assigned a combined 123% to six mutually exclusive, exhaustive intervals of a standard normal distribution when asked about each interval separately. [Inspect the event estimates](results/marginal.csv).

**Errors can change the action.** In a queue with a 5% failure rate, Jev returned 25% via choice and 5% via noul. If failure costs 100 units and a perfect review costs 15, the choice forecast triggers a review that costs 10 more than proceeding in expectation. [Explore the simulated policy costs](results/policy.csv).

**Correct probabilities do not guarantee representative samples.** Gemini 2.5 Flash Lite reported 50% heads for a fair coin but generated 120 heads in 150 JSON-constrained draws. The [sampling data](results/sampling.csv) also report invalid outputs and repetition within sequences.

## Run offline

From the repository root, use Python 3.10 or newer. These commands use the standard library and saved responses. They require no API key or model download.

```sh
python3 -m unittest -v
python3 analyze.py
python3 match.py
python3 marginal.py
python3 compare.py
python3 crossover_report.py
python3 build_report.py
```

For fresh calls, see the [collection guide](REPRODUCE.en.md). Live calls can incur charges. The report narrative describes the archived run.

## Explore the evidence

| Question | Files |
|---|---|
| Which distributions and reference formulas did we use? | [Case generator](cases.py) · [All 91 cases](results/cases.csv) |
| What did each API receive and return? | [OpenRouter main requests](results/solo.jsonl) · [Local BEV requests](results/bev_solo.jsonl) |
| How sensitive are results to format and wording? | [Prompt variants](results/decisions.jsonl) · [Matched and repeat tests](results/matched.csv) |
| How do scores vary by family? | [Grouped scores](results/summary.csv) · [Scoring code](analyze.py) |

Eight decision models ran through [OpenRouter Decisions](https://openrouter.ai/docs/guides/features/decisions). [BEV](https://huggingface.co/avbiswas/bev-decider-0.4B) ran locally. The study measures these interfaces on fixed synthetic English prompts. It cannot establish which calibration methods a provider used, or how a model will perform on a production workload.
