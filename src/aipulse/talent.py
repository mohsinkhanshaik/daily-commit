"""Executive and talent move extraction for AI Pulse (day 53).

AI news is full of people moving: a CEO steps down, a chief scientist
leaves to found a lab, a researcher joins a board. These moves are an
early signal of where talent and strategy are flowing, and no earlier
module captures them. This module scans news text for a person name
next to a move verb and returns one TalentMove per match, with the
move kind (join, leave, appoint, found) and the organization after it.
Design: a flat table maps each kind to verb phrases; compile_patterns
turns each into one regex: a capitalized name, the verb, an optional
"the" or "board of", then a capitalized organization. Names are not
checked against a lexicon, so callers can filter results through
entities.py. net_flow gives a simple +1/-1 talent balance per org.
Stdlib only.
"""

import re
from dataclasses import dataclass

NAME = r"([A-Z][a-z]+(?: [A-Z][a-z]+){1,2})"
ORG = r"([A-Z][A-Za-z0-9&-]*(?: [A-Z][A-Za-z0-9&-]*){0,3})"
VERBS = {
    "join": r"joins|joined|is joining",
    "leave": r"leaves|left|resigns from|resigned from|departs",
    "appoint": r"named CEO of|appointed to|named to|promoted at",
    "found": r"co-founded|founded|launches|launched",
}


@dataclass
class TalentMove:
    person: str
    kind: str
    org: str
    raw: str


def compile_patterns():
    patterns = {}
    for kind, verbs in VERBS.items():
        body = NAME + r" (?:" + verbs + r") (?:the )?(?:board of )?" + ORG
        patterns[kind] = re.compile(body)
    return patterns


PATTERNS = compile_patterns()


def extract_moves(text):
    moves = []
    for kind, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            moves.append(TalentMove(m.group(1), kind, m.group(2), m.group(0)))
    return sorted(moves, key=lambda mv: text.find(mv.raw))


def moves_by_org(moves):
    grouped = {}
    for mv in moves:
        grouped.setdefault(mv.org, []).append(mv)
    return grouped


def net_flow(moves):
    flow = {}
    for mv in moves:
        delta = -1 if mv.kind == "leave" else 1
        flow[mv.org] = flow.get(mv.org, 0) + delta
    return flow


if __name__ == "__main__":
    sample = ("Daniel Kokotajlo joins the board of Longrun. "
              "Jeff Dean co-founded Discovery Loop with Google veterans. "
              "Sonia Joseph launched World Mechanics after Meta. "
              "Eric Steinberger left Magic to start an alignment lab.")
    found = extract_moves(sample)
    for mv in found:
        print("%-8s %-18s %s" % (mv.kind, mv.person, mv.org))
    for org, delta in sorted(net_flow(found).items()):
        print("flow", org, "%+d" % delta)
