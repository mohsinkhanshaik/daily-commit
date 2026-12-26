"""Chip and accelerator mention extraction for AI Pulse (day 56).

Chip news ties compute deals, export controls and earnings together, but
digest text names chips loosely: "Rubin racks", "Trainium4", "TPUs", "the
L20". This module matches those names against a small vendor lexicon and
returns ChipMention records with the vendor, the chip family, an optional
generation number and the sentence it came from. A lexicon is used instead
of a capitalised-word pattern because chip names collide with ordinary
words; each family is listed once with its vendor so lookups stay a plain
dict scan. Export-control context is flagged separately so the policy
module can join on it later.
"""
import re
from dataclasses import dataclass

FAMILIES = {"Blackwell": "Nvidia", "Rubin": "Nvidia", "Hopper": "Nvidia",
            "H20": "Nvidia", "L20": "Nvidia", "RTX Pro": "Nvidia",
            "MI355": "AMD", "MI450": "AMD", "Instinct": "AMD",
            "Gaudi": "Intel", "TPU": "Google", "Trainium": "Amazon",
            "Inferentia": "Amazon", "Maia": "Microsoft", "MTIA": "Meta",
            "Ascend": "Huawei", "LPU": "Groq"}
CHIP = re.compile(r"\b(" + "|".join(re.escape(f) for f in FAMILIES) + r")[ -]?(\d+)?")
EXPORT_WORDS = ("export", "ban", "curb", "license", "shipment", "china")

@dataclass
class ChipMention:
    vendor: str
    family: str
    generation: int = 0
    export_context: bool = False
    sentence: str = ""

def split_sentences(text):
    """Split on sentence-ending punctuation followed by whitespace."""
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [part.strip() for part in parts if part.strip()]

def is_export_context(sentence):
    """True when the sentence talks about export rules or shipments."""
    lowered = sentence.lower()
    return any(word in lowered for word in EXPORT_WORDS)

def extract(text):
    """Return one ChipMention per chip name found, in reading order."""
    found = []
    for sentence in split_sentences(text):
        flagged = is_export_context(sentence)
        for match in CHIP.finditer(sentence):
            family = match.group(1)
            generation = int(match.group(2)) if match.group(2) else 0
            found.append(ChipMention(FAMILIES[family], family, generation,
                                     flagged, sentence))
    return found

def by_vendor(mentions):
    """Count mentions per vendor, most mentioned first."""
    counts = {}
    for mention in mentions:
        counts[mention.vendor] = counts.get(mention.vendor, 0) + 1
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))

def export_flagged(mentions):
    """Return the distinct families seen in export-control context."""
    return sorted({m.family for m in mentions if m.export_context})

if __name__ == "__main__":
    sample = ("Nvidia paused shipments of the L20 and RTX Pro 5000 to China. "
              "AWS said Trainium4 will use NVLink Fusion. "
              "Google may lease TPUs to Meta.")
    mentions = extract(sample)
    for mention in mentions:
        print(mention.vendor, mention.family, mention.generation, mention.export_context)
    print(by_vendor(mentions))
    print(export_flagged(mentions))
