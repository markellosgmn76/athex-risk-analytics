from datetime import date
import pytest
from athex_risk.reference_data import month_key

def test_month_key():
    assert month_key(date(2001, 1, 31)) == "2001-01"
    assert month_key("Nov-26") == "2026-11"
    with pytest.raises(ValueError):
        month_key("unknown-26")
