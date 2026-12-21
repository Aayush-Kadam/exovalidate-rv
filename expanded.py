"""Rebuild all 25 histories. New raw files stay in the local cache."""
import json, hashlib, io, csv
from pathlib import Path
from urllib.request import urlopen
from benchmark import read,sources
from exovalidate.history import replay
from simulation import auc
import numpy as np


def parse(s):
    unit = next(l.split('=')[1].strip() for l in s.splitlines() if 'value_units =' in l)
    scale = {'KM/S':1000., 'M/S':1.}[unit]
    t,y,e = np.loadtxt(io.StringIO(s)).T
    k = t.argsort(kind='stable')
    return t[k],np.repeat('single',len(k)),e[k]*scale,y[k]*scale


def retrieve(name,spec):
    f = Path('.cache')/name
    if not f.exists():
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(urlopen(spec['url'],timeout=40).read())
    raw = f.read_text(encoding='utf8').strip()
    if hashlib.sha256(raw.encode()).hexdigest()!=spec['sha256']:
        raise ValueError('Source mismatch: '+name)
    return parse(raw)


def rebuild():
    archive = json.loads(Path('manifest.json').read_text())
    extra = {name.split('_')[0]:retrieve(name,s) for name,s in archive.items()}
    sets = {name:read(name) for name in sources}
    sets.update(extra)
    results = {}
    for name,rows in sets.items():
        print(name,len(rows[0]),flush=True)
        results[name] = replay(*rows)
    Path('history.json').write_text(json.dumps(results,indent=2,allow_nan=False))
    rows = []
    for name,runs in results.items():
        for item in runs:
            rows.append(dict(system=name,cohort='additional' if name in extra else 'initial',
                             **{k:v for k,v in item.items() if not isinstance(v,(dict,list))}))
    with open('replay.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for j in range(3):
        z = [results[name][j] for name in extra]
        y = np.array([x['reversal'] for x in z])
        print(z[0]['kernel'],sum(y),[auc(y,np.array(v)) for v in
               ([-abs(x['delta']) for x in z],[x['scaled'] for x in z],[x['partial'] for x in z])])


if __name__=='__main__':
    rebuild()
