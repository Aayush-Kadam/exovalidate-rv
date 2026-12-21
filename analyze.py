import json
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
from benchmark import sources


def report(db):
    rng=np.random.default_rng(2113)
    out={}
    for j in range(3):
        z=[runs[j] for name,runs in db.items() if name not in sources]
        y=np.array([r['reversal'] for r in z])
        scores=np.array([[-abs(r['delta']),r['scaled'],r['partial']] for r in z])
        a,b=scores[y],scores[~y]
        # Stratified, paired resampling at the star level within noise scenario
        pairs=(a[:,None,:]>b[None,:,:])+0.5*(a[:,None,:]==b[None,:,:])
        i=rng.integers(len(a),size=(5000,len(a),1))
        k=rng.integers(len(b),size=(5000,1,len(b)))
        auc=pairs[i,k].mean(axis=(1,2))
        out[z[0]['kernel']]=dict(reversals=len(a),n=len(z),auc=pairs.mean(axis=(0,1)).tolist(),
            partial_minus_margin_95=np.quantile(auc[:,2]-auc[:,0],[.025,.975]).tolist())
    return out


if __name__=='__main__':
    db=json.loads(Path('history.json').read_text())
    result=report(db)
    Path('comparison.json').write_text(json.dumps(result,indent=2))
    print(result)
    print(sum(sum(r[0][k] for k in ('train','middle','final')) for r in db.values()),
          sum(1+sum(l['subsets'] for l in v['levels']) for r in db.values() for v in r))
