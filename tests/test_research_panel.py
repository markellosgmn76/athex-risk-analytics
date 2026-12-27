import pandas as pd
import pytest
from athex_risk.research_panel import aligned_returns


def test_rejected_volume_is_not_bridged():
    days=pd.date_range("2020-01-01",periods=5)
    frame=pd.DataFrame({"adjusted_close":[100,110,120,130,143],
                        "volume":[2,0,2,2,2]},index=days)
    result, counts=aligned_returns({"a":frame},"2020-01-01")
    assert list(result.index)==list(days[3:])
    assert counts["excluded_candidate_pairs"]==2
    assert result.iloc[-1,0]==pytest.approx(.1)


def test_missing_instrument_and_closure_are_not_bridged():
    dates=pd.to_datetime(["2015-06-26","2015-06-29","2015-08-03","2015-08-04","2015-08-05"])
    f=pd.DataFrame({"adjusted_close":[100,100,80,81,82],"volume":1},index=dates)
    g=f.drop(dates[3])
    with pytest.raises(ValueError,match="No valid return"):
        aligned_returns({"a":f,"b":g},"2015-01-01")
    result,counts=aligned_returns({"a":f},"2015-01-01")
    assert counts["known_closure_dates_in_period"]==1
    assert list(result.index)==list(dates[3:])
