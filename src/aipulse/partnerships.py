"""Partnership and alliance extraction for AI Pulse (day 55).

AI news is full of deals that are neither funding rounds nor acquisitions:
cloud capacity agreements, chip supply pacts, model distribution deals and
joint ventures. This module finds those sentences in digest text and turns
them into Partnership records with both parties, the deal kind and any
dollar value. It relies on a small verb lexicon instead of a parser, so it
stays stdlib only and predictable: a sentence counts only when a deal verb
sits between two capitalised names. Sentences that open with a common word
such as "The" can still yield a false left party; later modules can filter
parties against the entities lexicon.
"""
import re
from dataclasses import dataclass

KINDS = {"partner": "partnership", "team": "partnership",
         "alliance": "alliance", "joint venture": "joint-venture",
         "supply": "supply", "license": "licensing",
         "integrate": "integration"}
NAME = r"([A-Z][A-Za-z0-9&-]*(?: [A-Z][A-Za-z0-9&-]*)*)"
VERBS = "|".join(KINDS)
DEAL = re.compile(NAME + r" (?:\w+ ){0,3}?(" + VERBS + r")\w*(?: up)? (?:with |to )?" + NAME)
MONEY = re.compile(r"\$(\d+(?:\.\d+)?)\s*(billion|million|B|M)\b")


@dataclass
class Partnership:
    left: str
    right: str
    kind: str
    value_usd: float = 0.0
    sentence: str = ""


def parse_money(text):
    """Return the first dollar figure in text as a float, or 0.0."""
    match = MONEY.search(text)
    if not match:
        return 0.0
    scale = 1e9 if match.group(2) in ("billion", "B") else 1e6
    return float(match.group(1)) * scale


def split_sentences(text):
    """Split on sentence-ending punctuation followed by whitespace."""
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [part.strip() for part in parts if part.strip()]


def extract(text):
    """Return every Partnership mentioned in a block of text."""
    found = []
    for sentence in split_sentences(text):
        match = DEAL.search(sentence)
        if not match or match.group(1) == match.group(3):
            continue
        deal = Partnership(match.group(1), match.group(3), KINDS[match.group(2)])
        deal.value_usd = parse_money(sentence)
        deal.sentence = sentence
        found.append(deal)
    return found


def by_company(deals):
    """Map each company to the sorted list of its counterparties."""
    graph = {}
    for deal in deals:
        graph.setdefault(deal.left, set()).add(deal.right)
        graph.setdefault(deal.right, set()).add(deal.left)
    return {name: sorted(peers) for name, peers in sorted(graph.items())}


if __name__ == "__main__":
    sample = ("Nvidia will supply Microsoft with Rubin racks in a $4.5 billion deal. "
              "Perplexity teamed up with Samsung to ship agents on phones. "
              "Prices rose again this week.")
    deals = extract(sample)
    for deal in deals:
        print(deal.kind, deal.left, "->", deal.right, deal.value_usd)
    print(by_company(deals))
