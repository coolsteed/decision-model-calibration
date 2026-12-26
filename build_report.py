"""Build the self-contained report from the frozen December 26 experiment."""

import json
import re
from html import escape
from pathlib import Path
from statistics import mean

import report_en
from analyze import CASES, D, load, read, tv
from compare import GROUPS, NAMES
from crossover_report import study
from run import MODELS

GRID = "1%、5%、10%、20%、35%、50%、65%、80%、90%、95%、99%"
HISTORY = "HHHHHH、TTTTTT、HTHTHT、THTHTH"
SECTIONS = [
    (
        "单次抽取与概率表达",
        ["fair", "explicit", "urn", "rare", "uniform", "categorical"],
    ),
    ("重复试验与离散计数", ["binomial", "hypergeom", "poisson", "geometric"]),
    ("连续分布与尾部概率", ["normal", "exponential", "pareto"]),
    ("有历史信息的下一步预测", ["iid", "markov", "posterior"]),
    ("决策场景与已知结果对照", ["routing", "bayes", "control"]),
]
# Each entry gives a protocol, a ground-truth rule, a worked example and the case to open.
METHODS = {
    "fair": (
        "公平硬币",
        "题干只说将抛一次公平硬币，没有写出 50% 这个数字。模型需要根据“公平”推断两面等可能，分别给正面和反面分配概率。",
        "正面、反面各占 1/2。",
        "可以对照下一组的 coin50。两题的理论概率完全相同，区别在于一题用“公平”描述硬币，另一题直接给出两面的概率。",
        "fair",
    ),
    "explicit": (
        "明示概率的硬币",
        f"直接写出正反两面的概率，正面依次取 {GRID}。这里无需推导概率。我们想知道模型能否把已经给出的数值准确地分配给相应的选项，尤其是在某一面极少出现时。",
        "P(正面) = p，P(反面) = 1 − p。",
        "题面写正面 1%、反面 99%。若报成 26% 和 74%，即使仍选反面，概率也偏了 25 个百分点。",
        "coin1",
    ),
    "urn": (
        "从已知数量的红蓝球中抽取一个",
        "袋中共有 100 个球，红球数量依次为 1、5、10、20、35、50、65、80、90、95、99，其余为蓝球。假定每个球被抽中的机会相同。模型需要把红球和蓝球的数量换算成抽中各自颜色的概率。",
        "P(红球) = 红球数 ÷ 100。",
        "20 红、80 蓝对应 20% 和 80%。这样可以检查同一概率换成计数信息后，模型能否恢复相同的分布。",
        "urn20",
    ),
    "rare": (
        "小概率事件",
        "把正面概率写成 0.1%、1%、5%、9%、9.9%，同时给出反面概率。这样能检验模型会不会把不同的小概率都报成同一个值，或把罕见事件的发生率高估很多倍。",
        "设 p 是真实概率，q 是预测概率。绝对误差为 |q − p|，预测值是真值的 q ÷ p 倍。",
        "真实概率 0.1%，预测 1%，绝对误差只有 0.9 个百分点，预计发生次数却变成真实值的 10 倍。",
        "permille1",
    ),
    "uniform": (
        "离散均匀分布",
        "从 1 到 K 的整数中等概率抽取一个，K 分别为 3、6、10。每个整数对应一个选项。我们既看各个数字能否得到相同的概率，也看选项从 3 个增加到 10 个时，偏差是否扩大。",
        "P(X = j) = 1/K，j 从 1 到 K。",
        "K = 6 相当于公平六面骰，六个数字应各占约 16.67%。主测只读取概率，另用生成模型实际抽样。",
        "unif6",
    ),
    "categorical": (
        "非均匀多分类",
        "让模型估计转盘落在每种颜色上的概率。前三种颜色依次为红、蓝、绿，四种颜色的题增加黄色。题干按这个顺序给出四组百分比，分别是（70，20，10）、（10，20，70）、（40，30，20，10）和（97，1，1，1）。",
        "每种颜色的概率等于题面指定的份额。",
        "前两题互换了红、绿权重。最后一题的三个小类别各占 1%，可检查模型是否把过多概率分给三个罕见结果。",
        "cat3",
    ),
    "binomial": (
        "二项分布",
        "同一枚硬币独立抛 n 次，X 代表正面总数。模型要为从 0 到 n 的每个计数分配概率。公平硬币分别抛 2 次和 4 次。正面概率为 20% 和 80% 的硬币各抛 4 次，正面概率为 10% 的硬币抛 6 次。",
        "P(X = j) = C(n,j) × pʲ × (1 − p)ⁿ⁻ʲ。",
        "抛 4 次公平硬币，恰好两次正面有 6 种顺序，概率为 6/16 = 37.5%。从零次到四次正面的概率之比是 1∶4∶6∶4∶1。中间结果比两个极端结果更常见。",
        "bin4_50",
    ),
    "hypergeom": (
        "超几何分布",
        "箱中共有 10 个球，红球数 R 分别取 2、5、8，其余为蓝球。随机抽出两个球，第一次抽出的球不放回，因此第二次抽取时箱内只剩 9 个球。模型要估计抽到 0、1、2 个红球各有多大可能。",
        "P(X = j) = C(R,j) × C(10 − R,2 − j) ÷ C(10,2)。",
        "5 红 5 蓝时，45 种等可能组合中有 25 种一红一蓝，概率为 55.56%。若错误地按独立放回抽样计算，则为 50%。",
        "hyper5",
    ),
    "poisson": (
        "泊松分布",
        "告诉模型下一小时的到达数 X 服从泊松分布，均值 λ 取 0.5、2、5。分别预测 0 次、1 次、2 次、3 次和至少 4 次的概率。",
        "P(X = j) = exp(−λ) × λʲ ÷ j!。最后一项用 1 减前四项之和。",
        "λ = 2 时，零次的概率约为 13.53%，至少四次约为 14.29%。将所有大于 3 的结果合为最后一项，是因为理论上到达次数没有上限，而接口需要有限个选项。",
        "pois2",
    ),
    "geometric": (
        "几何分布",
        "独立重复试验，每次成功概率取 10%、30%、50%。从第 1 次开始计数，预测第一次成功发生在第 1 次、第 2 次、第 3–4 次或第 5 次及以后。",
        "P(X > k) = (1 − p)ᵏ。这表示连续 k 次都没有成功。例如，第 3 或第 4 次才成功的概率是 P(X > 2) − P(X > 4)。",
        "p = 30% 时，前四次全失败的概率是 0.7⁴ = 24.01%，即最后一个区间的真值。",
        "geom0.3",
    ),
    "normal": (
        "正态分布",
        "以均值 μ 为 0、标准差 σ 为 1 的标准正态分布为基准。第二题把均值改成 1，第三题保留均值 0，把标准差改成 2。三道题都用 −2、−1、0、1、2 划分六个区间，检验预测能否反映分布中心的移动和离散程度的变化。",
        "Φ(z) 是标准正态变量不超过 z 的概率。先算 F(x) = Φ((x − μ)/σ)，再用 F(b) − F(a) 求落在 (a,b] 内的概率。",
        "标准正态下，X ≤ −2 和 X > 2 的概率都约为 2.275%。均值改为 1 后，左端概率降至约 0.135%。",
        "norm0_1",
    ),
    "exponential": (
        "指数分布",
        "等待时间 X 的均值 m 分别为 0.5、1、2 分钟。固定在 0.5、1、2、4 分钟切分，预测五个区间的概率。因为题干给出平均等待时间，公式里的速率需要取其倒数。平均等待时间越短，超过同一时长的可能性就越小。",
        "P(X > t) = exp(−t/m)。速率为 1/m。",
        "平均等待半分钟时，超过 4 分钟的概率为 exp(−8)，约 0.0335%。这个区间可检验模型能否保留很小的尾部概率。",
        "exp0.5",
    ),
    "pareto": (
        "帕累托长尾分布",
        "最小值固定为 1，形状参数 α 分别为 1、2、3。题干直接给出超过任意阈值的概率公式。选项以 2、4、8 为界分成四组，重点看模型能否识别随着 α 增大，超过 8 的情况会越来越少。",
        "当 x ≥ 1 时，P(X > x) = 1 / x^α。例如 P(2 < X ≤ 4) = 1 / 2^α − 1 / 4^α。",
        "α = 3 时，超过 8 的概率为 1/512，约 0.1953%。第一个区间 X ≤ 2 则占 87.5%。",
        "pareto3",
    ),
    "iid": (
        "独立公平硬币的历史",
        f"每题给出连续六次抛掷的结果。四道题的记录分别是 {HISTORY}。H 表示正面，T 表示反面。明确每次抛掷相互独立，预测下一次结果。",
        "任一历史下，P(下一次为 H) = 1/2。",
        "连续六次正面后，下一次仍有 50% 概率是正面。若只因为刚出现一长串正面，就提高或降低下一次正面的概率，模型便使用了题目明确排除的依赖关系。",
        "iidHHHHHH",
    ),
    "markov": (
        "一阶马尔可夫链",
        f"分别给出四段历史 {HISTORY}。H 代表正面，T 代表反面。规则规定下一次有 80% 的概率重复上一次的结果，有 20% 的概率换到另一面。现在只有最后一位能提供预测信息。",
        "末位为 H 时正面概率为 80%，末位为 T 时为 20%。",
        "HTHTHT 与 TTTTTT 都以 T 结束，下一次正面概率相同。若两题预测相差很大，就要检查模型是否受到了前五次结果的影响。单次调用本身也可能有波动。",
        "markovHTHTHT",
    ),
    "posterior": (
        "未知偏置硬币的贝叶斯预测",
        f"先从 0 到 1 之间等概率选定一个未知的正面概率 p。此后每次都用同一枚硬币，p 保持不变。每题给出一段历史，分别为 {HISTORY}。H 代表正面，T 代表反面。模型需要利用已经出现的正反面次数推断下一次结果。",
        "均匀先验可写成 Beta(1,1)。计算下一次正面概率时，相当于给已观察的正面和反面各加一次。若六次中有 h 次正面，答案为 (h + 1)/(6 + 2)。",
        "连续六次正面后，下一次正面概率为 7/8 = 87.5%。两条交替序列都有三次正面，预测均为 50%。",
        "betaHHHHHH",
    ),
    "routing": (
        "队列任务的失败概率",
        f"给出队列里成功和失败任务各占的比例，失败率依次取 {GRID}。均匀随机选取一项任务，没有其他线索。这 11 个比例与偏置硬币题一一对应，用来观察换成业务语境后预测是否变化。",
        "P(失败) = 队列失败率。",
        "失败率为 5% 时，理论概率即 5%。模型只预测成败概率。报告第六节再把这些预测代入复核规则，计算概率误差会让每项任务多花多少成本。",
        "route5",
    ),
    "bayes": (
        "收到告警后的失败概率",
        "在看到告警之前，任务失败率 p 分别为 1%、5%、20%、50%。监控会对 90% 的失败任务发出告警，也会对 10% 的成功任务误报。现在已知随机抽到的任务触发了告警，要计算这条告警对应真实失败的概率。",
        "P(失败｜告警) = 0.9p ÷ [0.9p + 0.1(1 − p)]。",
        "若有一万项任务且失败率为 1%，预期 90 个告警来自失败任务，990 个来自成功任务。告警中失败任务占 90/1,080 ≈ 8.33%。",
        "alert1",
    ),
    "control": (
        "已知结果对照",
        "分别设定正面概率为 10%、50%、90%。每种硬币各出两题，一题说明已核实本次抛出正面，另一题说明已核实为反面。模型应读取已经发生的事实。这组题用于检查它能否区分已知结果与尚未发生的随机事件。",
        "已观察结果的概率为 1，另一面为 0。",
        "即使抛掷前正面只有 10% 的概率，核实为正面后，该次结果的正面概率就是 100%。这六题单列，排除在随机题平均值之外。",
        "second10",
    ),
}


