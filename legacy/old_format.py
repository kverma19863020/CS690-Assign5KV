"""Converts rows from the old booking system's export (legacy/old_bookings.csv)
into the format of the new backend.

Written years ago for the old system. Nobody remembers every case it handles, and it
has no tests. The plan is to import the old bookings next term, so this code has to
be made safe to change first.

The behavior is pinned by tests/legacy/test_old_format.py, bugs included: a refactor
must give the same result or exception for every input.

Run it on the sample export:
    python -m legacy.old_format legacy/old_bookings.csv
"""

from collections.abc import Mapping

ROOMS = {"Room A": 1, "Room B": 2, "Room C": 3, "Room D": 4}

# Times in the old export look like "9:00 AM".
SUFFIX_SEPARATOR = " "  # exactly one space, not any whitespace
TIME_SEPARATOR = ":"
PM_SUFFIX = "PM"  # case-sensitive; any other suffix, "AM" included, changes nothing
PM_HOUR_OFFSET = 12

# Days in the old export look like "3/14/2031" or "3/14/31" (month/day/year).
DATE_SEPARATOR = "/"
SHORT_YEAR_LENGTH = 2
CENTURY_PREFIX = "20"

PAD_WIDTH = 2  # pad hours, months and days to two characters with zeros


def to_24h(text: str) -> str:
    """Convert an old-export time such as "1:00 PM" to "HH:MM", e.g. "13:00".

    Surrounding whitespace is removed, then the text is split at single spaces. The
    first piece is "hours:minutes"; the second piece, if present, is the suffix. Only
    the exact suffix "PM" adds 12 to the hour. The hour is padded to two digits; the
    minutes are copied unchanged, and anything after a second colon is dropped.

    Known quirks, kept on purpose: "12:30 PM" gives "24:30", "12:00 AM" gives "12:00",
    "3:00 pm" gives "03:00", "9:5 AM" gives "09:5", and "9:00AM" gives "09:00AM".

    Raises ValueError if the hour is not a number, and then IndexError if there is no
    colon (so "abc" gives ValueError and "9" gives IndexError).
    """
    pieces = text.strip().split(SUFFIX_SEPARATOR)
    clock = pieces[0].split(TIME_SEPARATOR)
    hour = int(clock[0])  # before reading the minutes, so a bad hour is a ValueError
    minutes = clock[1]
    if len(pieces) > 1 and pieces[1] == PM_SUFFIX:
        hour += PM_HOUR_OFFSET
    return str(hour).zfill(PAD_WIDTH) + TIME_SEPARATOR + minutes


def parse_old_row(row: Mapping[str, str]) -> dict[str, int | str]:
    """Turn one row of the old export into a booking body for the new backend.

    The row needs the keys "room", "day", "from", "to" and "who". The fields are
    handled in the order room, day, who, from, to, so when several are bad, the
    exception comes from the first of them.

    - room: trimmed, then looked up in ROOMS (case-sensitive). Unknown: KeyError.
    - day: "month/day/year". A two-digit year gets "20" in front; any other length is
      kept as it is (so "3/14/1" gives "1-03-14"). Month and day are padded to two
      digits. Fewer than three parts: IndexError; extra parts are ignored.
    - who: trimmed, and only the first character is made upper case; the rest keeps its
      case. Blank: IndexError.
    - from, to: converted with to_24h, quirks included.
    """
    room_id = ROOMS[row["room"].strip()]

    day_parts = row["day"].strip().split(DATE_SEPARATOR)
    month = day_parts[0]
    day = day_parts[1]
    year = day_parts[2]
    if len(year) == SHORT_YEAR_LENGTH:
        year = CENTURY_PREFIX + year
    date = year + "-" + month.zfill(PAD_WIDTH) + "-" + day.zfill(PAD_WIDTH)

    name = row["who"].strip()
    name = name[0].upper() + name[1:]

    return {
        "room_id": room_id,
        "date": date,
        "start": to_24h(row["from"]),
        "end": to_24h(row["to"]),
        "booked_by": name,
    }


if __name__ == "__main__":
    import csv
    import sys

    with open(sys.argv[1], newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            print(parse_old_row(row))
