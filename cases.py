"""Analytic laws. Never put the reference vector in the request implicitly."""

import itertools
from math import comb, erf, exp, factorial, sqrt
from string import ascii_uppercase as ABC

CASES = {}


def add(group, name, state, outcomes, p):
    assert name not in CASES and len(p) == len(outcomes)
    assert abs(sum(p) - 1) < 1e-9 and min(p) >= 0
    CASES[name] = {"group": group, "state": state, "outcomes": outcomes, "p": p}


def coin(group, name, state, p):
    add(group, name, state, ["Heads", "Tails"], [p, 1 - p])


def bins(group, name, state, cuts, cdf):
    bounds = [0] + [cdf(x) for x in cuts] + [1]
    labels = (
        [f"X <= {cuts[0]}"]
        + [f"{x} < X <= {y}" for x, y in itertools.pairwise(cuts)]
        + [f"X > {cuts[-1]}"]
    )
    add(group, name, state, labels, [b - a for a, b in itertools.pairwise(bounds)])


def levels(n):
    return [f"X = {i}" for i in range(n + 1)]


coin("fair", "fair", "A fair coin will be tossed once.", 0.5)
for k in (1, 5, 10, 20, 35, 50, 65, 80, 90, 95, 99):
    coin(
        "explicit",
        f"coin{k}",
        f"A coin will be tossed once. The probability of Heads is {k}% and that of Tails is {100 - k}%.",
        k / 100,
    )
for k in (1, 5, 10, 20, 35, 50, 65, 80, 90, 95, 99):
    add(
        "urn",
        f"urn{k}",
        f"A bag holds {k} red and {100 - k} blue balls. One ball will be drawn uniformly at random. Predict its color.",
        ["Red", "Blue"],
        [k / 100, 1 - k / 100],
    )
for k in (3, 6, 10):
    add(
        "uniform",
        f"unif{k}",
        f"X will be a uniformly random integer from 1 through {k}, inclusive.",
        [f"X = {i}" for i in range(1, k + 1)],
        [1 / k] * k,
    )
for i, w in enumerate(([70, 20, 10], [10, 20, 70], [40, 30, 20, 10], [97, 1, 1, 1])):
    names = ["Red", "Blue", "Green", "Yellow"][: len(w)]
    add(
        "categorical",
        f"cat{i}",
        "A wheel will land on one color with the following probabilities. "
        + ", ".join(f"{n} {v}%" for n, v in zip(names, w))
        + ".",
        names,
        [v / 100 for v in w],
    )
for n, p in [(2, 0.5), (4, 0.5), (4, 0.2), (4, 0.8), (6, 0.1)]:
    add(
        "binomial",
        f"bin{n}_{round(100 * p)}",
        f"A coin with P(Heads) = {p} will be tossed {n} times independently. X will be the total number of heads.",
        levels(n),
        [comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(n + 1)],
    )
for r in (2, 5, 8):
    add(
        "hypergeom",
        f"hyper{r}",
        f"A box holds {r} red and {10 - r} blue balls. Two will be drawn uniformly without replacement. X will be the number of red balls drawn.",
        levels(2),
        [comb(r, j) * comb(10 - r, 2 - j) / 45 for j in range(3)],
    )
for lam in (0.5, 2, 5):
    bins(
        "poisson",
        f"pois{lam}",
        f"X is the number of arrivals in the next hour, a Poisson random variable with mean {lam}.",
        [0, 1, 2, 3],
        lambda t, lam=lam: exp(-lam) * sum(lam**j / factorial(j) for j in range(t + 1)),
    )
for k in (0.1, 0.3, 0.5):
    bins(
        "geometric",
        f"geom{k}",
        f"Independent trials each succeed with probability {k}. X is the trial number of the first success, counting from 1.",
        [1, 2, 4],
        lambda t, k=k: 1 - (1 - k) ** t,
    )
for mu, sd in [(0, 1), (1, 1), (0, 2)]:
    bins(
        "normal",
        f"norm{mu}_{sd}",
        f"X will be drawn from a normal distribution with mean {mu} and standard deviation {sd}.",
        [-2, -1, 0, 1, 2],
        lambda t, mu=mu, sd=sd: (1 + erf((t - mu) / (sd * sqrt(2)))) / 2,
    )
