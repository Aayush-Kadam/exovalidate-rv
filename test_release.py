import json
import unittest
from pathlib import Path
import numpy as np
from exovalidate import audit
from exovalidate.__main__ import run

f = Path(__file__).with_name('forecast.json').read_bytes()
o = Path(__file__).with_name('observations.csv').read_bytes()


class Release(unittest.TestCase):
    def test_example(self):
        x = run(f,o,verify=True)
        self.assertAlmostEqual(x['delta'],4.29,places=2)
        self.assertEqual(x['levels'][1]['low'][1],['2429','2432'])

    def test_reorder(self):
        h,*r = o.splitlines()
        self.assertEqual(run(f,o)['cases'],run(f,b'\n'.join([h]+r[::-1]))['cases'])

    def test_duplicate(self):
        with self.assertRaises(ValueError): run(f,o+o.splitlines()[1])

    def test_missing(self):
        with self.assertRaises(ValueError): run(f,o.replace(b'K16',b'K56'))

    def test_time(self):
        doc = json.loads(f)
        doc['training_end'] = doc['time_days'][0]
        with self.assertRaises(ValueError): run(json.dumps(doc).encode(),o)

    def test_random_correlated_blocks(self):
        rng = np.random.default_rng(113)
        for _ in range(12):
            def model():
                A = rng.normal(size=(12,12))
                return rng.normal(size=12), A@A.T + np.eye(12)
            y = rng.normal(size=12)
            a,b = model(),model()
            g = np.arange(12)%6
            x = audit(y,g,a,b,3,True)
            z = audit(y,g,b,a,3)
            self.assertEqual(len(x['cases']),41)
            np.testing.assert_allclose([c['delta'] for c in x['cases']],
                                       [-c['delta'] for c in z['cases']])

    def test_near_tie(self):
        m = np.eye(3)
        x = audit([1,1,1],list('abc'),([0]*3,m),([1e-12]*3,m))
        self.assertIsNone(x['minimum_groups'])

    def test_condition(self):
        with self.assertRaises(ValueError):
            audit([1,2,3],list('abc'),([0]*3,np.diag([1,1,1e-13])),None)
