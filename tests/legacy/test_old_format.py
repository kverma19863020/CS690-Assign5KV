"""Characterization tests for legacy/old_format.py.

Expected values come from running the current code, right or wrong (Part 10).
They pin today's behavior so a refactor cannot change it by accident.
"""

import pytest

from legacy.old_format import parse_old_row, to_24h


def row(**changes):
    base = {"room": "Room A", "day": "3/14/2031", "from": "9:00 AM", "to": "10:30 AM", "who": "ana"}
    base.update(changes)
    return base


def test_legacy_to_24h_morning_am():
    assert to_24h("9:00 AM") == "09:00"


def test_legacy_to_24h_afternoon_pm():
    assert to_24h("1:00 PM") == "13:00"


def test_legacy_to_24h_late_pm():
    assert to_24h("11:00 PM") == "23:00"


def test_legacy_to_24h_no_suffix_kept_as_is():
    assert to_24h("8:30") == "08:30"


def test_legacy_to_24h_strips_outer_whitespace():
    assert to_24h("  10:00 AM ") == "10:00"


# BUG: pinned, not fixed
def test_legacy_to_24h_noon_pm_becomes_24():
    assert to_24h("12:30 PM") == "24:30"


# BUG: pinned, not fixed
def test_legacy_to_24h_midnight_am_stays_12():
    assert to_24h("12:00 AM") == "12:00"


# BUG: pinned, not fixed
def test_legacy_to_24h_lowercase_pm_ignored():
    assert to_24h("3:00 pm") == "03:00"


# BUG: pinned, not fixed
def test_legacy_to_24h_single_digit_minute_not_padded():
    assert to_24h("9:5 AM") == "09:5"


# BUG: pinned, not fixed
def test_legacy_to_24h_unknown_suffix_ignored():
    assert to_24h("10:00 XM") == "10:00"


# BUG: pinned, not fixed
def test_legacy_to_24h_suffix_without_space_left_in_output():
    assert to_24h("9:00AM") == "09:00AM"


def test_legacy_to_24h_not_a_number_raises_value_error():
    with pytest.raises(ValueError):
        to_24h("abc")


def test_legacy_to_24h_empty_raises_value_error():
    with pytest.raises(ValueError):
        to_24h("")


def test_legacy_to_24h_no_colon_raises_index_error():
    with pytest.raises(IndexError):
        to_24h("9")


def test_legacy_parse_normal_row():
    assert parse_old_row(row()) == {
        "room_id": 1, "date": "2031-03-14", "start": "09:00", "end": "10:30", "booked_by": "Ana",
    }


def test_legacy_parse_room_name_trimmed():
    assert parse_old_row(row(room=" Room D "))["room_id"] == 4


def test_legacy_parse_two_digit_year_gets_20_prefix():
    assert parse_old_row(row(day="12/1/31"))["date"] == "2031-12-01"


def test_legacy_parse_zero_padded_date_kept():
    assert parse_old_row(row(day="03/02/2031"))["date"] == "2031-03-02"


# BUG: pinned, not fixed
def test_legacy_parse_one_digit_year_not_expanded():
    assert parse_old_row(row(day="3/14/1"))["date"] == "1-03-14"


def test_legacy_parse_name_trimmed_and_first_letter_capitalized():
    assert parse_old_row(row(who="  bo chen"))["booked_by"] == "Bo chen"


def test_legacy_parse_name_rest_of_case_unchanged():
    assert parse_old_row(row(who="ÉVA"))["booked_by"] == "ÉVA"


# BUG: pinned, not fixed
def test_legacy_parse_noon_pm_start_becomes_24():
    result = parse_old_row(row(**{"from": "12:30 PM", "to": "2:00 PM"}))
    assert result["start"] == "24:30"
    assert result["end"] == "14:00"


def test_legacy_parse_unknown_room_raises_key_error():
    with pytest.raises(KeyError):
        parse_old_row(row(room="Room E"))


def test_legacy_parse_room_name_is_case_sensitive():
    with pytest.raises(KeyError):
        parse_old_row(row(room="room a"))


def test_legacy_parse_blank_name_raises_index_error():
    with pytest.raises(IndexError):
        parse_old_row(row(who="   "))


def test_legacy_parse_date_without_slashes_raises_index_error():
    with pytest.raises(IndexError):
        parse_old_row(row(day="3-14-2031"))


def test_legacy_parse_date_without_year_raises_index_error():
    with pytest.raises(IndexError):
        parse_old_row(row(day="3/14"))
