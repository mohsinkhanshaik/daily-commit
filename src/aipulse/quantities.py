"""Unit-aware quantity extraction for AI Pulse (day 52).

AI stories are dense with magnitudes of very different kinds: a 2.4 GW
campus, a 177B-parameter model, a 1-million-token context window, a
EUR 130 million round. Earlier extractors (compute, markets, benchmarks)
each parse numbers for one domain; this module is the shared layer under
them. It finds every number attached to a known unit, classifies it by
dimension (power, params, tokens, money) and normalizes it to one base
unit, so later modules can compare and sum figures across digests.
Design: one regex for unit words after a number, one for currency before
it, both sharing a scale suffix (k, M, B, T or the word form). Flat
tables map each unit to (dimension, multiplier). Stdlib only.
"""

import re
from dataclasses import dataclass

SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6,
         "b": 1e9, "billion": 1e9, "t": 1e12, "trillion": 1e12}
UNITS = {"gw": ("power_w", 1e9), "gigawatt": ("power_w", 1e9),
         "mw": ("power_w", 1e6), "megawatt": ("power_w", 1e6),
         "parameter": ("params", 1.0), "param": ("params", 1.0),
         "token": ("tokens", 1.0)}
CURRENCIES = {"$": "usd", "usd": "usd", "eur": "eur", "gbp": "gbp"}
NUM = r"(\d+(?:,\d{3})*(?:\.\d+)?)"
SCALE_RE = r"(?:[\s-]*(thousand|million|billion|trillion|k|m|b|t)\b)?"
UNIT_RE = r"[\s-]*(gigawatts?|megawatts?|gw|mw|parameters?|params?|tokens?)\b"
QUANTITY = re.compile(NUM + SCALE_RE + UNIT_RE, re.I)
MONEY = re.compile(r"(\$|\b(?:usd|eur|gbp)\s?)" + NUM + SCALE_RE, re.I)

@dataclass
class Quantity:
    dimension: str
    value: float
    raw: str

def to_number(digits, scale):
    base = float(digits.replace(",", ""))
    return base * SCALE.get((scale or "").lower(), 1.0)

def unit_key(word):
    word = word.lower()
    return word[:-1] if word.endswith("s") else word

def extract_quantities(text):
    found = []
    for m in QUANTITY.finditer(text):
        dimension, mult = UNITS[unit_key(m.group(3))]
        value = to_number(m.group(1), m.group(2)) * mult
        found.append(Quantity(dimension, value, m.group(0).strip(" -")))
    for m in MONEY.finditer(text):
        currency = CURRENCIES[m.group(1).strip().lower()]
        value = to_number(m.group(2), m.group(3))
        found.append(Quantity(currency, value, m.group(0).strip()))
    return found

def totals_by_dimension(quantities):
    totals = {}
    for q in quantities:
        totals[q.dimension] = totals.get(q.dimension, 0.0) + q.value
    return totals

def humanize(value):
    for suffix, factor in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("k", 1e3)):
        if abs(value) >= factor:
            return "%.2f%s" % (value / factor, suffix)
    return "%g" % value

if __name__ == "__main__":
    sample = ("Anthropic signed an LOI for a 2.4 GW campus in Donghae. "
              "Siemens and NVIDIA shared a 100 MW data-center blueprint. "
              "A 177B-parameter model runs on a 12GB phone, and Step 5 "
              "reads a 1-million-token context. Eon raised $250 million "
              "at a $7 billion valuation; Quandela raised EUR 130 million.")
    found = extract_quantities(sample)
    for q in found:
        print("%-8s %-22s %s" % (q.dimension, q.raw, humanize(q.value)))
    for name, total in sorted(totals_by_dimension(found).items()):
        print("total", name, humanize(total))
