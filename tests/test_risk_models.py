import os
from pathlib import Path
import numpy as np
import pytest
from scipy.stats import norm

from athex_risk.risk_models import (historical, normal_risk, rolling_forecasts, backtest,
                                    garch_variance, fit_garch, garch_forecasts, min_variance_weights)
from athex_risk.research_report import native_values


def test_historical_fractional_tail():
    assert historical([1, 2, 3, 4], .625) == pytest.approx((3, (4+.5*3)/1.5))
    assert historical([1, 2, 3, 4], .75) == pytest.approx((3,4))
    with pytest.raises(ValueError):
        historical([1,np.nan],.95)


def test_normal_loss_sign_and_es():
    var, es = normal_risk(.001,.02,.99)
    assert var == pytest.approx(-.001 + norm.ppf(.99)*.02)
    assert es >= var
    assert normal_risk(.002,0,.95) == pytest.approx((-.002,-.002))


def test_rolling_does_not_observe_target():
    x=np.arange(20)/1000
    first=rolling_forecasts(x,10,.95,10)
    other=x.copy();other[10]=.9
    second=rolling_forecasts(other,10,.95,10)
    assert first[0][0] == second[0][0]
    assert first[1][0] == second[1][0]
    assert first[0][1] == pytest.approx(second[0][1])  # upper loss tail excludes huge gain
    assert first[1][1] != second[1][1]


def test_backtesting_edges():
    r=backtest(np.zeros(20),np.ones(20),.95)
    assert r["exceptions"]==0 and 0<=r["kupiec_p"]<=1
    assert r["christoffersen_ind_p"] is None
    r=backtest([2,0,2,2,0],[1]*5,.8,[True,False,True,True])
    assert r["transition_counts"]==[0,0,2,1]
    assert r["christoffersen_cc_p"] is None
    with pytest.raises(ValueError):
        backtest([0,1],[1],.95)


def test_garch_recursion_and_train_only_fit():
    assert garch_variance(np.array([2.,0.,1.]),0.,.1,.2,.3,1.) == pytest.approx([1.,1.2,.46])
    x=np.random.default_rng(42).normal(0,.01,500)
    fitted=fit_garch(x[:350])
    assert fitted["alpha"]+fitted["beta"] <= .99900001
    var,next_risk=garch_forecasts(x,350,fitted,.99)
    changed=x.copy();changed[350]=.1
    changed_var,_=garch_forecasts(changed,350,fitted,.99)
    assert len(var)==150 and var[0]==changed_var[0]
    assert next_risk[1]>=next_risk[0]


def test_min_variance():
    rng=np.random.default_rng(9)
    x=rng.normal(size=(1000,2))*[.01,.04]
    w=min_variance_weights(x)
    assert w.sum()==pytest.approx(1) and w.min()>=0
    assert np.std(x@w)<np.std(x@np.array([.5,.5]))


@pytest.mark.skipif(not os.environ.get("ATHEX_CPP_CLI"),reason="native compiler output not supplied")
def test_cpp_native():
    exe=Path(os.environ["ATHEX_CPP_CLI"])
    pair=native_values(exe,"normal_mc 0.001 0.02 0.99 200000 42\n")
    assert pair==pytest.approx(normal_risk(.001,.02,.99),abs=.001)
    assert native_values(exe,"stress 2 30000 70000 -.1 -.2\n")==pytest.approx([-17000])


@pytest.mark.skipif(not os.environ.get("ATHEX_OCAML_CLI"),reason="native compiler output not supplied")
def test_ocaml_native():
    exe=Path(os.environ["ATHEX_OCAML_CLI"])
    for confidence in (.625,.75,.95,.99):
        assert native_values(exe,f"{confidence}\n4\n1\n2\n3\n4\n")==pytest.approx(historical([1,2,3,4],confidence))
