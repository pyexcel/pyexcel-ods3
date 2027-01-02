from unittest.mock import Mock

import ezodf
import pytest

from pyexcel_ods3.odsr import ODSSheet


def test_bottom_right_value_establishes_both_bounds():
    native = ezodf.Sheet("test", size=(20, 30))
    native[19, 29].set_value(0)
    tracked = Mock(wraps=native)
    sheet = ODSSheet(tracked)

    assert list(sheet.row_iterator()) == list(range(20))
    assert list(sheet.row_iterator()) == list(range(20))
    tracked.get_cell.assert_called_once_with((19, 29))


@pytest.mark.parametrize("value", ["", 0, False])
def test_last_row_and_rightmost_column_can_differ(value):
    native = ezodf.Sheet("test", size=(5, 6))
    native[1, 4].set_value(value)
    native[3, 0].set_value("last")
    sheet = ODSSheet(native)

    assert list(sheet.column_iterator(3)) == ["last", "", "", "", ""]
    assert list(sheet.row_iterator()) == [0, 1, 2, 3]


def test_no_data_bounds():
    sheet = ODSSheet(ezodf.Sheet("test", size=(2, 3)))
    assert list(sheet.row_iterator()) == []
    assert list(sheet.column_iterator(0)) == []
