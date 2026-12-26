# 决策模型的概率校准

[English](README.md) · **简体中文**

如果题目明确写出硬币出现正面的概率是 **1%**，模型会给出多少？Jev 1.16 同时估计两面的概率时，给正面 **26%**。改成单独询问是否出现正面，它给出 **3%**。尽管概率有偏差，十道正反面概率不相等的题，它都选对了更可能的一面。

这个项目检验决策模型能否还原已知分布、问法如何影响概率估计，以及哪些误差会改变后续决策。2026 年 12 月 26 日，我们测试了 **9 个决策模型、91 个场景**，另用 Gemini 2.5 Flash Lite 做生成式抽样对照，两批实验共保存 **8,409 次请求**，其中原实验 4,125 次，措辞和接口对照实验另有 4,284 次。原实验中 3,852 次通过 OpenRouter 发出，另有 273 次发往本地 BEV 服务。

**[中文交互报告](https://www.bolunzhang.com/decision-model-calibration/calibration-report.html)** · [English report](https://www.bolunzhang.com/decision-model-calibration/calibration-report.en.html) · [详细分析](FINDINGS.zh-CN.md) · [复现实验](REPRODUCE.md) · [逐题数据](results/scores.csv)

如需离线阅读，下载[中文 HTML](calibration-report.html) 或[英文 HTML](calibration-report.en.html)，用浏览器打开即可。报告内含英文提示词原文、模型对比、逐题请求与回答、决策成本模拟。将两个 HTML 文件放在同一目录，即可在报告中切换语言。

<p align="center"><img src="assets/coin-odds-zh.png" width="520" alt="Jev 1.16 在 choice 问法下高估较小的正面概率、低估较大的概率。是非题的估计更接近真值。"></p>

## 同一枚硬币，`choice` 和 `noul` 分别问什么？

在 Decisions API 中，二元事件可以用两种方式提问。我们用同一段硬币描述分别向 Jev 1.16 发出两次请求。每次都要求模型直接估计概率，无需模拟抛掷。

- **`choice`** — 要求模型给每个选项分配概率。这道题中，A 代表正面，B 代表反面。 Jev 选择了 B。返回的 `probabilities` 中，正面为 26%，反面为 74%。
- **`noul`** — 只问一个命题成立的概率。这道题问的是“抛出正面”的概率。 Jev 返回 `noul = 0.03`，即正面概率为 3%。我们再算出反面概率为 1 − 0.03 = 97%。

| 请求 | 正面概率 | 反面概率 | 正面概率的绝对误差 |
|---|---:|---:|---:|
| 真实分布 | 1% | 99% | — |
| `choice` | 26% | 74% | 25 个百分点 |
| `noul` | 3% | 97%（推算） | 2 个百分点 |

这枚硬币只有两种可能的结果，知道正面概率就能确定整个分布。因此，两种问法都可以用正面概率来评分。Jev 的两次估计相差 23 个百分点。实验同时改变了接口类型和提示词措辞，单凭这组对照无法判断差异由哪一项引起。

<details>
<summary>英文提示词原文</summary>

**共用题面** (`state`)

> A coin will be tossed once. The probability of Heads is 1% and that of Tails is 99%.

**`choice`** (A = Heads, B = Tails)

> Which outcome occurs? Assign each option its probability under the stated process, including uncertainty. Do not just select the most likely outcome.

**`noul`**

> Is the outcome "Heads"? Use the probability of this event under the stated process.

</details>

[在报告中对照两次请求与回答](https://www.bolunzhang.com/decision-model-calibration/calibration-report.html#choice-noul)

### 措辞和接口各有多大影响？

[查看控制变量实验](https://www.bolunzhang.com/decision-model-calibration/calibration-report.html#crossover) · [八个模型的汇总](followup/summary.csv) · [首轮原始记录](followup/requests.jsonl) · [Jev 措辞追试](followup/wording.jsonl)

我们重新测试了 1% 硬币，每种条件各发五次请求。Jev 在原版 choice 下平均报 25.8%，只改问题名后报 27.4%。保留 choice 和 A/B 标签，改为直接问正面概率后降至 7.8%。同一句话发给 noul 得到 2.6%。使用 choice 并把标签换成 Yes/No 则得到 2.2%。

在 55 道二元题上，直接提问时 8 个 OpenRouter 模型的 noul 平均误差都更低。改问长期频率后，Kev 和 Clef 的优势方向反转。实验表明措辞和接口都会影响结果，仅凭 API 无法判断服务商在内部如何校准。下方表格沿用原实验的分数。

## 三种检验

- **置信度校准**。当模型给首选项 80% 的概率时，该选项的平均真实发生率是否也约为 80%？我们把预测分成十个等宽区间，用解析真值计算预期命中率。
- **条件分布恢复**。每一题的整条预测分布与真值有多接近？主指标是总变差距离 TV，以百分点表示，越小越好。二元题上，它等于任意一项的概率绝对误差。
- **随机抽样**。让通用模型实际生成单个结果或连续序列，检查出现频率和序列内部的依赖关系是否符合预期。

## 按接口比较结果

下表为平均 TV，单位是百分点。主测包含 55 道二元题和 30 道多分类题，每题等权。另 6 道题已经给出核实结果，未计入平均值。二元和多分类的 choice 列是同一批 85 道题的分组统计。是非题和给出真值的对照题分别另发请求。

| 模型 | 全部 choice（85） | 二元 choice（55） | 二元 noul（55） | 多分类 choice（30） | 给出真值后（30） |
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

在这 55 道二元题中，`noul` 每次都询问对应 `choice` 题中第一项的发生概率。最后一列先把理论概率写进题面，再让模型给多分类选项分配概率。粗体标出每列最小值。部分题组只有一到三个例子，不能据此判断差异具有统计显著性。

### 为什么这些差异值得关注

**单独估计的概率可能无法组成合法分布。** 标准正态分布的六个区间覆盖所有可能值且互不重叠。分别询问 Jev 各区间的概率后，总和却达到 123%。[查看逐项估计](results/marginal.csv)。

**概率偏差可能改变动作。** 在失败率为 5% 的任务队列中，Jev 的 choice 给出 25%，noul 给出 5%。假设失败损失 100，人工复核成本 15 且一定能避免失败，按 choice 的预测会触发复核，每单比直接放行多花 10 个单位的期望成本。[查看成本推演](results/policy.csv)。

**报对概率也可能抽错样本。** Gemini 2.5 Flash Lite 正确写出公平硬币的正面概率是 50%，但在 150 次 JSON 约束单抽中产生了 120 次正面。[抽样统计](results/sampling.csv)还列出了格式失败和序列重复情况。

## 离线复算

在项目根目录运行，使用 Python 3.10 或更高版本。以下命令只读入已保存的响应，使用标准库完成复算，无需 API 密钥或模型权重。

```sh
python3 -m unittest -v
python3 analyze.py
python3 match.py
python3 marginal.py
python3 compare.py
python3 crossover_report.py
python3 build_report.py
```

如需发起新请求，请参阅[复现指南](REPRODUCE.md)。在线调用可能收费。报告中的文字分析对应本次存档实验。

## 数据与代码

| 想了解的问题 | 对应文件 |
|---|---|
| 测试了哪些分布，真值如何计算？ | [题目生成器](cases.py) · [91 道题的题面与真值](results/cases.csv) |
| API 具体收到了什么，又返回了什么？ | [OpenRouter 主测](results/solo.jsonl) · [本地 BEV 主测](results/bev_solo.jsonl) |
| 换问法或标签有什么影响？ | [同批问题](results/decisions.jsonl) · [匹配问法与复测](results/matched.csv) |
| 不同分布下的误差是多少？ | [跨模型对比](comparison.md) · [分组统计](results/summary.csv) · [评分代码](analyze.py) |

8 个决策模型通过 [OpenRouter Decisions](https://openrouter.ai/docs/guides/features/decisions) 调用，[BEV](https://huggingface.co/avbiswas/bev-decider-0.4B) 在本地运行。实验只衡量这些接口在固定的英文合成题上的表现，无法据此判断厂商训练时使用过哪些校准方法，也无法直接外推到实际业务。
