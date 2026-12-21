"""Retrospective illustration. Times retain RadVel's day offset."""
from pathlib import Path
import json, hashlib
import numpy as np
from exovalidate import audit

def design(t,periods):
    cols=[np.ones_like(t)]
    for p in periods:
        cols.extend([np.sin(2*np.pi*t/p),np.cos(2*np.pi*t/p)])
    return np.column_stack(cols)

def predict(t,y,s,n,periods,jitter,red):
    # Known noise covariance, flat coefficient prior, universal kriging
    X=design(t,periods)
    A,B=X[:n],X[n:]
    if np.linalg.matrix_rank(A)!=A.shape[1]: raise ValueError("rank deficient")
    C=np.diag(s*s+jitter**2)+red**2*np.exp(-np.abs(t[:,None]-t)/5.)
    W=np.linalg.solve(C[:n,:n],A)
    V=np.linalg.inv(A.T@W)
    beta=V@W.T@y[:n]
    H=np.linalg.solve(C[:n,:n],C[:n,n:]).T
    D=B-H@A
    return D@beta+H@y[:n],C[n:,n:]-H@C[:n,n:]+D@V@D.T

def replay():
    f=Path(__file__).with_name("exovalidate")/"k224.csv"
    _,s,t,y=np.loadtxt(f,delimiter=',',skiprows=1).T
    assert np.all(np.diff(t)>0) and np.all(s>0)
    nights=np.floor(t).astype(int)
    unique=np.unique(nights)
    out=dict(source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),runs=[])
    for frac in [.5,.6,.7]:
        n=int(np.sum(nights<unique[int(len(unique)*frac)]))
        for j,r in [(0,0),(3,0),(3,3),(6,0)]:
            models=[predict(t,y[:n],s,n,p,j,r) for p in [[],[20.885258,42.363011]]]
            a=audit(y[n:],nights[n:],*models, verify=True)
            out['runs'].append(dict(fraction=frac,train=n,test=len(y)-n,groups=len(set(nights[n:])),
                                    jitter=j,red=r,**a))
    return out
if __name__=='__main__':
    print(json.dumps(replay(),indent=2,allow_nan=False))
