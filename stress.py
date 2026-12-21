"""Post-development check with a longer cadence, distinct seeds and changed uncertainties."""
import json
from pathlib import Path
import numpy as np
import simulation as sim

if __name__=='__main__':
    sim.t = sim.t*1.37
    sim.e = np.linspace(1,4,len(sim.t))
    result = {mode:sim.trial(mode,10000,7621+i)
              for i,mode in enumerate(['null','sinusoid','activity'])}
    Path('stress.json').write_text(json.dumps(result,indent=2))
