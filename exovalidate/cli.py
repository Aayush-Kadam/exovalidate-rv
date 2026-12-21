"""Replay a CSV in chronological order."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from .history import replay


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path)
    p.add_argument('out',type=Path)
    args = p.parse_args()
    with args.csv.open(encoding='utf-8-sig',newline='') as file:
        reader = csv.reader(file)
        if next(reader,[]) != ['time','instrument','sigma','rv']:
            p.error('Expected time,instrument,sigma,rv')
        rows = sorted((float(t),i.strip(),float(s),float(y)) for t,i,s,y in reader)
    if not rows or any(not row[1] for row in rows):
        p.error('Empty data or missing instrument')
    result = replay(*(np.asarray(x) for x in zip(*rows)))
    with args.out.open('x',encoding='utf8') as out:
        json.dump(result,out,allow_nan=False,indent=2)


if __name__ == '__main__':
    main()
