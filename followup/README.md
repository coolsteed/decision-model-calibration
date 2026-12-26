# choice 和 noul 的配对实验

[离线中文报告](choice-noul.html) · [模型汇总](summary.csv) · [逐题数据](cases.csv) · [题组](families.csv) · [复测](repeat.csv) · [完整请求与响应](requests.jsonl)

本轮与原来的 4,125 条请求分开保存。在仓库根目录运行 `python3 crossover_report.py` 即可根据已有记录重算 CSV 和 HTML，无需密钥。运行 `python3 -m unittest -q` 检查设计。若要重新采集，在空目录中使用带有 OPENROUTER_API_KEY 的环境运行 `python3 /path/to/repo/crossover.py --collect`，会产生 API 费用。采集器按请求键断点续跑，渲染时需回到含模板的项目目录。

每条请求只问一道题。对每个模型，55 道二元题中 coin1 与 fair 的每种条件各请求五次，其余各一次。总计 8 × (55 + 2 × 4) × 7 = 3,528 次。复测序号用于区分重复请求，实际提交顺序经打乱。按题等权，先计算各次绝对误差，再在题内和题间依次求平均。

| 条件 | 类型 | 问题字段名 | 措辞 | 选项键 |
|---|---|---|---|---|
| original | choice | base | 原始分配指令 | A/B |
| key | choice | yes | 原始分配指令 | A/B |
| choice_direct | choice | yes | 直接问 | A/B |
| noul_direct | noul | yes | 直接问 | 无 |
| choice_frequency | choice | yes | 频率 | A/B |
| noul_frequency | noul | yes | 频率 | 无 |
| labels | choice | yes | 直接问 | Yes/No |

`truth_pct` 和 `q_*` 为理论概率与平均预测概率，按百分数存储。其余误差和差值以百分点为单位。每项对照的方向由 [CONTRASTS](../crossover_analysis.py) 定义。正的格式差值表示 noul 误差更低。每个模型的原始误差差距等于问题字段名变化、原版改为直接问法、直接问法下更换接口三个差值之和。

`interaction` 等于直接问法的格式差值减频率问法的格式差值。`movement_*` 表示同一题的两次条件平均预测之差的绝对值。`leave_group_min/max` 为依次去掉一个题组后两种措辞等权的格式差值范围，用于检查结果是否由单一题组驱动，不是置信区间。

## Jev 措辞追试

在主实验中观察到长期频率问法的误差后，另外发出 756 次请求。保留同样的 55 个题号和复测安排，交叉比较两种接口与五种措辞，再加上两个 choice 对照。题目的字段名一律为 yes。追试同时重跑了基线，避免把前后两个批次混作一次测量。每轮独立汇总。

[追加原始记录](wording.jsonl) · [逐题追试](wording_cases.csv) · [追试采集脚本](../wording_check.py)

新采集时需在同一空目录中再运行 `python3 /path/to/repo/wording_check.py --collect`。复现存档无需联网。两轮合计 4,284 次正式请求，费用约 0.0311 美元，未计入连通性预试。HTML 的文字分析针对本次存档数据。
