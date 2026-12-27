"""Research risk methods. All losses are positive for a negative return."""
from math import ceil, log
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm, chi2


def historical(losses, confidence):
    """Empirical upper quantile and fractional-tail ES (equal observations)."""
    x = np.sort(np.asarray(losses, dtype=float))
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all() or not 0 < confidence < 1:
        raise ValueError("Finite loss vector, length >= 2 and confidence in (0,1) required")
    # Round near integers for floating-point arithmetic at exact rank boundaries.
    rank = ceil(round(confidence * len(x), 12))
    tail = round((1 - confidence) * len(x), 12)
    k = int(tail)
    remainder = tail - k
    total = x[-k:].sum() if k else 0.0
    if remainder:
        total += remainder * x[-k - 1]
    return float(x[max(0, rank - 1)]), float(total / tail) if tail else float(x[-1])


def normal_risk(mu, sigma, confidence):
    if not np.isfinite([mu, sigma]).all() or sigma < 0 or not 0 < confidence < 1:
        raise ValueError("Invalid normal parameters")
    z = norm.ppf(confidence)
    return float(-mu + sigma*z), float(-mu + sigma*norm.pdf(z)/(1-confidence))


def rolling_forecasts(returns, start, confidence, window=250):
    """At t, forecast from [t-window,t); never observe t before forecasting."""
    x = np.asarray(returns, dtype=float)
    if start < window or start >= len(x):
        raise ValueError("Insufficient history for rolling forecasts")
    historical_var, parametric_var = [], []
    for t in range(start, len(x)):
        sample = x[t-window:t]
        historical_var.append(historical(-sample, confidence)[0])
        parametric_var.append(normal_risk(sample.mean(), sample.std(ddof=1), confidence)[0])
    return np.asarray(historical_var), np.asarray(parametric_var)


def _log_likelihood(success, total, p):
    if total == 0:
        return 0.0
    fail = total - success
    if (success and p == 0) or (fail and p == 1):
        return float("-inf")
    return (success*log(p) if success else 0.0) + (fail*log(1-p) if fail else 0.0)


def backtest(losses, var, confidence, transitions=None):
    """Kupiec UC and Christoffersen IND/CC; don't bridge excluded dates."""
    losses, var = np.asarray(losses), np.asarray(var)
    if losses.shape != var.shape or losses.ndim != 1 or not len(losses):
        raise ValueError("Loss and forecast arrays must align")
    if not np.isfinite(losses).all() or not np.isfinite(var).all() or not 0 < confidence < 1:
        raise ValueError("Invalid losses, forecasts or confidence")
    hit = losses > var
    n, k = len(hit), int(hit.sum())
    uc = max(0.0, 2*(_log_likelihood(k,n,k/n)-_log_likelihood(k,n,1-confidence)))
    mask = np.ones(n-1, dtype=bool) if transitions is None else np.asarray(transitions,dtype=bool)
    if mask.shape != (n-1,):
        raise ValueError("Transition mask must align")
    a,b = hit[:-1][mask], hit[1:][mask]
    n00,n01,n10,n11 = [int(((a == i) & (b == j)).sum()) for i,j in [(0,0),(0,1),(1,0),(1,1)]]
    ind = None
    if n00+n01 and n10+n11:
        p = (n01+n11)/(n00+n01+n10+n11)
        ind = max(0.0, 2*(_log_likelihood(n01,n00+n01,n01/(n00+n01))+
                           _log_likelihood(n11,n10+n11,n11/(n10+n11))-
                           _log_likelihood(n01+n11,n00+n01+n10+n11,p)))
    # CC standard likelihood assumes an unbroken sequence.
    cc = uc+ind if ind is not None and mask.all() else None
    return {"forecasts": n, "exceptions": k, "exception_rate": k/n,
            "expected_exceptions": n*(1-confidence), "kupiec_lr": uc,
            "kupiec_p": float(chi2.sf(uc,1)), "christoffersen_ind_lr": ind,
            "christoffersen_ind_p": float(chi2.sf(ind,1)) if ind is not None else None,
            "christoffersen_cc_p": float(chi2.sf(cc,2)) if cc is not None else None,
            "transition_counts": [n00,n01,n10,n11],
            "omitted_transitions": int((~mask).sum())}


def garch_variance(x, mu, omega, alpha, beta, initial):
    h = np.empty(len(x))
    h[0] = initial
    for i in range(1,len(x)):
        h[i] = omega + alpha*(x[i-1]-mu)**2 + beta*h[i-1]
    return h


def fit_garch(train):
    """Constant-mean Gaussian GARCH(1,1), percentage units for conditioning."""
    x = np.asarray(train, dtype=float)*100
    if len(x) < 100 or not np.isfinite(x).all() or x.var() <= 0:
        raise ValueError("GARCH requires >=100 non-constant finite observations")
    initial = float(x.var())
    def objective(p):
        h = garch_variance(x, *p, initial)
        if not np.isfinite(h).all() or (h <= 0).any():
            return 1e100
        return float(.5*np.sum(np.log(2*np.pi*h)+(x-p[0])**2/h))
    result = minimize(objective, [x.mean(), .05*initial, .08, .87],
                      method="SLSQP",
                      bounds=[(None,None),(1e-8,None),(0,.999),(0,.999)],
                      constraints=[{"type":"ineq","fun":lambda p: .999-p[2]-p[3]}],
                      options={"maxiter":400,"ftol":1e-8})
    if not result.success or result.x[2]+result.x[3] > .99900001 or not np.isfinite(result.fun):
        raise RuntimeError(f"GARCH optimizer failed: {result.message}")
    mu,omega,alpha,beta = map(float,result.x)
    return {"mu_pct":mu,"omega_pct_squared":omega,"alpha":alpha,"beta":beta,
            "initial_variance_pct_squared":initial,"negative_log_likelihood":float(result.fun)}


def garch_forecasts(returns, train_size, fitted, confidence):
    x = np.asarray(returns)*100
    mu,omega,alpha,beta = (fitted[k] for k in ("mu_pct","omega_pct_squared","alpha","beta"))
    h = garch_variance(x,mu,omega,alpha,beta,fitted["initial_variance_pct_squared"])
    result = (-mu + np.sqrt(h[train_size:])*norm.ppf(confidence))/100
    next_h = omega+alpha*(x[-1]-mu)**2+beta*h[-1]
    return result, normal_risk(mu/100,np.sqrt(next_h)/100,confidence)


def min_variance_weights(train):
    covariance = np.cov(np.asarray(train), rowvar=False, ddof=1)
    n = len(covariance)
    # Scaling by a positive constant changes conditioning but not the minimizer.
    scaled = covariance / max(float(np.trace(covariance)), 1e-15)
    result = minimize(lambda w: w@scaled@w, np.ones(n)/n,
                      jac=lambda w: 2*scaled@w, method="SLSQP",
                      bounds=[(0,1)]*n,
                      constraints=[{"type":"eq","fun":lambda w: w.sum()-1,
                                    "jac":lambda w: np.ones(n)}],
                      options={"ftol":1e-12,"maxiter":1000})
    if not result.success or not np.isclose(result.x.sum(),1) or result.x.min() < -1e-9:
        raise RuntimeError("Minimum variance optimization failed")
    return result.x


def portfolio_stats(x):
    x = np.asarray(x)
    return {"annualized_arithmetic_return":float(x.mean()*252),
            "annualized_volatility":float(x.std(ddof=1)*np.sqrt(252))}
