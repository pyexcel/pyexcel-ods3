from io import BytesIO
from decimal import Decimal

from pyexcel_ods3 import get_data, save_data
from pyexcel_io.exceptions import IntegerAccuracyLossError

import pytest


def test_decimals_are_written_as_numbers():
    rows = [["coffee", Decimal("12.50")], ["refund", Decimal("-3")]]
    stream = BytesIO()

    save_data(stream, {"Sheet1": rows})

    data = get_data(BytesIO(stream.getvalue()))
    assert data["Sheet1"] == [["coffee", 12.5], ["refund", -3]]
    assert isinstance(data["Sheet1"][0][1], float)


def test_decimals_have_the_same_limit_as_other_numbers():
    with pytest.raises(IntegerAccuracyLossError):
        save_data(BytesIO(), {"Sheet1": [[Decimal(10**16)]]})
