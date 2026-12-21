import unittest
import numpy as np
from expanded import parse
from exovalidate.history import stability
from fresh import compare
import json
from pathlib import Path


class Release21(unittest.TestCase):
    def test_kms(self):
        t,_,s,y=parse('# value_units = KM/S\n3 2 .001\n1 .1 .01')
        np.testing.assert_allclose(y,[100,2000])
        np.testing.assert_allclose(s,[10,1])

    def test_unknown_units(self):
        with self.assertRaises(KeyError): parse('# value_units = bad\n1 1 1\n2 1 1')

    def test_partial(self):
        a,b=stability(5.,[2.,1.])
        self.assertAlmostEqual(a,-1.)
        self.assertAlmostEqual(b,-np.sqrt(5))

    def test_zero(self):
        self.assertEqual(stability(0,[0,0]),(0,0))

    def test_reproduce(self):
        self.assertEqual(compare('null',335,100),compare('null',335,100))

    def test_extra(self):
        db=json.loads(Path('history.json').read_text())
        self.assertEqual(len(db),25)
        for x in db.values():
            self.assertEqual(len(x),3)
            for r in x:
                self.assertLess(r['proof_error'],1e-8)
                self.assertEqual(len(r['singles']),r['levels'][0]['subsets'])
