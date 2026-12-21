"""Locked additional simulation suite. See protocol.md."""
import numpy as np
import json
from pathlib import Path
from exovalidate.history import stability,forecast
from simulation import auc,ll


def compare(mode,seed,N=10000):
    rng = np.random.default_rng(seed)
    t = np.cumsum(rng.uniform(.9,5.3,28))
    s = rng.uniform(1,4,28)
    y = rng.normal(size=(28,N))*np.hypot(s[:,None],3)
    p = 13.7
    if mode=='sinusoid':
        y += rng.uniform(1,9,N)*np.sin(2*np.pi*t[:,None]/p+rng.uniform(0,2*np.pi,N))
    elif mode=='activity':
        dt = t[:,None]-t
        y += np.linalg.cholesky(25*np.exp(-abs(dt)/24)*np.cos(2*np.pi*dt/p))@rng.normal(size=y.shape)
    b,a = [forecast(t,np.repeat('A',28),s,y[:12],period,'white') for period in (None,p)]
    delta = lambda k: ll(y[12:],a,k)-ll(y[12:],b,k)
    k = np.arange(8)
    d = delta(k)
    scaled,partial = stability(d,[delta(np.delete(k,j)) for j in k])
    event = d*delta(k+8)<0
    return dict(n=N,seed=seed,reversals=int(event.sum()),margin=auc(event,-abs(d)),
                scaled=auc(event,scaled),partial=auc(event,partial))


if __name__=='__main__':
    result = {m:[compare(m,seed) for seed in range(21401,21406)]
              for m in ('null','sinusoid','activity')}
    Path('fresh.json').write_text(json.dumps(result,indent=2))
    for m,r in result.items():
        print(m,[np.mean([x[k] for x in r]) for k in ['margin','scaled','partial']])