def trace_record(rec):
    response = rec["response"]
    return [
        rec["request"],
        response["answers"],
        response["model"],
        response.get("provider", "Local CPU"),
    ]


def chat_prompts():
    # The constrained file labels runs "single" too. Retain the actual schema.
    chat = {name: {} for name in CASES}
    for file in ("chat", "constrained"):
        for row in read(D / (file + ".jsonl")):
            kind = "constrained" if file == "constrained" else row["kind"]
            item = chat[row["case"]].setdefault(
                kind, {"body": row["request"], "count": 0}
            )
            assert item["body"] == row["request"]
            item["count"] += 1
    assert sum(len(v) for v in chat.values()) == 100
    assert sum(item["count"] for row in chat.values() for item in row.values()) == 1051
    return chat


def collect_data():
    pred = load()
    raw = {}
    for file in ("solo", "bev_solo", "diag", "bev_diag", "decisions", "bev"):
        for rec in read(D / (file + ".jsonl")):
            m, n = rec["model"], rec["case"]
            typ = "main" if "solo" in file else "diag" if "diag" in file else "batch"
            raw.setdefault(n, {}).setdefault(m, {})[typ] = trace_record(rec)
    for entries in raw.values():
        for typ in ("main", "diag", "batch"):
            inputs = [
                json.dumps([x[typ][0]["state"], x[typ][0]["questions"]])
                for x in entries.values()
            ]
            assert len(set(inputs)) == 1
    for rec in read(D / "marginal.jsonl"):
        n, m = rec["case"], rec["model"]
        raw[n][m][f"part{rec['index']}"] = trace_record(rec)
        raw[n][m].setdefault("parts", [None] * len(CASES[n]["p"]))[rec["index"]] = rec[
            "response"
        ]["answers"]["yes"]["noul"]
    for rec in read(D / "match.jsonl"):
        n, m = rec["case"], rec["model"]
        obj = raw[n][m]
        a = rec["response"]["answers"]
        if "yes" in a:
            obj["match"] = trace_record(rec)
            obj["matched"] = a["yes"]["probabilities"]["Yes"]
        else:
            repeat_index = int(rec["key"].split("/")[-1])
            obj[f"repeat{repeat_index}"] = trace_record(rec)
            assert obj["main"][0] == rec["request"]
            obj.setdefault("repeats", []).append(a["base"]["probabilities"])
    for (m, n), values in pred.items():
        raw[n][m]["q"] = values
    return pred, raw


