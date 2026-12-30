from io import BytesIO
from enum import Enum, IntEnum
from datetime import date, datetime
from fractions import Fraction

from pyexcel_ods3 import get_data, save_data

import pytest


class Level(IntEnum):
    HIGH = 3


class Color(str, Enum):
    RED = "red"


class Day(date):
    pass


class Moment(datetime):
    pass


class Price(float):
    pass


@pytest.mark.parametrize(
    "value, expected",
    [
        (Level.HIGH, 3),
        (Price(1.5), 1.5),
        (Fraction(1, 4), 0.25),
        (Color.RED, "red"),
        (Day(2020, 1, 2), date(2020, 1, 2)),
        (Moment(2020, 1, 2, 3, 4), datetime(2020, 1, 2, 3, 4)),
    ],
)
def test_write_other_types(value, expected):
    stream = BytesIO()
    save_data(stream, {"Sheet1": [["value", value]]})
    stream.seek(0)

    data = get_data(stream, library="pyexcel-ods3")

    assert data["Sheet1"] == [["value", expected]]


def test_unknown_types_still_raise():
    with pytest.raises(KeyError):
        save_data(BytesIO(), {"Sheet1": [[object()]]})
