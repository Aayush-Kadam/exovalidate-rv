"""Time-ordered RV replay. Period selection and fits never consume evaluation RVs."""
import numpy as np
from scipy.linalg import cho_solve
from . import audit, score


def split(t):
    d = np.floor(t).astype(int)
    days = np.unique(d)
    if len(days) < 14 or np.any(np.diff(t) < 0):
        raise ValueError('Need at least 14 sorted day groups')
    return tuple(np.searchsorted(d, days[[int(.6*len(days)), int(.8*len(days))]]))


def design(t, inst, p=None):
    X = (inst[:,None] == np.unique(inst)).astype(float)
    if p is None:
        return X
    z = 2*np.pi*(t-t[0])/p
    return np.column_stack((X, np.sin(z), np.cos(z)))


def select(t, inst, y, sigma):
    # Common grid across noise scenarios. WLS with one offset per instrument.
    w = np.hypot(sigma, 3.)
    def rss(p):
        x = design(t,inst,p)/w[:,None]
        beta,_,rank,_ = np.linalg.lstsq(x,y/w,rcond=None)
        return np.inf if rank < x.shape[1] else np.sum((y/w-x@beta)**2)
    periods = np.geomspace(.4, max(2.,np.ptp(t)), 1200)
    return float(min(periods,key=rss))


def forecast(t, inst, sigma, train, period, noise):
    n = len(train)
    if set(inst[:n]) != set(inst):
        raise ValueError("No training offset for one or more instruments")
    x = design(t,inst,period)
    A,B = x[:n],x[n:]
    dt = t[:,None]-t
    C = np.diag(sigma**2+9.)
    if noise == 'red':
        C += 9*np.exp(-np.abs(dt)/5)
    elif noise == 'rotation':
        C += 9*np.exp(-np.abs(dt)/30)*np.cos(2*np.pi*dt/25)
    elif noise != 'white':
        raise ValueError('Unknown kernel')
    L = np.linalg.cholesky(C[:n,:n])
    W = cho_solve((L,True),A)
    gram = A.T@W
    if np.linalg.cond(gram)>1e10:
        raise ValueError("Unstable fit")
    V = np.linalg.solve(gram,np.eye(len(gram)))
    H = cho_solve((L,True),C[:n,n:]).T
    D = B-H@A
    mu = D@(V@(W.T@train))+H@train
    cov = C[n:,n:]-H@C[:n,n:]+D@V@D.T
    return mu, (cov+cov.T)/2


def subset(model,k):
    m,c = model
    return m[k], c[np.ix_(k,k)]


def divergence(base,alt):
    # Average of both Gaussian KL directions in nats
    a,A = base
    b,B = alt
    r = a-b
    return float((np.trace(np.linalg.solve(A,B)+np.linalg.solve(B,A))-2*len(a)
                  + r@(np.linalg.solve(A,r)+np.linalg.solve(B,r)))/4)


def plan(models, groups, count=3):
    # One available visit per day. Use no outcomes.
    groups = np.asarray(groups)
    if not 1 <= count <= len(np.unique(groups)):
        raise ValueError('Invalid visit count')
    chosen = []
    gains = []
    for _ in range(count):
        values = []
        for j,g in enumerate(groups):
            if g not in groups[chosen]:
                k = chosen+[j]
                values.append((divergence(*(subset(m,k) for m in models)),j))
        val,j = max(values)
        chosen.append(j)
        gains.append(val)
    return chosen,gains


def stability(delta, retained):
    """Return scaled and partial-scale scores. Higher means closer to a tie."""
    scale = np.maximum(np.sqrt(np.sum((delta-np.asarray(retained))**2, axis=0)), 1e-12)
    return -np.abs(delta)/scale, -np.abs(delta)/np.sqrt(scale)


def replay(t, inst, sigma, y):
    if not np.isfinite([t,sigma,y]).all() or np.any(sigma<=0) or len(inst)!=len(t):
        raise ValueError('Invalid observations')
    n,h = split(t)
    valid = np.isin(inst,np.unique(inst[:n]))
    excluded = int(sum(~valid))
    h = int(sum(valid[:h]))
    t,inst,sigma,y = [v[valid] for v in (t,inst,sigma,y)]
    if min(len(np.unique(np.floor(t[n:h]))),len(np.unique(np.floor(t[h:])))) < 3:
        raise ValueError("Need three usable day bins in each evaluation window")
    p = select(t[:n],inst[:n],y[:n],sigma[:n])
    early,late = np.arange(h-n),np.arange(h-n,len(t)-n)
    out = []
    for noise in ['white','red','rotation']:
        M = [forecast(t,inst,sigma,y[:n],v,noise) for v in [None,p]]
        audit1 = audit(y[n:h],np.floor(t[n:h]).astype(int),
                       *(subset(m,early) for m in M),verify=True)
        future = [subset(m,late) for m in M]
        idx,gains = plan(future,np.floor(t[h:]))
        def delta(k):
            b,a = (score(y[h:][k],*subset(m,k)) for m in future)
            return a-b
        final = delta(np.arange(len(late)))
        d = audit1['delta']
        singles = [v for v in audit1['cases'] if len(v['removed'])==1]
        scaled,partial = stability(d,[v['delta'] for v in singles])
        levels = audit1['levels']
        groups = {}
        for name in np.unique(inst[n:h]):
            k = early[inst[n:h]!=name]
            if len(k):
                b,a = (score(y[n:h][k],*subset(m,k)) for m in M)
                groups[str(name)] = a-b
        out.append(dict(kernel=noise,period=p,train=int(n),middle=len(early),
                        final=len(late),excluded=excluded,delta=d,later=final,
                        reversal=bool(d*final<0 and min(abs(d),abs(final))>1e-8),
                        scaled=float(scaled),partial=float(partial), singles=singles,
                        warning=audit1['minimum_groups'],levels=levels,
                        omit_instrument=groups,proof_error=audit1['max_reference_error'],
                        visits=t[h:][idx].tolist(),visit_instruments=inst[h:][idx].tolist(),
                        forecast_gain=gains,visit_delta=delta(idx)))
    return out