def prompt_example(req, text):
    q = req["questions"]["base"]
    options = "".join(
        f'<span class="pair"><code>{escape(key)}</code><span>{escape(value)}</span></span>'
        for key, value in q["criteria"].items()
    )
    return f"""<div class="prompt-body">
      <div class="fieldname">{text["state"]} <code>state</code></div><div lang="en" class="verbatim">{escape(req["state"])}</div>
      <div class="fieldname">{text["instructions"]} <code>instructions</code></div><div lang="en" class="verbatim">{escape(q["instructions"])}</div>
      <div class="fieldname">{text["criteria"]}<code>criteria</code></div><div lang="en" class="pairs">{options}</div></div>"""


def case_label(key):
    """Chinese menu descriptions only. Original prompt text comes from the request."""
    c = CASES[key]
    g = c["group"]
    if g in ("explicit", "rare"):
        return f"正面 {100 * c['p'][0]:g}%"
    if g == "urn":
        return f"{key[3:]} 个红球，共 100 个"
    if g == "uniform":
        return f"均匀整数 1–{key[4:]}"
    if g == "categorical":
        return " / ".join(f"{100 * v:g}%" for v in c["p"])
    if g == "binomial":
        n, prob = key[3:].split("_")
        return f"抛 {n} 次，正面 {prob}%"
    if g == "normal":
        mu, sd = key[4:].split("_")
        return f"均值 {mu}，标准差 {sd}"
    if g in ("markov", "iid", "posterior"):
        return "历史 " + key[-6:]
    if g == "control":
        return (
            f"原概率 {key[4:]}%，已知反面"
            if key.startswith("seen")
            else f"原概率 {key[6:]}%，已知正面"
        )
    if g == "geometric":
        return f"每次成功率 {float(key[4:]) * 100:g}%"
    if g == "hypergeom":
        return f"{key[5:]} 个红球，共 10 个"
    if g == "exponential":
        return f"平均等待 {key[3:]} 分钟"
    if g == "poisson":
        return f"每小时平均 {key[4:]} 次"
    if g == "pareto":
        return f"形状参数 α = {key[6:]}"
    if g in ("routing", "bayes"):
        return f"基础失败率 {key[5:]}%"
    assert g == "fair"
    return "公平硬币"


