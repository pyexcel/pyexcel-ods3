"""
pyexcel_ods3.odsw
~~~~~~~~~~~~~~~~~~~

ods writer using ezodf

:copyright: (c)  2015-2022 by Onni Software Ltd. & its contributors
:license: New BSD License
"""

from decimal import Decimal
from collections.abc import Sized

import ezodf
import pyexcel_io.service as service
from pyexcel_io.constants import MAX_INTEGER
from pyexcel_io.exceptions import IntegerAccuracyLossError
from pyexcel_io.plugin_api import IWriter, ISheetWriter


class ODSSheetWriter(ISheetWriter):
    """
    ODS sheet writer
    """

    def __init__(self, ods_book, ods_sheet, sheet_name, **keywords):
        self.ods_book = ods_book
        self.ods_sheet = ezodf.Sheet(sheet_name)
        # Attach the sheet to the book while it is still empty. Appending
        # a fully populated sheet would make lxml reconcile the namespace
        # declarations of every cell at once, which scales quadratically
        # with the number of cells.
        self.ods_book.sheets += self.ods_sheet
        self.current_row = 0

    def _set_size(self, size):
        self.ods_sheet.reset(size=size)

    def write_row(self, array):
        """
        write a row into the file
        """
        for count, cell in enumerate(array):
            if cell is None:
                continue
            if isinstance(cell, Decimal):
                # ODS stores every number as a float
                cell = float(cell)
            value_type = service.ODS_WRITE_FORMAT_COVERSION[type(cell)]
            if value_type == "time":
                cell = cell.strftime("PT%HH%MM%SS")
            elif value_type == "timedelta":
                hours = cell.days * 24 + cell.seconds // 3600
                minutes = (cell.seconds // 60) % 60
                seconds = cell.seconds % 60
                cell = "PT%02dH%02dM%02dS" % (hours, minutes, seconds)
                value_type = "time"
            if value_type == "datetime":
                # Keep the existing timezone-naive representation while
                # preserving fractional seconds when present.
                cell = cell.replace(tzinfo=None).isoformat()
                value_type = "date"
            elif value_type == "float":
                if abs(cell) > MAX_INTEGER:
                    raise IntegerAccuracyLossError("%s is too big" % cell)
            self.ods_sheet[self.current_row, count].set_value(
                cell, value_type=value_type
            )
        self.current_row += 1

    def write_array(self, table):
        # Size the sheet without exhausting rows that can only be read once.
        to_write_data = [
            row if isinstance(row, Sized) else list(row) for row in table
        ]
        rows = len(to_write_data)
        if rows < 1:
            return
        columns = max([len(row) for row in to_write_data])
        if not columns:
            return
        self._set_size((rows, columns))
        for row in to_write_data:
            self.write_row(row)

    def close(self):
        """
        This call writes file

        """


class ODSWriter(IWriter):
    """
    open document spreadsheet writer

    """

    def __init__(
        self, file_alike_object, file_type, skip_backup=True, **keywords
    ):
        """open a file for writing ods"""
        self.ods_book = ezodf.newdoc(
            doctype=file_type, filename=file_alike_object
        )

        if skip_backup:
            self.ods_book.backup = False

    def create_sheet(self, name):
        """
        create a sheet writer
        """
        return ODSSheetWriter(self.ods_book, None, name)

    def close(self):
        """
        This call writes file

        """
        self.ods_book.save()
        self.ods_book = None
