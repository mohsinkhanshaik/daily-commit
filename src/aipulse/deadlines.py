"""Forward-looking date extraction for AI Pulse (day 59).

timeline.py only looks back, so this module collects dates still ahead of the
digest day: laws taking effect, outages ending, models due in a quarter.
Design: one regex finds full dates, month-year, quarters and bare years. A
vague date resolves to the last day of its period and "precision" says how
vague it was. A date without a year takes the year nearest the digest day, so
"January 4" in a December digest means next month. The nearest cue word in the
sentence sets the kind; a date with no cue is dropped as background detail.
"""
import calendar
import re
from dataclasses import dataclass
from datetime import date

from models import NewsItem

MONTHS = {calendar.month_name[n].lower()[:3]: n for n in range(1, 13)}
NAME = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
        r"|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
DATE_RE = re.compile(
    r"\b(?P<month>" + NAME + r") (?P<day>\d{1,2})\b(?:,? (?P<year>20\d\d)\b)?"
    r"|\b(?P<month2>" + NAME + r") (?P<year2>20\d\d)\b"
    r"|\bQ(?P<quarter>[1-4]) (?P<year3>20\d\d)\b"
    r"|\b(?:by|in|until|from|through|calendar) (?P<year4>20\d\d)\b", re.I)
CUES = {
    "starts": r"\b(?:takes? effect|took effect|effective|begins?|starts?|starting|resets?)\b",
    "ends": r"\b(?:until|through|expires?|ends?)\b",
    "due": r"\b(?:by|deadline|due|no later than)\b",
    "planned": r"\b(?:expect(?:s|ed)?|plan(?:s|ned)?|will|scheduled|sold out)\b",
}

@dataclass
class Deadline:
    when: date
    precision: str
    kind: str
    headline: str

def resolve(match, day):
    """Return (date, precision), or None for an impossible date."""
    part = match.groupdict()
    if part["day"]:
        years = [int(part["year"])] if part["year"] else [day.year + n for n in (-1, 0, 1)]
        month, number = MONTHS[part["month"][:3].lower()], int(part["day"])
        found = [date(y, month, number) for y in years
                 if 1 <= number <= calendar.monthrange(y, month)[1]]
        return (min(found, key=lambda d: abs((d - day).days)), "day") if found else None
    year, month, precision = part["year4"], 12, "year"
    if part["month2"]:
        year, month, precision = part["year2"], MONTHS[part["month2"][:3].lower()], "month"
    if part["quarter"]:
        year, month, precision = part["year3"], int(part["quarter"]) * 3, "quarter"
    return date(int(year), month, calendar.monthrange(int(year), month)[1]), precision

def nearest_kind(sentence, start, end):
    """Kind of the cue closest to the date, or None when there is no cue."""
    gaps = [(max(start - hit.end(), hit.start() - end, 0), kind)
            for kind, cue in CUES.items() for hit in re.finditer(cue, sentence, re.I)]
    return min(gaps)[1] if gaps else None

def upcoming(items, day):
    """Deadlines on or after the digest day across all items, soonest first."""
    rows = []
    for item in items:
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", item.summary):
            for match in DATE_RE.finditer(sentence):
                resolved = resolve(match, day)
                kind = nearest_kind(sentence, match.start(), match.end())
                if resolved and kind and resolved[0] >= day:
                    rows.append(Deadline(*resolved, kind, item.headline))
    return sorted(rows, key=lambda row: row.when)

if __name__ == "__main__":
    demo = [NewsItem("Frontier law", "It took effect on January 1. Audits start in 2028."),
            NewsItem("Bank outage", "Hit on December 25, it lasts until January 4."),
            NewsItem("Robot models", "Two larger models are due in Q1 2027.")]
    for row in upcoming(demo, date(2027, 1, 1)):
        print(row.when, row.precision, row.kind, row.headline)