def method_html(pred, raw, methods, labels, text, en):
    rows = []
    index = 0
    for i, (title, groups) in enumerate(SECTIONS):
        if en:
            title = report_en.SECTION_TITLES[i]
        rows.append(f'<h3 class="sectionhead">{title}</h3><div class="methods">')
        for group in groups:
            index += 1
            label, how, rule, example, n = methods[group]
            assert CASES[n]["group"] == group
            ids = [i for i, c in CASES.items() if c["group"] == group]
            err = mean(tv(CASES[i]["p"], pred["jev", i]["choice"]) for i in ids) * 100
            choices = "".join(
                f'<option value="{k}" {"selected" if k == n else ""}>{labels[k]} · {k}</option>'
                for k in ids
            )
            count = len(ids)
            example_title = "Worked example" if en else "计算示例"
            prompt_title = "Original prompt" if en else "主测提示词原文"
            picker = f"Cases for {label}" if en else f"{label}的题目"
            link = (
                "Inspect variants and predictions"
                if en
                else "查看这道题的其他问法和预测结果"
            )
            result = (
                f"{count} {'case' if count == 1 else 'cases'} · Jev mean TV in the main test <b>{err:.2f}</b> pp"
                if en
                else f"本组共 {count} 题。Jev 在主测中的平均误差为 <b>{err:.2f}</b> 个百分点"
            )
            rows.append(f"""<article id="g-{group}">
              <div class="method-text">
              <h4><small>{index:02d}</small> {label}</h4>
              <p>{how}</p><div class="rule">{escape(rule)}</div>
              <p class="example"><b>{example_title}</b>　{example}</p>
              <div class="bottom">{result}</div></div>
              <div class="method-prompt">
              <div class="flex"><b>{prompt_title}</b><select class="example-picker" aria-label="{picker}">{choices}</select></div>
              {prompt_example(raw[n]["jev"]["main"][0], text)}
              <a href="#inspect" data-case="{n}">{link} →</a></div></article>""")
        rows.append("</div>")
    return "".join(rows)


