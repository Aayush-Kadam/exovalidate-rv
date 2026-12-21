"""Audit fixed, aligned predictive distributions over test observations."""
from itertools import combinations
from math import comb
import numpy as np
from scipy.linalg import cho_solve

__version__ = '2.1.0'


def score(y, mean, covariance):
    """Joint log density in nats, including normalization."""
    return _prepare(y, mean, covariance)[0]


def _prepare(y, mean, covariance):
    y, m, c = [np.asarray(x, float) for x in (y, mean, covariance)]
    if y.ndim != 1 or not y.size or m.shape != y.shape or c.shape != (y.size, y.size):
        raise ValueError("incompatible forecast dimensions")
    if not all(np.isfinite(x).all() for x in (y, m, c)):
        raise ValueError("nonfinite inputs")
    if not np.allclose(c, c.T, rtol=1e-11, atol=1e-13):
        raise ValueError("asymmetric covariance")
    c = (c + c.T) / 2
    L = np.linalg.cholesky(c)
    if np.linalg.cond(c) > 1e10:
        raise ValueError("ill-conditioned covariance")
    Q = cho_solve((L, True), np.eye(y.size))
    r = y - m
    u = Q @ r
    full = -.5 * (r @ u + len(y)*np.log(2*np.pi)) - np.log(L.diagonal()).sum()
    if not np.isfinite(full):
        raise ValueError("nonfinite density")

    def retained(idx):
        # p(retained) = p(all) / p(removed | retained)
        T = np.linalg.cholesky(Q[np.ix_(idx, idx)])
        z = np.linalg.solve(T, u[idx])
        return float(full + .5*(z @ z + len(idx)*np.log(2*np.pi))
                     - np.log(T.diagonal()).sum())
    return float(full), retained


def audit(y, groups, base, alt, depth=2, verify=False, tol=1e-8):
    """Exact enumeration through depth. No training or post-selection."""
    y = np.asarray(y, float)
    raw = np.asarray(groups, object)
    if raw.shape != y.shape or y.ndim != 1 or not np.isfinite(tol) or tol < 0:
        raise ValueError("invalid groups or tolerance")
    if any(v is None or not str(v).strip() or str(v).lower() in ('nan','inf','-inf') for v in raw):
        raise ValueError("missing group")
    g = np.array([str(v).strip() for v in raw])
    labels = np.unique(g).tolist()
    if not isinstance(depth, int) or not 1 <= depth < len(labels):
        raise ValueError("need more groups than positive integer depth")
    if sum(comb(len(labels), i) for i in range(1,depth+1)) > 20000:
        raise ValueError("more than 20000 subsets")
    blocks = {v: np.flatnonzero(g == v) for v in labels}
    b, omit_b = _prepare(y, *base)
    a, omit_a = _prepare(y, *alt)
    full = a-b
    out = dict(version=__version__, delta=full, minimum_groups=None, levels=[],
               cases=[], tolerance=tol, max_reference_error=None)
    if verify:
        from scipy.stats import multivariate_normal
        def direct(model, keep):
            m, c = model
            return multivariate_normal.logpdf(y[keep], np.asarray(m)[keep],
                                              np.asarray(c)[np.ix_(keep,keep)])
        def check(idx, actual):
            keep = np.delete(np.arange(len(y)), idx)
            expected = direct(alt, keep) - direct(base, keep)
            err = float(abs(actual-expected))
            if not np.isfinite(err) or err > 1e-8:
                raise ArithmeticError("direct density and precision result disagree")
            out['max_reference_error'] = max(err, out['max_reference_error'] or 0.)
        check([], full)
    for d in range(1, depth+1):
        cases = []
        for subset in combinations(labels, d):
            idx = np.concatenate([blocks[s] for s in subset])
            val = omit_a(idx) - omit_b(idx)
            if not np.isfinite(val):
                raise ArithmeticError("invalid score")
            if verify:
                check(idx, val)
            flip = (val < -tol and full > tol) or (full < -tol and val > tol)
            cases.append((val, list(subset)))
            out['cases'].append(dict(removed=list(subset), delta=val, reversal=bool(flip)))
        flips = sum(x['reversal'] for x in out['cases'][-len(cases):])
        out['levels'].append(dict(size=d, subsets=len(cases), reversals=flips,
                                  low=min(cases), high=max(cases)))
        if flips and out['minimum_groups'] is None:
            out['minimum_groups'] = d
    return out
