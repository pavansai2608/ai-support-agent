"""Dates, times, free slots and money. All arithmetic is done here, never by a model."""

import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
# Days ahead. The model is asked for the English words, but sometimes repeats the customer's.
RELATIVE_DAYS = {
    "today": 0, "aaj": 0, "आज": 0, "eeroju": 0, "ఈరోజు": 0, "ఈ రోజు": 0,
    "tomorrow": 1, "kal": 1, "कल": 1, "repu": 1, "రేపు": 1,
    "day_after_tomorrow": 2, "parso": 2, "परसों": 2, "ellundi": 2, "ఎల్లుండి": 2,
}  # fmt: skip
OTHER_WEEKDAYS = [
    ("somvar", "सोमवार", "somavaram", "సోమవారం"),
    ("mangalvar", "मंगलवार", "mangalavaram", "మంగళవారం"),
    ("budhvar", "बुधवार", "budhavaram", "బుధవారం"),
    ("guruvar", "गुरुवार", "guruvaram", "గురువారం"),
    ("shukravar", "शुक्रवार", "shukravaram", "శుక్రవారం"),
    ("shanivar", "शनिवार", "shanivaram", "శనివారం"),
    ("ravivar", "रविवार", "aadivaram", "ఆదివారం"),
]

Interval = tuple[datetime, datetime]


def resolve_date(reference: str, today: date) -> date | None:
    """Turns "tomorrow", "friday", "2026-01-05", "05-01-2026" or "05/01" into a date."""
    reference = reference.strip().lower()
    if reference in RELATIVE_DAYS:
        return today + timedelta(days=RELATIVE_DAYS[reference])
    for number, others in enumerate(OTHER_WEEKDAYS):
        if reference == WEEKDAYS[number] or reference in others:
            return today + timedelta(days=(number - today.weekday()) % 7)
    try:
        parts = [int(part) for part in re.split(r"[-/.]", reference)]
        if len(parts) == 3:
            if parts[0] > 31:  # year first
                return date(*parts)
            day, month, year = parts  # the order dates are written in India, and by us
            return date(year + 2000 if year < 100 else year, month, day)
        day, month = parts
        found = date(today.year, month, day)
        return found if found >= today else date(today.year + 1, month, day)
    except ValueError:
        return None


def resolve_time(hour: int, minute: int, period: str | None, opens: time) -> time | None:
    """12-hour wording to a time. Without am/pm, an hour before opening means the afternoon."""
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    if period == "pm" and hour < 12:
        hour += 12
    elif period == "am" and hour == 12:
        hour = 0
    elif period is None and 1 <= hour < min(opens.hour, 12):
        hour += 12
    return time(hour, minute)


def day_slots(
    day: date,
    opens: time,
    closes: time,
    minutes: int,
    closed_weekdays: list[int],
    busy: list[Interval],
    now: datetime,
    zone: ZoneInfo,
) -> list[datetime]:
    """Every start time on that day that is in the future and overlaps nothing."""
    if day.weekday() in closed_weekdays:
        return []
    length = timedelta(minutes=minutes)
    start = datetime.combine(day, opens, zone)
    end = datetime.combine(day, closes, zone)
    slots = []
    while start + length <= end:
        if start > now and not any(
            start < until and begin < start + length for begin, until in busy
        ):
            slots.append(start)
        start += length
    return slots


def nearest(slots: list[datetime], wanted: time | None, count: int = 3) -> list[datetime]:
    """The free slots closest to the time the customer asked for, in clock order."""
    if wanted is None:
        return slots[:count]
    target = wanted.hour * 60 + wanted.minute
    closest = sorted(slots, key=lambda s: abs(s.hour * 60 + s.minute - target))[:count]
    return sorted(closest)


def show_time(moment: datetime | time) -> str:
    return moment.strftime("%I:%M %p").lstrip("0")


def show_date(day: date) -> str:
    return day.strftime("%d-%m-%Y")


def rupees(paise: int) -> str:
    whole, rest = divmod(paise, 100)
    return f"Rs. {whole}.{rest:02d}" if rest else f"Rs. {whole}"
