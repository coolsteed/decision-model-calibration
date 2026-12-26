# Reproduction guide

[Project overview](README.md) · [简体中文](REPRODUCE.md)

## Recompute the archived results

Use Python 3.10 or later from the project root. The archived run used Python 3.12. The analysis and report builder use the standard library and the files in [results](results/) and [followup](followup/). No credentials or model downloads are needed.

```sh
python3 -m unittest -v
python3 analyze.py
python3 match.py
python3 marginal.py
python3 compare.py
python3 crossover_report.py
python3 build_report.py
```

The last command generates [English](calibration-report.en.html) and [Chinese](calibration-report.html) HTML files. The reports share [styles](report.css), [interactive logic](report.template.js) and [localized interface strings](report.strings.json). The English [template](report.en.template.html) and [method descriptions](report_en.py) explain the December 26, 2026 run. The narrative, README tables and chart images are specific to this snapshot. If you collect new data, update those interpretations separately.

## Controlled follow-up

[Round one](crossover.py) crossed two wordings with two formats, with separate controls for the question key, original instructions and labels. The [3,528 calls](followup/requests.jsonl) cover 55 cases and eight models. [Round two](wording_check.py) tested Jev alone with [756 calls](followup/wording.jsonl). Each case has equal weight. We average absolute errors within each cell before averaging across cases. Each round tested coin1 and fair five times per condition and all other cases once.

The [analysis script](crossover_analysis.py) defines the contrasts in [summary.csv](followup/summary.csv). The [standalone builder](crossover_report.py) regenerates the CSVs and the Chinese follow-up page. The main builder reads the archived requests directly. To collect new data, run both collection scripts with `--collect` from a fresh working directory with OPENROUTER_API_KEY set. This incurs charges. Keep the two batches separate from the original 4,125 calls.

## Evidence and file layout

[The case generator](cases.py) defines each state, the ordered outcomes and the analytical reference probabilities. JSONL records include a key, request body, response and UTC timestamp. The client saved no authorization headers. Concurrent jobs finish out of order. Match on case, model and request type.

| Experiment | OpenRouter requests | Local requests | Analysis |
|---|---|---|---|
| Single choice | [solo](results/solo.jsonl) | [BEV solo](results/bev_solo.jsonl) | [Scores](results/scores.csv) |
| Binary noul or supplied multiclass probabilities | [diag](results/diag.jsonl) | [BEV diag](results/bev_diag.jsonl) | [Summary](results/summary.csv) |
| Shared state with multiple questions | [decisions](results/decisions.jsonl) | [BEV batch](results/bev.jsonl) | [Group comparisons in Chinese](comparison.md) |
| Matched instructions and repeats | [match](results/match.jsonl) | — | [Matched results](results/matched.csv) |
| Separate questions per event | [marginal](results/marginal.jsonl) | — | [Probability sums](results/marginal.csv) |
| Text generation | [Chat](results/chat.jsonl) · [Constrained](results/constrained.jsonl) | — | [Reported probabilities](results/chat_reports.csv) · [Samples](results/sampling.csv) |

- In [scores](results/scores.csv), `choice`, `noul` and `given` are single-question calls. The remaining modes share one request per state. `base` repeats the original question, `order` reverses the key-value pairs, `label` reverses the outcome descriptions while keeping the keys fixed, `alt` asks about long-run frequencies and `yes` is a batched binary question.
- Vectors `p` and `q` follow the semantic order in [cases](results/cases.csv). TV in the CSV uses a 0–1 scale. Multiply by 100 for the report values. The `all_random` group excludes the six observed controls. The two `shift_vs_` fields measure TV from the single or batched baseline.
- In [policy](results/policy.csv), failure costs 100 and review prevents failure. The `regret` column measures excess expected cost relative to the optimal decision for the true probability.
- For sampling, `sequence` requires exactly 64 valid characters after trimming whitespace. The exploratory `prefix64` metric takes the first 64 characters of valid strings at least that long. We calculate changes between neighbors and matches six positions apart within each string.

## Optional live collection

Live OpenRouter calls can incur charges. Set the environment variable `OPENROUTER_API_KEY` in your shell or through a secret manager. The client reads the environment directly. Keep credentials out of the repository. For a small probe run the following command from the project root.

```sh
python3 run.py --models jev gemini --cases fair coin1 pareto3 --solo --out rerun/probe.jsonl
```

For a full run, use Bash or Zsh and a fresh output directory. Repeating a command in an existing directory skips identical saved requests. Available models, providers, prices and forecasts may change.

```bash
project="$PWD"
mkdir -p rerun/new
cd rerun/new
models=(jev kev clef nemotron gemini luna liquid ms)
python3 "$project/run.py" --models "${models[@]}" --solo --out results/solo.jsonl
python3 "$project/run.py" --models "${models[@]}"
python3 "$project/diagnostic.py"
python3 "$project/chat.py"
python3 "$project/constrained.py"
```

In a second terminal at the project root, start the local BEV server. The following commands use uv and the Python 3.12 environment captured in [requirements-bev.txt](requirements-bev.txt). The server downloads the pinned weights on first use. Check the [BEV model card and license](https://huggingface.co/avbiswas/bev-decider-0.4B) before use.

```sh
uv venv --python 3.12
uv pip install -r requirements-bev.txt
OMP_NUM_THREADS=4 .venv/bin/bev-decider serve --model avbiswas/bev-decider-0.4B --revision cf5138b5b465343d09c3b4fbd71eaca36d989d34 --device cpu --precision fp32 --port 8008
```

Return to the first terminal in `rerun/new`. The two `--collect` commands below send additional OpenRouter requests. Stop the BEV server after local inference finishes.

```sh
python3 "$project/run.py" --models bev --threads 1 --out results/bev.jsonl
python3 "$project/run.py" --models bev --threads 1 --solo --out results/bev_solo.jsonl
python3 "$project/diagnostic.py" --local
python3 "$project/match.py" --collect
python3 "$project/marginal.py" --collect
python3 "$project/analyze.py"
python3 "$project/compare.py"
python3 "$project/test_bench.py"
```
