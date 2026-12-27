"""Attribution and certainty extraction for AI Pulse (day 57).

Digest stories mix confirmed facts with second-hand reports: "SK hynix says",
"Caixin reported", "Trump reportedly decided". Scoring treats them alike
today. This module labels each sentence so later modules can weigh it.
Design: one ordered rule list maps a cue pattern to a certainty level and
the first match wins, so hedged wording outranks a plain "says". A second
pattern pulls out the speaker when one sits right before a speech verb or
after "according to". Commentary after "Why it matters:" is cut off first,
because it is editorial text and not a claim. Stdlib only.
"""
import re
from dataclasses import dataclass

RULES = [
    ("rumored", re.compile(r"\b(reportedly|rumou?r\w*|in talks|people familiar)\b", re.I)),
    ("planned", re.compile(r"\b(plans? to|will|expects? to|aims? to)\b", re.I)),
    ("reported", re.compile(r"\b(reports?|reported|according to)\b", re.I)),
    ("claimed", re.compile(r"\b(says?|said|claims?|claimed)\b", re.I)),
]
WEIGHTS = {"stated": 1.0, "claimed": 0.8, "reported": 0.7, "planned": 0.5, "rumored": 0.3}
NAME = r"((?:[A-Z][\w&.-]*|SK hynix)(?: [A-Z][\w&.-]*){0,3})"
BEFORE = re.compile(NAME + r" (?:says?|said|claims?|claimed|reports|reported)\b")
AFTER = re.compile(r"[Aa]ccording to (?:the )?" + NAME)

@dataclass
class Claim:
    sentence: str
    certainty: str
    speaker: str = ""

def split_claims(text):
    """Drop the editorial tail, then split into sentences."""
    facts = text.split("Why it matters:")[0]
    parts = re.split(r"(?<=[.!?])\s+", facts)
    return [part.strip() for part in parts if part.strip()]

def certainty_of(sentence):
    """Return the first matching level, or 'stated' when no cue is found."""
    for level, pattern in RULES:
        if pattern.search(sentence):
            return level
    return "stated"

def speaker_of(sentence):
    """Return who the sentence is attributed to, or an empty string."""
    match = AFTER.search(sentence) or BEFORE.search(sentence)
    return match.group(1).rstrip(".") if match else ""

def extract(text):
    """Return one Claim per factual sentence, in reading order."""
    return [Claim(s, certainty_of(s), speaker_of(s)) for s in split_claims(text)]

def confidence(claims):
    """Average certainty weight from 0 to 1; 0 when there are no claims."""
    if not claims:
        return 0.0
    return round(sum(WEIGHTS[c.certainty] for c in claims) / len(claims), 2)

if __name__ == "__main__":
    sample = ("SK hynix says it has begun mass production of HBM4E. "
              "Samsung reportedly plans to start in March 2027. "
              "Losses reached several million yuan, according to Caixin. "
              "The board approved the fund on December 23. "
              "Why it matters: memory will set the pace.")
    claims = extract(sample)
    for claim in claims:
        print("%-9s %-10s %s" % (claim.certainty, claim.speaker or "-", claim.sentence))
    print("confidence", confidence(claims))
