"""Score a forecast manifest against separately keyed outcomes."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from . import audit


def run(manifest, outcomes, depth=2, verify=False):
    doc = json.loads(manifest)
    if doc['unit'] != 'm/s':
        raise ValueError("expected m/s")
    ids = doc['ids']
    if not all(isinstance(i,str) and i and i.strip()==i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid forecast IDs")
    t = np.asarray(doc['time_days'], float)
    cut = float(doc['training_end'])
    if t.shape != (len(ids),) or not np.isfinite(cut) or not np.isfinite(t).all() or (t<=cut).any():
        raise ValueError("test time missing or before cutoff")
    obs = {}
    reader = csv.reader(io.StringIO(outcomes.decode('utf-8-sig')))
    if next(reader, []) != ['id','rv']:
        raise ValueError("expected id,rv")
    for i, v in reader:
        if i in obs:
            raise ValueError("duplicate observation")
        obs[i] = float(v)
    if set(ids) != set(obs):
        raise ValueError("observation IDs differ")
    models = [(doc[k]['mean'],doc[k]['covariance']) for k in ('baseline','candidate')]
    result = audit([obs[i] for i in ids], doc['groups'], *models, depth=depth, verify=verify)
    result.update(forecast_sha256=hashlib.sha256(manifest).hexdigest(),
                  observations_sha256=hashlib.sha256(outcomes).hexdigest(), n=len(ids))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('forecast', type=Path)
    p.add_argument('observations', type=Path)
    p.add_argument('--depth', type=int, default=2)
    p.add_argument('--verify', action='store_true')
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    try:
        result = run(args.forecast.read_bytes(),args.observations.read_bytes(),args.depth,args.verify)
        msg = json.dumps(result, indent=2, allow_nan=False)
        if args.output:
            with args.output.open('x',encoding='utf8') as f:
                f.write(msg+'\n')
        else:
            print(msg)
    except (KeyError, ValueError, OSError, ArithmeticError, TypeError, csv.Error, np.linalg.LinAlgError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
