from pathlib import Path
import numpy as np
import json
from exovalidate.history import replay

root = Path(__file__).parent
sources = {'K2-24':'epic203771098.csv','K2-131':'k2-131.txt','HD 164922':'164922_fixed.txt',
           'TOI-141':'rvs_toi141.dat','HD 128311':'HD128311.csv'}


def read(name):
    f = sources[name]
    a = np.loadtxt(root/'data'/f, dtype=str,skiprows=int(name!='TOI-141'),
                   delimiter=',' if f.endswith('csv') else None)
    if name=='K2-24':
        t,y,s = a[:,[2,3,1]].astype(float).T
        inst = np.repeat('single',len(y))
    elif name=='HD 128311':
        t,y,s = a[:,1:4].astype(float).T
        inst = np.char.strip(np.char.replace(a[:,6],"b'",""),"'")
    else:
        t,y,s = a[:,:3].astype(float).T
        inst = a[:,3]
    k = np.argsort(t,kind='stable')
    return t[k],inst[k],s[k],y[k]


if __name__=='__main__':
    results = {name:replay(*read(name)) for name in sources}
    (root/'initial-history.json').write_text(json.dumps(results,indent=2,allow_nan=False))
    for name,rr in results.items():
        print(name,rr[0]['excluded'],[(round(r['delta'],2),round(r['later'],2),r['warning']) for r in rr])
