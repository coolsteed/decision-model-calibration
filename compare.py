"""Generate a compact comparison of all model/family pairs from saved records."""

from pathlib import Path
from statistics import mean

from analyze import CASES, MODELS, load, tv

NAMES = {
    "jev": "Jev",
    "gemini": "Gemini",
    "liquid": "Liquid",
    "ms": "Microsoft",
    "clef": "Clef",
    "kev": "Kev",
    "nemotron": "Nemotron",
    "bev": "BEV",
    "luna": "Luna",
}
GROUPS = {
    "fair": "公平硬币",
    "explicit": "明示硬币概率",
    "urn": "红蓝球",
    "uniform": "整数均匀",
    "categorical": "非均匀多分类",
    "binomial": "二项",
    "hypergeom": "超几何",
    "poisson": "泊松",
    "geometric": "几何",
    "normal": "正态",
    "exponential": "指数",
    "pareto": "帕累托",
    "iid": "独立历史",
    "markov": "马尔可夫",
    "posterior": "未知偏置后验",
    "routing": "任务失败率",
    "bayes": "告警后验",
    "rare": "小概率",
    "control": "已知结果对照",
}

if __name__ == "__main__":
    pred = load()
    lines = [
        "# 各模型分布恢复误差",
        "",
        "单位为百分点。每格是同组题的平均 TV × 100，越小越好。行内加粗标出按未舍入值最小的结果，不能据此认为差异显著。已知结果对照不计入随机题总分。",
        "",
    ]
    for mode, title in [
        ("choice", "单发 choice"),
        ("noul", "单发二元 noul"),
        ("given", "多分类直接提供概率后再问 choice"),
    ]:
        lines += [
            "## " + title,
            "",
            "| 题组 | 题数 | " + " | ".join(NAMES.values()) + " |",
            "|---|" + "---:|" * (len(NAMES) + 1),
        ]
        for group, label in GROUPS.items():
            names = [
                n
                for n, c in CASES.items()
                if c["group"] == group and mode in pred["jev", n]
            ]
            if not names:
                continue
            vals = [
                mean(tv(CASES[n]["p"], pred[m, n][mode]) for n in names) * 100
                for m in NAMES
            ]
            cells = [
                f"**{v:.2f}**" if abs(v - min(vals)) < 1e-9 else f"{v:.2f}"
                for v in vals
            ]
            lines.append(f"| {label} | {len(names)} | " + " | ".join(cells) + " |")
        lines += [""]
    lines += ["## 请求模型标识", ""] + [
        f"- {name} — `{MODELS[m]}`" for m, name in NAMES.items()
    ]
    lines += [
        "",
        "[实验方法及局限](README.md) · [逐题概率](results/scores.csv) · [完整汇总](results/summary.csv)",
    ]
    Path("comparison.md").write_text("\n".join(lines) + "\n")
