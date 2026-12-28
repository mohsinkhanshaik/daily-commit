"""Credibility-weighted story ranking for AI Pulse (day 58).

scoring.py rates how important a story looks and attribution.py rates how
firm its claims are, but nothing joined them, so a rumor could outrank a
confirmed deal. This module blends the two into one ranking.
Design: importance is multiplied by a factor that runs from FLOOR to 1.0 as
confidence goes from 0 to 1. The floor keeps a big rumor visible instead of
burying it. An item with no factual sentences gets a neutral 0.5, since
missing evidence is not the same as weak evidence. Each result keeps both
inputs and its rank change, so a reader can see why a story moved.
Stdlib only, plus the sibling modules.
"""
from dataclasses import dataclass

from attribution import confidence, extract
from models import Category, NewsItem
from scoring import score

FLOOR = 0.6
NEUTRAL = 0.5

@dataclass
class Ranked:
    item: NewsItem
    importance: float
    confidence: float
    final: float
    moved: int = 0

def item_confidence(item):
    """Average claim certainty of the summary, or NEUTRAL when it is empty."""
    claims = extract(item.summary)
    return confidence(claims) if claims else NEUTRAL

def blend(importance, conf, floor=FLOOR):
    """Scale importance by a factor between floor and 1.0."""
    return round(importance * (floor + (1.0 - floor) * conf), 2)

def rank(items, day=None, today=None, floor=FLOOR):
    """Return Ranked rows, best first; moved > 0 means the story climbed."""
    rows = []
    for item in items:
        importance = score(item, day, today)
        conf = item_confidence(item)
        rows.append(Ranked(item, importance, conf, blend(importance, conf, floor)))
    rows.sort(key=lambda row: row.importance, reverse=True)
    before = {id(row): place for place, row in enumerate(rows)}
    rows.sort(key=lambda row: row.final, reverse=True)
    for place, row in enumerate(rows):
        row.moved = before[id(row)] - place
    return rows

def format_row(row):
    """One aligned text line per story."""
    return "%5.2f  imp %5.2f  conf %.2f  move %+d  %s" % (
        row.final, row.importance, row.confidence, row.moved, row.item.headline)

if __name__ == "__main__":
    rumor = NewsItem(
        "Amazon in talks with OpenAI and Meta",
        "Amazon is reportedly in talks with OpenAI and Meta over shopping agents. "
        "People familiar with the matter expect slow progress on data sharing.",
        "Example", "https://example.com/a", Category.PRODUCTS)
    firm = NewsItem(
        "Export bill bars Nvidia Blackwell sales",
        "Congress passed the bill on December 21. It bars Nvidia Blackwell sales to China.",
        "Example", "https://example.com/b", Category.POLICY)
    for ranked in rank([rumor, firm]):
        print(format_row(ranked))
