"""Rebuild all 25 histories. New raw files stay in the local cache."""
import json, hashlib, io, csv, os, re, tempfile
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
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


# Frozen, commit-pinned benchmark provenance (all 20 original manifest entries).
SOURCE_ROOT = ("https://raw.githubusercontent.com/stefano-meschiari/Systemic2/"
               "494eaf1f6aea910591e7b4c1b39391614063185f/datafiles/")
# The original source Git tree's largest listed file is 17,157 bytes.
MAX_SOURCE_BYTES = 64 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, "Source redirect rejected", headers, fp)


def validate_source(name, spec):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\.vels", name):
        raise ValueError("Invalid source basename")
    if ".." in name or spec.get("url") != SOURCE_ROOT + name:
        raise ValueError("Source URL outside frozen repository and path")
    if not isinstance(spec.get("sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", spec["sha256"]):
        raise ValueError("Invalid source digest")


def read_bounded(stream):
    data = stream.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise ValueError("Source exceeds size limit")
    return data


def verify_source(data, digest):
    # Preserve the original read_text() universal-newline and strip semantics.
    raw = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n").strip()
    if hashlib.sha256(raw.encode()).hexdigest() != digest:
        raise ValueError("Source mismatch")
    return parse(raw)


def read_cache(f, digest):
    if f.is_symlink() or not f.is_file():
        raise ValueError("Cache is not a regular file")
    with f.open("rb") as stream:
        return verify_source(read_bounded(stream), digest)


def retrieve(name, spec):
    validate_source(name, spec)
    cache = Path(".cache")
    if cache.is_symlink():
        raise ValueError("Cache directory must not be a symlink")
    f = cache / name
    if f.exists() or f.is_symlink():
        return read_cache(f, spec["sha256"])

    opener = build_opener(NoRedirect())
    with opener.open(spec["url"], timeout=40) as response:
        if response.geturl() != spec["url"]:
            raise ValueError("Unexpected source URL")
        data = read_bounded(response)
    result = verify_source(data, spec["sha256"])
    cache.mkdir(exist_ok=True)
    if cache.is_symlink():
        raise ValueError("Cache directory must not be a symlink")

    # Same-directory temporary file and atomic link publish; link never overwrites.
    # If a concurrent valid writer wins, verify its cache instead of overwriting it.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=cache, prefix=".source-", delete=False) as out:
            temporary = Path(out.name)
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        try:
            os.link(temporary, f)
        except FileExistsError:
            return read_cache(f, spec["sha256"])
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return result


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
