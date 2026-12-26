"""English explanatory text for the frozen study. Prompts come from the saved requests."""

SECTION_TITLES = [
    "Single draws and explicit probabilities",
    "Repeated trials and discrete counts",
    "Continuous distributions and tail probabilities",
    "Predicting the next outcome from history",
    "Decision scenarios and observed controls",
]
GRID = "1%, 5%, 10%, 20%, 35%, 50%, 65%, 80%, 90%, 95% and 99%"
HISTORIES = "HHHHHH, TTTTTT, HTHTHT and THTHTH"
METHODS = {
    "fair": (
        "Fair coin",
        "We describe a coin as fair without giving a number. Can the model infer the symmetry and allocate equal probability to heads and tails?",
        "P(Heads) = P(Tails) = 1/2.",
        "Compare this with coin50 in the next group. Both coins have identical odds. Only the second prompt states them explicitly.",
    ),
    "explicit": (
        "Coin with stated odds",
        f"We state both probabilities. The chances of heads are {GRID}. The model can read off the answer. We check whether it preserves those odds, especially near zero and one.",
        "P(Heads) = p and P(Tails) = 1 − p.",
        "With 1% heads and 99% tails, a forecast of 26% and 74% still favors tails. Its probability error is 25 percentage points.",
    ),
    "urn": (
        "Drawing a ball from a bag",
        "A bag of 100 balls contains 1, 5, 10, 20, 35, 50, 65, 80, 90, 95 or 99 red balls. The rest are blue. Each ball is equally likely to be drawn. The model must convert counts to color probabilities.",
        "P(Red) = number of red balls / 100.",
        "With 20 red balls and 80 blue ones, the odds match the 20% coin. This pairing checks whether a change in representation affects the forecast.",
    ),
    "rare": (
        "Rare events",
        "The probability of heads is 0.1%, 1%, 5%, 9% or 9.9%. We provide the complementary probability too. We check whether the model collapses distinct small probabilities into one value or exaggerates rare events.",
        "For a true probability p and a forecast q, absolute error is |q − p|. For p > 0, the ratio q/p measures relative size. A ratio of 2 means the forecast is twice the true probability.",
        "A 1% forecast for a 0.1% event misses by only 0.9 percentage points but predicts ten times as many occurrences.",
    ),
    "uniform": (
        "Uniform integers",
        "Draw one integer uniformly from 1 through K. We use K = 3, 6 and 10, with one option for each integer. We check for favored numbers and whether the error increases with more options.",
        "P(X = j) = 1/K for j from 1 to K.",
        "With K = 6, each face of a fair die has probability 16.67% after rounding. The decision models report probabilities. We ask a separate text model to produce draws.",
    ),
    "categorical": (
        "Unequal category weights",
        "A wheel lands on red, blue, green or, in two cases, yellow. The four sets of percentages in that order are (70, 20, 10), (10, 20, 70), (40, 30, 20, 10) and (97, 1, 1, 1).",
        "Each color has the probability stated in the prompt.",
        "The first two cases swap red and green. In the last case each of three rare colors has a 1% chance. Together these cases test how the model assigns unequal weights to labels.",
    ),
    "binomial": (
        "Binomial counts",
        "A coin lands heads with probability p on each of n independent tosses. Predict the number of heads from 0 to n. We toss fair coins twice or four times, 20% and 80% coins four times each, and a 10% coin six times.",
        "P(X = j) = C(n,j) × pʲ × (1 − p)ⁿ⁻ʲ.",
        "There are six ways to get exactly two heads on four fair tosses. The probability is 6/16 = 37.5%. The probabilities for zero through four heads are proportional to 1, 4, 6, 4 and 1.",
    ),
    "hypergeom": (
        "Hypergeometric counts",
        "A box holds 10 balls, of which R are red and the rest blue. We use R = 2, 5 and 8. Draw twice without replacement. Only nine balls remain for the second draw. Estimate the probability of zero, one or two red balls.",
        "P(X = j) = C(R,j) × C(10 − R,2 − j) / C(10,2).",
        "With five balls of each color, 25 of the 45 possible pairs contain one of each, giving 55.56%. Drawing with replacement would give 50%.",
    ),
    "poisson": (
        "Poisson arrivals",
        "The number of arrivals in an hour follows a Poisson distribution with mean λ = 0.5, 2 or 5. We ask for the probabilities of zero, one, two, three and at least four arrivals.",
        "P(X = j) = exp(−λ) × λʲ / j! Subtract the first four probabilities from one to get the last.",
        "At λ = 2, zero arrivals have probability 13.53% and four or more have probability 14.29%. The last option covers all higher counts because the API needs a finite list.",
    ),
    "geometric": (
        "Geometric waiting time",
        "Repeat independent trials with success probability 10%, 30% or 50%. Starting at trial 1, ask when the first success occurs. The options are trial 1, trial 2, trials 3–4 and trial 5 or later.",
        "P(X > k) = (1 − p)ᵏ. The chance of first succeeding on trial 3 or 4 is P(X > 2) − P(X > 4).",
        "At a 30% success rate, the first four trials all fail with probability 0.7⁴ = 24.01%. This is the probability of the last option.",
    ),
    "normal": (
        "Normal distribution",
        "Start with mean μ = 0 and standard deviation σ = 1. Shift the mean to 1 in the second case. In the third, keep the mean at 0 and double the standard deviation. The same cuts at −2, −1, 0, 1 and 2 test how well forecasts track location and spread.",
        "Let Φ be the standard normal cumulative distribution function. F(x) = Φ((x − μ)/σ). The probability of (a,b] is F(b) − F(a).",
        "Under the standard normal, each tail beyond two standard deviations contains about 2.275%. Moving the mean to 1 reduces the probability below −2 to about 0.135%.",
    ),
    "exponential": (
        "Exponential waiting time",
        "The mean wait m is 0.5, 1 or 2 minutes. Split the time axis at 0.5, 1, 2 and 4 minutes. The prompt gives the mean, so the rate in the formula is its reciprocal. Shorter means make long waits less likely.",
        "P(X > t) = exp(−t/m). The rate is 1/m.",
        "At a mean of half a minute, a wait exceeding four minutes has probability exp(−8), about 0.0335%. This checks whether the model preserves a very small tail.",
    ),
    "pareto": (
        "Pareto tail",
        "The minimum is 1 and the shape α is 1, 2 or 3. The prompt provides the formula for exceeding any threshold. We cut at 2, 4 and 8 to see how well the model tracks the shrinking right tail as α increases.",
        "For x ≥ 1, P(X > x) = 1 / x^α. For example, P(2 < X ≤ 4) = 1 / 2^α − 1 / 4^α.",
        "At α = 3, the probability of exceeding 8 is 1/512, about 0.1953%. The first interval, X ≤ 2, accounts for 87.5%.",
    ),
    "iid": (
        "Independent tosses after a streak",
        f"The last six fair tosses were one of {HISTORIES}. H means heads and T means tails. The prompt explicitly says that tosses are independent. Predict the next outcome.",
        "P(Heads next | any history) = 1/2.",
        "The probability remains 50% after six heads. A systematic increase or decrease after a streak would introduce dependence that the process excludes.",
    ),
    "markov": (
        "First-order Markov chain",
        f"We give the same four histories, {HISTORIES}. H means heads and T means tails. The next result repeats the last with probability 80% and switches with probability 20%. Only the final symbol matters.",
        "P(Heads next) is 80% after H and 20% after T.",
        "HTHTHT and TTTTTT both end in T. A large gap between their forecasts suggests checking sensitivity to earlier outcomes. Variation across repeated calls may also play a role.",
    ),
    "posterior": (
        "Bayesian prediction for an unknown coin",
        f"We draw a fixed probability of heads p uniformly from [0,1] and toss that coin repeatedly. The four observed histories are {HISTORIES}. The model must use the counts of heads and tails to predict the next toss.",
        "A Beta(1,1) prior adds one head and one tail to the observed counts. After h heads in six tosses, P(Heads next) = (h + 1)/(6 + 2).",
        "Six heads in a row give 7/8 = 87.5%. Both alternating histories contain three heads, so each gives 50%.",
    ),
    "routing": (
        "Job failure rates",
        f"The queue has a stated failure rate of {GRID}. We give the success rate too. A job is selected uniformly with no other information. These rates match the coin cases to test sensitivity to the change in context.",
        "P(Failure) equals the failure rate in the queue.",
        "A 5% failure rate gives a 5% chance for the selected job. The model predicts the outcome. Section 6 applies a review policy to the saved forecasts and computes the extra cost.",
    ),
    "bayes": (
        "Failure after an alert",
        "Before observing an alert, the failure rate p is 1%, 5%, 20% or 50%. A monitor flags 90% of failures and 10% of successes. A randomly selected job has triggered an alert. How likely is it to fail?",
        "P(Failure | Alert) = 0.9p / [0.9p + 0.1(1 − p)].",
        "At a 1% failure rate, 10,000 jobs yield an expected 90 true alerts and 990 false ones. The expected fraction of alerts associated with failures is 90/1,080 ≈ 8.33%.",
    ),
    "control": (
        "Observed outcomes",
        "For each prior heads probability of 10%, 50% and 90%, we give two prompts. One says the recorded toss was heads. The other says it was tails. The model must identify the verified result.",
        "The observed outcome has probability one and the other outcome has probability zero.",
        "A coin with a 10% chance of heads can still land heads. Once we have verified the result, its probability for that recorded toss is 100%. We exclude these six controls from the random-case averages.",
    ),
}


