"""Export one retrospective K2-24 scenario as a reusable input pair."""
import json
import numpy as np
from pathlib import Path
from replay import predict

root = Path(__file__).parent
_,s,t,y = np.loadtxt(root/'exovalidate/k224.csv', delimiter=',',skiprows=1).T
n = 16
ids = [f'K{i}' for i in range(n,len(t))]
doc = dict(unit='m/s', training_end=t[n-1], time_days=t[n:].tolist(),
           groups=np.floor(t[n:]).astype(int).tolist(), ids=ids)
for name,p in [('baseline',[]),('candidate',[20.885258,42.363011])]:
    m,c = predict(t,y[:n],s,n,p,3,3)
    doc[name] = dict(mean=m.tolist(),covariance=c.tolist())
(root/'forecast.json').write_text(json.dumps(doc,indent=2))
(root/'observations.csv').write_text('id,rv\n'+''.join(f'{i},{v}\n' for i,v in zip(ids,y[n:])))
