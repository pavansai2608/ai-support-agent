from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from backend.agents.draft import yes_or_no
from backend.agents.input_guard import is_bare_contact
from backend.agents.slots import (
    day_slots,
    nearest,
    resolve_date,
    resolve_time,
    rupees,
    show_time,
)

IST = ZoneInfo("Asia/Kolkata")
MONDAY = date(2026, 12, 28)


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("today", MONDAY),
        ("tomorrow", date(2026, 12, 29)),
        ("day_after_tomorrow", date(2026, 12, 30)),
        ("Monday", MONDAY),
        ("friday", date(2027, 1, 1)),
        ("2027-01-05", date(2027, 1, 5)),
        ("30-12", date(2026, 12, 30)),
        ("05-01", date(2027, 1, 5)),
        ("31-02", None),
        ("soon", None),
        ("कल", date(2026, 12, 29)),
        ("రేపు", date(2026, 12, 29)),
        ("kal", date(2026, 12, 29)),
        ("शुक्रवार", date(2027, 1, 1)),
        ("ఆదివారం", date(2027, 1, 3)),
    ],
)
def test_dates_are_worked_out_from_the_customers_words(words, expected):
    assert resolve_date(words, MONDAY) == expected


@pytest.mark.parametrize(
    ("hour", "minute", "period", "expected"),
    [
        (5, 0, "pm", time(17)),
        (5, 30, None, time(17, 30)),
        (10, 0, None, time(10)),
        (12, 0, "am", time(0)),
        (17, 0, None, time(17)),
        (25, 0, None, None),
        (5, 75, "pm", None),
    ],
)
def test_clock_wording_becomes_a_time(hour, minute, period, expected):
    assert resolve_time(hour, minute, period, time(9)) == expected


@pytest.mark.parametrize(("hour", "opens"), [(16, time(17)), (13, time(14))])
def test_an_afternoon_hour_before_opening_is_left_as_it_is(hour, opens):
    assert resolve_time(hour, 0, None, opens) == time(hour)


@pytest.mark.parametrize("message", ["[PHONE_1]", "my number is [PHONE_1].", "मेरा नंबर [PHONE_1] है"])
def test_a_bare_contact_needs_no_model(message):
    assert is_bare_contact(message)


@pytest.mark.parametrize("message", ["make it 5 pm [PHONE_1]", "friday instead, [PHONE_1]"])
def test_a_change_sent_with_a_number_is_read(message):
    assert not is_bare_contact(message)


def slots(**changes):
    arguments = {
        "day": date(2026, 12, 29),
        "opens": time(9),
        "closes": time(11),
        "minutes": 30,
        "closed_weekdays": [],
        "busy": [],
        "now": datetime(2026, 12, 28, 12, tzinfo=IST),
        "zone": IST,
    } | changes
    return [show_time(slot) for slot in day_slots(**arguments)]


def test_slots_fill_the_opening_hours():
    assert slots() == ["9:00 AM", "9:30 AM", "10:00 AM", "10:30 AM"]
    assert slots(minutes=45) == ["9:00 AM", "9:45 AM"]


def test_busy_past_and_closed_times_are_left_out():
    start = datetime(2026, 12, 29, 9, 30, tzinfo=IST)
    assert slots(busy=[(start, start + timedelta(minutes=45))]) == ["9:00 AM", "10:30 AM"]
    assert slots(now=datetime(2026, 12, 29, 10, 0, tzinfo=IST)) == ["10:30 AM"]
    assert slots(closed_weekdays=[1]) == []


def test_nearest_slots_are_offered_in_clock_order():
    free = [datetime(2026, 12, 29, hour, tzinfo=IST) for hour in (9, 10, 14, 16, 18)]
    assert [s.hour for s in nearest(free, time(15))] == [14, 16, 18]
    assert [s.hour for s in nearest(free, None)] == [9, 10, 14]


def test_money_is_formatted_from_whole_paise():
    assert rupees(50000) == "Rs. 500"
    assert rupees(50050) == "Rs. 500.50"


@pytest.mark.parametrize("message", ["yes", "Yes.", "haan ji", "हाँ", "అవును", "ok", "Sare!"])
def test_plain_yes(message):
    assert yes_or_no(message) == "yes"


@pytest.mark.parametrize("message", ["no", "No thanks", "नहीं", "వద్దు", "cancel"])
def test_plain_no(message):
    assert yes_or_no(message) == "no"


@pytest.mark.parametrize(
    "message",
    [
        "yes but make it 6pm",
        "no, Friday instead",
        "is it yes?",
        "ok?",
        "yes?",
        "book it",
        "not sure",
    ],
)
def test_anything_longer_is_not_a_yes_or_no(message):
    assert yes_or_no(message) is None


@pytest.mark.parametrize(
    "said, found",
    [
        ("29-12-2026", date(2026, 12, 29)),
        ("29/12/2026", date(2026, 12, 29)),
        ("29/12", date(2026, 12, 29)),
        ("5.1.27", date(2027, 1, 5)),
        ("2026-12-29", date(2026, 12, 29)),
        ("31-02-2026", None),
        ("29-12-2026-1", None),
    ],
)
def test_dates_are_read_the_way_they_are_written(said, found):
    assert resolve_date(said, date(2026, 12, 28)) == found