def case_label(key, c):
    g = c["group"]
    if g in ("explicit", "rare"):
        return f"{100 * c['p'][0]:g}% heads"
    if g == "urn":
        return f"{key[3:]} red out of 100"
    if g == "uniform":
        return f"Integers 1–{key[4:]}"
    if g == "categorical":
        return " / ".join(f"{100 * v:g}%" for v in c["p"])
    if g == "binomial":
        n, p = key[3:].split("_")
        return f"{n} tosses, {p}% heads"
    if g == "normal":
        mu, sd = key[4:].split("_")
        return f"Mean {mu}, SD {sd}"
    if g in ("markov", "iid", "posterior"):
        return "History " + key[-6:]
    if g == "control":
        return (
            f"{key[4:]}% prior, tails"
            if key.startswith("seen")
            else f"{key[6:]}% prior, heads"
        )
    if g == "geometric":
        return f"{100 * float(key[4:]):g}% success"
    if g == "hypergeom":
        return f"{key[5:]} red out of 10"
    if g == "exponential":
        return f"Mean wait {key[3:]} min"
    if g == "poisson":
        return f"Mean {key[4:]} per hour"
    if g == "pareto":
        return f"Shape α = {key[6:]}"
    if g in ("routing", "bayes"):
        return f"{key[5:]}% base rate"
    assert g == "fair"
    return "Fair coin"
