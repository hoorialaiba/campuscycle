"""Find the dates, months and years a question asks about."""
import re

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]
_NAME = (r"(january|february|march|april|may|june|july|august|september|october|november|december"
         r"|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)")
_PATTERN = re.compile(
    r"\b(?:(?P<iy>20\d\d)-(?P<im>0[1-9]|1[0-2])(?:-(?P<id>\d\d))?"
    rf"|(?:(?P<d1>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?)?(?P<mon>{_NAME[1:-1]})\b\.?"
    r"(?:\s+(?P<d2>\d{1,2})(?:st|nd|rd|th)?\b)?(?:,?\s*(?:of\s+)?(?P<my>20\d\d))?"
    r"|(?P<year>20\d\d))\b", re.I)


def _matcher(year, month, day):
    def match(stamps):
        keep = stamps.notna()
        if year:
            keep &= stamps.dt.year == year
        if month:
            keep &= stamps.dt.month == month
        if day:
            keep &= stamps.dt.day == day
        return keep

    return match


def find_periods(question: str) -> list[tuple[str, object]]:
    """Return [(label, function selecting matching timestamps)] for each period mentioned."""
    found = {}
    for m in _PATTERN.finditer(question):
        year = int(m["iy"] or m["my"] or m["year"] or 0)
        month, day = int(m["im"] or 0), int(m["id"] or m["d1"] or m["d2"] or 0)
        if m["mon"]:
            word = m["mon"].lower()
            # "may" and "mar" are also ordinary words: require a year, a day or "in/of/during" before them.
            before = question[: m.start()].rstrip().lower()
            if word in ("may", "mar") and not (year or day or re.search(r"\b(in|of|during|and)$", before)):
                continue
            month = next(i for i, name in enumerate(MONTHS, 1) if name.startswith(word[:3]))
        label = " ".join(str(p) for p in (day or "", MONTHS[month - 1].title() if month else "", year or "") if p)
        if month and not year:
            label += " (all years)"
        found[label] = _matcher(year, month, day)
    return list(found.items())
