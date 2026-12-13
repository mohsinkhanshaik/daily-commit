"""Legal action extraction for AI Pulse (day 54).

AI news increasingly runs through courtrooms: authors sue labs over
training data, regulators open probes, prosecutors charge chip
smugglers, and settlements put a price on content. policy.py tracks
what governments decide; this module tracks who takes whom to court.
Design: a flat table maps each kind (sue, probe, charge, settle, rule)
to verb phrases; compile_patterns builds one regex per kind:
capitalized actor, verb, capitalized target. Text is split into
sentences so a dollar amount only attaches to actions in its own
sentence. For settle the actor pays; otherwise the target is exposed.
"""

import re
from dataclasses import dataclass

PARTY = r"([A-Z][A-Za-z0-9&.-]*(?: [A-Z][A-Za-z0-9&.-]*){0,3})"
MONEY = re.compile(r"\$(\d+(?:\.\d+)?) ?(billion|million|B|M)\b")
VERBS = {
    "sue": r"sues|sued|filed suit against|is suing",
    "probe": r"opened a probe into|is investigating|subpoenaed",
    "charge": r"charged|indicted|charges",
    "settle": r"settles with|settled with|reached a settlement with",
    "rule": r"ruled against|ruled for|sided with",
}

@dataclass
class LegalAction:
    actor: str
    kind: str
    target: str
    amount_usd: float
    raw: str

def compile_patterns():
    patterns = {}
    for kind, verbs in VERBS.items():
        patterns[kind] = re.compile(PARTY + r" (?:" + verbs + r") " + PARTY)
    return patterns
PATTERNS = compile_patterns()

def money_in(sentence):
    m = MONEY.search(sentence)
    if not m:
        return 0.0
    scale = 1e9 if m.group(2) in ("billion", "B") else 1e6
    return float(m.group(1)) * scale

def extract_actions(text):
    actions = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        amount = money_in(sentence)
        for kind, pattern in PATTERNS.items():
            for m in pattern.finditer(sentence):
                actions.append(LegalAction(m[1], kind, m[2], amount, m[0]))
    return actions

def by_target(actions):
    grouped = {}
    for act in actions:
        grouped.setdefault(act.target, []).append(act)
    return grouped

def exposure(actions):
    totals = {}
    for act in actions:
        payer = act.actor if act.kind == "settle" else act.target
        totals[payer] = totals.get(payer, 0.0) + act.amount_usd
    return totals

if __name__ == "__main__":
    sample = ("The Justice Department charged Megaspeed with chip diversion. "
              "Thomson Reuters sued Ross Intelligence over legal headnotes. "
              "Acme Labs settled with Book Authors for $1.5 billion. "
              "The FTC is investigating Example AI over chatbot safety.")
    found = extract_actions(sample)
    for act in found:
        print("%-7s %-22s -> %s" % (act.kind, act.actor, act.target))
    for name, usd in sorted(exposure(found).items()):
        print("exposure %-16s $%.2fB" % (name, usd / 1e9))