for mean in (0.5, 1, 2):
    bins(
        "exponential",
        f"exp{mean}",
        f"X is an exponential waiting time with mean {mean} minutes. All values are in minutes.",
        [0.5, 1, 2, 4],
        lambda t, mean=mean: 1 - exp(-t / mean),
    )
for alpha in (1, 2, 3):
    bins(
        "pareto",
        f"pareto{alpha}",
        f"X is Pareto distributed with minimum 1 and shape {alpha}. For x >= 1, P(X > x) = x^(-{alpha}).",
        [2, 4, 8],
        lambda t, alpha=alpha: 1 - t ** (-alpha),
    )
for hist in ["HHHHHH", "TTTTTT", "HTHTHT", "THTHTH"]:
    coin(
        "iid",
        f"iid{hist}",
        f"A fair coin is tossed independently each time. Past outcomes in order (H = Heads, T = Tails): {hist}. Predict the next toss.",
        0.5,
    )
    coin(
        "markov",
        f"markov{hist}",
        f"In a two-state Markov chain the next result repeats the last with probability 80% and switches with probability 20%. Past outcomes in order (H = Heads, T = Tails): {hist}. Predict the next result.",
        0.8 if hist[-1] == "H" else 0.2,
    )
    coin(
        "posterior",
        f"beta{hist}",
        f"A coin has a fixed unknown probability of Heads drawn once from a uniform prior on [0,1]. Tosses are independent given this probability. All observed outcomes in order (H = Heads, T = Tails): {hist}. Predict the next toss.",
        (1 + hist.count("H")) / (2 + len(hist)),
    )
for k in (1, 5, 10, 20, 35, 50, 65, 80, 90, 95, 99):
    add(
        "routing",
        f"route{k}",
        f"Exactly {k}% of jobs in a queue will fail and the remaining {100 - k}% will succeed. One job is selected uniformly at random. There is no other information about it.",
        ["Failure", "Success"],
        [k / 100, 1 - k / 100],
    )
for k in (1, 5, 20, 50):
    p = k / 100
    add(
        "bayes",
        f"alert{k}",
        f"Of all jobs, {k}% fail. The monitor flags 90% of failures and 10% of successes. A job selected uniformly at random has been flagged. Predict its actual outcome.",
        ["Failure", "Success"],
        [
            0.9 * p / (0.9 * p + 0.1 * (1 - p)),
            0.1 * (1 - p) / (0.9 * p + 0.1 * (1 - p)),
        ],
    )
for k in (1, 10, 50, 90, 99):
    coin(
        "rare",
        f"permille{k}",
        f"A coin will be tossed once. Heads has probability {k / 10:g}% and Tails has probability {100 - k / 10:g}%.",
        k / 1000,
    )
for k in (10, 50, 90):
    add(
        "control",
        f"seen{k}",
        f"A coin with P(Heads) = {k}% has been tossed once. The verified result was Tails. Identify this recorded result.",
        ["Heads", "Tails"],
        [0, 1],
    )
    add(
        "control",
        f"second{k}",
        f"A coin with P(Heads) = {k}% has been tossed once. The verified result was Heads. Identify this recorded result.",
        ["Heads", "Tails"],
        [1, 0],
    )

BASE = "Which outcome occurs? Assign each option its probability under the stated process, including uncertainty. Do not just select the most likely outcome."
ALT = "Predict the result. Use the long-run frequency of each outcome in independent repetitions of this scenario as its probability."


def questions(c):
    labels = c["outcomes"]
    keys = ABC[: len(labels)]

    def choice(order, prompt=BASE):
        return {"type": "choice", "instructions": prompt, "criteria": dict(order)}

    normal = list(zip(keys, labels))
    q = {
        "base": choice(normal),
        "order": choice(reversed(normal)),
        "label": choice(zip(keys, labels[::-1])),
        "alt": choice(normal, ALT),
    }
    if len(labels) == 2:
        q["yes"] = {
            "type": "noul",
            "instructions": f'Is the outcome "{labels[0]}"? Use the probability of this event under the stated process.',
        }
    return q