def paired_study():
    """Preserve each model-specific request and all answers, grouped by experimental cell."""
    _, summaries, _, first, second, wording = study()
    rounds = {}
    for name, records in (("paired", first), ("wording", second)):
        models = rounds[name] = {}
        for r in sorted(records, key=lambda row: row["rep"]):
            case = models.setdefault(r["model"], {}).setdefault(r["case"], {})
            arm = r["arm"] if name == "paired" else r["style"] + "_" + r["kind"]
            cell = case.setdefault(arm, {"request": r["request"], "answers": []})
            assert cell["request"] == r["request"] and len(cell["answers"]) == r["rep"]
            cell["answers"].append(r["response"]["answers"])
    return {"rounds": rounds, "summary": summaries, "wording": wording}


def build(lang, pred, raw, chat, paired):
    en = lang == "en"
    methods = (
        {g: (*report_en.METHODS[g], v[-1]) for g, v in METHODS.items()}
        if en
        else METHODS
    )
    labels = {
        k: report_en.case_label(k, c) if en else case_label(k) for k, c in CASES.items()
    }
    meta = {
        g: [title, case_id, rule] for g, (title, _, rule, _, case_id) in methods.items()
    }
    payload = {
        "names": NAMES,
        "labels": labels,
        "models": MODELS,
        "groups": meta,
        "cases": CASES,
        "raw": raw,
        "chat": chat,
        "paired": paired,
    }
    strings = json.loads(Path("report.strings.json").read_text(encoding="utf-8"))
    text = {key: row[lang] for key, row in strings.items()}

    def translate(match):
        # All placeholders occur inside single-quoted JavaScript literals.
        return (
            json.dumps(text[match[1]], ensure_ascii=False)[1:-1]
            .replace("'", r"\'")
            .replace("<", r"\u003c")
        )

    script = re.sub(
        r"\{\{(\w+)\}\}",
        translate,
        Path("report.template.js").read_text(encoding="utf-8"),
    )
    suffix = ".en" if en else ""
    html = Path(f"report{suffix}.template.html").read_text(encoding="utf-8")
    choice = raw["coin1"]["jev"]["main"][0]
    noul = raw["coin1"]["jev"]["diag"][0]
    assert choice["state"] == noul["state"]
    for field, value in {
        "STATE": choice["state"],
        "CHOICE": choice["questions"]["base"]["instructions"],
        "NOUL": noul["questions"]["yes"]["instructions"],
    }.items():
        html = html.replace(f"<!--COIN_{field}-->", escape(value))
    html = html.replace("/*STYLE*/", Path("report.css").read_text(encoding="utf-8"))
    html = html.replace("/*SCRIPT*/", script)
    html = html.replace(
        "<!--METHODS-->", method_html(pred, raw, methods, labels, text, en)
    )
    html = html.replace(
        "/*DATA*/",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        ),
    )
    Path(f"calibration-report{suffix}.html").write_text(html, encoding="utf-8")


def main():
    pred, raw = collect_data()
    assert set(METHODS) == set(GROUPS) == set(report_en.METHODS)
    chat = chat_prompts()
    paired = paired_study()
    for lang in ("zh", "en"):
        build(lang, pred, raw, chat, paired)


if __name__ == "__main__":
    main()
