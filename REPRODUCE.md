# 复现与数据索引

[项目首页](README.zh-CN.md) · [English](REPRODUCE.en.md)

在项目根目录运行，采集客户端和离线分析仅依赖 Python 3.10+ 标准库，本次使用 3.12。离线复算不需要 API 密钥。

```sh
python3 -m unittest -v
python3 analyze.py
python3 match.py
python3 marginal.py
python3 compare.py
python3 crossover_report.py
python3 build_report.py
```

[中文报告](calibration-report.html)和[英文报告](calibration-report.en.html)由 build_report.py 读取两份模板、共享样式和界面脚本生成，展示本次固定实验。若使用新的模型或数据，需同步更新模板中对本轮结果的文字解读。

## 措辞与接口对照实验

[首轮](crossover.py)包含 [3,528 次请求](followup/requests.jsonl)，[Jev 追试](wording_check.py)包含 [756 次请求](followup/wording.jsonl)。[独立报告脚本](crossover_report.py)重算这两批的 CSV 并生成中文专题页。中英文主报告直接读取存档，原实验的 4,125 次请求单独统计。详见[对照条件和统计方法](followup/README.md)。

## 数据布局

[场景生成器](cases.py)保存全部英文状态、选项和解析真值。每个 JSONL 行包含提交的请求、返回体和 UTC 时间，模型版本、提供商和费用见 response。每个文件内 key 唯一。没有保存授权头。请求并发，文件顺序不代表实验顺序。

| 目的 | OpenRouter 原始记录 | 本地原始记录 | 离线产物 |
|---|---|---|---|
| 单一 choice 主测 | [solo](results/solo.jsonl) | [bev_solo](results/bev_solo.jsonl) | [分组对比](comparison.md) |
| 二元 noul 或多分类给定答案 | [diag](results/diag.jsonl) | [bev_diag](results/bev_diag.jsonl) | [逐题](results/scores.csv) |
| 同状态批量问题 | [decisions](results/decisions.jsonl) | [bev](results/bev.jsonl) | [聚合](results/summary.csv) |
| 匹配措辞与复测 | [match](results/match.jsonl) | — | [追试](results/matched.csv) |
| 分项独立是非题 | [marginal](results/marginal.jsonl) | — | [可加性](results/marginal.csv) |
| 通用生成模型 | [chat](results/chat.jsonl) · [constrained](results/constrained.jsonl) | — | [报告概率](results/chat_reports.csv) · [抽样](results/sampling.csv) |

- scores 中 choice、noul、given 都是单独请求。base、order、label、alt、yes 来自同批。order 反转原键值对的发送顺序，label 保持键顺序并反转选项描述的映射，alt 改写指令，yes 为同批的二元提问。shift_vs_solo 与 shift_vs_batched 分别相对 choice 与 base 计算 TV。
- [cases](results/cases.csv) 的 outcomes、p 与 scores 的 q 使用相同语义顺序。summary 中 all_random 排除 control。TV 和概率存为 0–1 的小数。matched 中 yes 对应同文案 choice，base 是追加复测。marginal 中 q 为各自独立的原始值，normalized 为除以总和的向量。
- [policy](results/policy.csv) 假设失败损失 100，复核完全有效，比较成本为 2、8、15、25、40 时的动作与期望损失。regret 表示按预测值行动比已知真值多付出的期望成本。
- sampling 中 single 与 constrained 都是每次单独请求，sequence 只收恰好 64 个合法字符，prefix64 只收至少 64 个合法字符的前 64 位。首尾空白去除。switch 统计各条序列内相邻值的变化率，lag6_match 统计相隔 6 位的相同率，不跨请求连接。chat_reports 仅接受数字向量且概率和误差不超过 0.005，成功后归一化。聊天模型返回的文本仅当数据解析，未执行其中任何代码。

## 线上复测

先在终端或密钥管理器中设置环境变量 `OPENROUTER_API_KEY`。客户端直接读取该变量，请勿将密钥写入仓库。脚本会消耗 API 额度，批量重跑前可先试 3 题。

```sh
python3 run.py --models jev gemini --cases fair coin1 pareto3 --solo --out rerun/probe.jsonl
```

要保留已交付的原始记录，请在新的工作目录运行完整采集。相同输出路径会跳过已经写入的相同请求。以下命令使用 Bash 或 Zsh，从项目根目录开始。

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

请在另一个终端进入项目根目录，用 uv 和 [requirements-bev.txt](requirements-bev.txt) 创建 Python 3.12 推理环境，再启动本地服务。首次运行会下载指定版本的模型权重。使用时请遵守 [BEV 模型许可](https://huggingface.co/avbiswas/bev-decider-0.4B)。

```sh
uv venv --python 3.12
uv pip install -r requirements-bev.txt
OMP_NUM_THREADS=4 .venv/bin/bev-decider serve --model avbiswas/bev-decider-0.4B --revision cf5138b5b465343d09c3b4fbd71eaca36d989d34 --device cpu --precision fp32 --port 8008
```

回到 rerun/new 所在终端，接着运行以下命令。match 和 marginal 加 --collect 会调用在线接口。模型可能更新，提供商和返回值可能变化。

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
