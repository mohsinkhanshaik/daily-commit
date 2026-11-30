"""Benchmark score extraction for AI Pulse (day 51).

Launch stories back their claims with numbers on named tests: "5 of 6 IMO
problems", "118 of 120 on Putnam", "72.4% on SWE-bench Verified". This
module pulls those (benchmark, score) pairs out of plain text so later
modules can chart how fast the frontier moves on each test.
Design: a small lexicon maps surface names to canonical benchmarks, one
regex finds scores written as a percent or as "a of b" / "a/b", and each
score is paired with the benchmark name closest to it in the same
sentence. Every score is normalized to a 0-100 percent for comparison.
Stdlib only, so it runs on any digest.
"""

import re
from dataclasses import dataclass

BENCHMARKS = {"swe-bench": "SWE-bench", "gpqa": "GPQA", "mmlu": "MMLU",
              "imo": "IMO", "putnam": "Putnam", "arc-agi": "ARC-AGI",
              "aime": "AIME", "humanity's last exam": "HLE", "hle": "HLE"}
NAME = re.compile(r"\b(" + "|".join(re.escape(k) for k in BENCHMARKS) + r")\b", re.I)
SCORE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent|(?:of|/)\s*(\d+(?:\.\d+)?))")


@dataclass
class BenchmarkScore:
    benchmark: str
    raw: str
    percent: float
    sentence: str


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def to_percent(value, total):
    if total is None:
        return float(value)
    return round(100.0 * float(value) / float(total), 1) if float(total) else 0.0


def nearest_name(names, position):
    best = min(names, key=lambda m: abs(m.start() - position))
    return BENCHMARKS[best.group(1).lower()]


def extract_scores(text):
    found = []
    for sentence in split_sentences(text):
        names = list(NAME.finditer(sentence))
        if not names:
            continue
        for m in SCORE.finditer(sentence):
            percent = to_percent(m.group(1), m.group(2))
            if percent > 100:
                continue
            bench = nearest_name(names, m.start())
            found.append(BenchmarkScore(bench, m.group(0), percent, sentence))
    return found


def best_by_benchmark(scores):
    best = {}
    for item in scores:
        if item.benchmark not in best or item.percent > best[item.benchmark].percent:
            best[item.benchmark] = item
    return best


if __name__ == "__main__":
    sample = ("DeepSeekMath-V2 solved 5 of 6 IMO 2025 problems at gold level. "
              "It also scored 118/120 on the 2024 Putnam. "
              "A rival claims 72.4% on SWE-bench Verified and 61 percent on GPQA. "
              "Revenue rose 830% year over year.")
    scores = extract_scores(sample)
    for item in scores:
        print("%-10s %-10s %5.1f%%" % (item.benchmark, item.raw, item.percent))
    for name, item in sorted(best_by_benchmark(scores).items()):
        print("best", name, item.percent)
