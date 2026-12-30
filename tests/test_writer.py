import os
from io import BytesIO
from datetime import time, timedelta

from base import PyexcelWriterBase, PyexcelHatWriterBase
from pyexcel_io import service
from pyexcel_ods3 import get_data, save_data
from pyexcel_ods3.odsw import ODSWriter as Writer
from pyexcel_ods3.odsw import ODSSheetWriter

import pytest


class TestNativeODSWriter:
    def test_write_book(self):
        self.content = {
            "Sheet1": [[1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3]],
            "Sheet2": [[4, 4, 4, 4], [5, 5, 5, 5], [6, 6, 6, 6]],
            "Sheet3": [["X", "Y", "Z"], [1, 4, 7], [2, 5, 8], [3, 6, 9]],
        }
        self.testfile = "writer.ods"
        writer = Writer(self.testfile, "ods")
        writer.write(self.content)
        writer.close()
        content = get_data(self.testfile)
        for key in content.keys():
            content[key] = list(content[key])
        assert content == self.content

    def teardown_method(self):
        if os.path.exists(self.testfile):
            os.unlink(self.testfile)


class TestodsnCSVWriter(PyexcelWriterBase):
    def setup_method(self):
        self.testfile = "test.ods"
        self.testfile2 = "test.csv"

    def teardown_method(self):
        if os.path.exists(self.testfile):
            os.unlink(self.testfile)
        if os.path.exists(self.testfile2):
            os.unlink(self.testfile2)


class TestodsHatWriter(PyexcelHatWriterBase):
    def setup_method(self):
        self.testfile = "test.ods"

    def teardown_method(self):
        if os.path.exists(self.testfile):
            os.unlink(self.testfile)


def test_sheet_attached_before_populating(tmp_path, monkeypatch):
    # Attaching a populated sheet causes quadratic namespace reconciliation.
    set_size = ODSSheetWriter._set_size
    write_row = ODSSheetWriter.write_row
    calls = []

    def checked_set_size(sheet, size):
        assert (
            sheet.ods_sheet.xmlnode.getparent() is sheet.ods_book.body.xmlnode
        )
        calls.append("size")
        return set_size(sheet, size)

    def checked_write_row(sheet, row):
        assert (
            sheet.ods_sheet.xmlnode.getparent() is sheet.ods_book.body.xmlnode
        )
        calls.append("row")
        return write_row(sheet, row)

    monkeypatch.setattr(ODSSheetWriter, "_set_size", checked_set_size)
    monkeypatch.setattr(ODSSheetWriter, "write_row", checked_write_row)
    test_file = str(tmp_path / "linear.ods")
    rows = [[1, 7, "first"], [2, 14, "second"]]
    writer = Writer(test_file, "ods")
    writer.write({"Sheet1": rows})
    writer.close()

    assert calls == ["size", "row", "row"]
    assert list(get_data(test_file)["Sheet1"]) == rows


def test_pr_28():
    from datetime import datetime

    test_file = "pr28.ods"
    test = {"shee1": [[datetime(2022, 1, 30, 15, 45, 45)]]}
    writer = Writer(test_file, "ods")
    writer.write(test)
    writer.close()

    content = get_data(test_file)
    for key in content.keys():
        content[key] = list(content[key])
    assert content == {"shee1": [[datetime(2022, 1, 30, 15, 45, 45)]]}

    os.unlink(test_file)


def test_datetime_round_trip_preserves_microseconds(tmp_path):
    from datetime import datetime

    timestamps = [
        datetime(2026, 12, 23, 8, 12, 30, 123456),
        datetime(2026, 12, 23, 8, 12, 30, 123457),
    ]
    path = str(tmp_path / "timestamps.ods")
    writer = Writer(path, "ods")
    writer.write({"timestamps": [[timestamp] for timestamp in timestamps]})
    writer.close()

    assert list(get_data(path)["timestamps"]) == [
        [timestamp] for timestamp in timestamps
    ]


@pytest.mark.parametrize(
    "value, encoded",
    [
        (time(12, 34, 56, 123456), "PT12H34M56.123456S"),
        (timedelta(days=2, microseconds=1), "PT48H00M00.000001S"),
        (timedelta(seconds=-1), "-PT00H00M01S"),
    ],
)
def test_time_round_trip(value, encoded):
    if service.time_value(encoded) is None:
        pytest.skip("This pyexcel-io version cannot read " + encoded)

    book = BytesIO()
    save_data(book, {"Times": [[value]]})
    book.seek(0)
    assert get_data(book) == {"Times": [[value]]}


def test_blank_cells_preserve_column_positions():
    book = BytesIO()
    save_data(book, {"Sheet": [[None, 0, None, False, "end"]]})
    book.seek(0)
    row = get_data(book)["Sheet"][0]
    assert row == ["", 0, "", False, "end"]
    assert row[3] is False


def test_sheet_with_only_empty_rows():
    book = BytesIO()
    save_data(book, {"Empty": [[], []], "Other": [["value"]]})
    book.seek(0)
    assert get_data(book) == {"Empty": [], "Other": [["value"]]}
