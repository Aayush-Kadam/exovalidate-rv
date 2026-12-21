"""Fixed-period controlled experiment, independent of retrospective replay."""
import json
from itertools import combinations
import numpy as np
from scipy.stats import rankdata
from exovalidate.history import forecast, subset
from pathlib import Path

t = np.array([0,2,4,6,9,12,14,18,20,24,27,29,34,35,39,43,47,52,54,59,60,64,68,74,77,82,84,89.])
n = 12
p = 13.7
e = np.full(len(t),2.)
inst = np.repeat('A',len(t))


def ll(y,model,k):
    m,c = subset(model,k)
    L = np.linalg.cholesky(c)
    z = np.linalg.solve(L,(y[k]-m))
    return -.5*np.sum(z*z,axis=0)-np.log(L.diagonal()).sum()


def auc(y,score):
    m = int(y.sum())
    return float((rankdata(score)[y].sum()-m*(m+1)/2)/(m*(len(y)-m)))


def trial(mode,size,seed):
    rng = np.random.default_rng(seed)
    y = rng.normal(size=(len(t),size))*np.hypot(e,3)[:,None]
    if mode=='sinusoid':
        y += rng.uniform(1,9,size)*np.sin(2*np.pi*t[:,None]/p+rng.uniform(0,2*np.pi,size))
    if mode=='activity':
        dt = t[:,None]-t
        L = np.linalg.cholesky(25*np.exp(-abs(dt)/24)*np.cos(2*np.pi*dt/p))
        y += L@rng.normal(size=y.shape)
    M = [forecast(t,inst,e,y[:n],period,'white') for period in (None,p)]
    def d(k):
        return ll(y[n:],M[1],k)-ll(y[n:],M[0],k)
    k = np.arange(8)
    full = d(k)
    future = d(k+8)
    flip = full*future<0
    flags = np.zeros(size,bool)
    r = dict(n=size,reversed=int(flip.sum()),margin_auc=auc(flip,-abs(full)),
             middle_prefers_sine=int(sum(full>0)))
    influence = np.zeros(size)
    for depth in (1,2):
        for remove in combinations(k,depth):
            retained = d(np.delete(k,remove))
            flags |= full*retained<0
            if depth==1:
                influence += (full-retained)**2
        r[str(depth)] = dict(tp=int(sum(flags&flip)),fp=int(sum(flags&~flip)),
                             fn=int(sum(~flags&flip)),tn=int(sum(~flags&~flip)),
                             flag_auc=auc(flip,flags.astype(float)))
    r["scaled_auc"] = auc(flip,-abs(full)/np.maximum(np.sqrt(influence),1e-12))
    return r


if __name__=='__main__':
    output = {mode:trial(mode,size,850+i) for i,(mode,size) in enumerate(
        [('null',50000),('sinusoid',50000),('activity',25000)])}
    Path('simulation.json').write_text(json.dumps(output,indent=2))
    print(output)
