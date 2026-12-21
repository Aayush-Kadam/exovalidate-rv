import unittest
from benchmark import read,sources
import numpy as np
from exovalidate.history import replay, split,forecast,plan,divergence
from simulation import trial


class History(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(sum(len(read(x)[0]) for x in sources),863)

    def test_future_blind(self):
        t,i,e,y = read('K2-24')
        n,h = split(t)
        a = replay(t,i,e,y)
        y[h:] += 200
        b = replay(t,i,e,y)
        for x,z in zip(a,b):
            for key in ['period','delta','warning','visits','forecast_gain','levels']:
                self.assertEqual(x[key],z[key])
            self.assertNotEqual(x['later'],z['later'])

    def test_missing_offset(self):
        t,i,e,y = read('K2-24')
        i[-1]='new'
        with self.assertRaises(ValueError): forecast(t,i,e,y[:12],2,'red')

    def test_divergence(self):
        g = (np.ones(4),np.eye(4))
        h = (np.zeros(4),np.eye(4))
        self.assertAlmostEqual(divergence(g,h),2.)
        self.assertAlmostEqual(divergence(h,g),2.)
        self.assertEqual(divergence(g,g),0.)

    def test_schedule(self):
        g = (np.array([9,8,6,3]),np.eye(4))
        h = (np.zeros(4),np.eye(4))
        self.assertEqual(plan([g,h],[1,1,2,3])[0],[0,2,3])

    def test_bad_input(self):
        t,i,e,y = read('K2-24')
        with self.assertRaises(ValueError): split(t[::-1])
        e[3]=0
        with self.assertRaises(ValueError): replay(t,i,e,y)

    def test_simulation(self):
        r=trial('null',300,13)
        self.assertGreaterEqual(r['2']['tp'],r['1']['tp'])
        self.assertEqual(sum(r['1'][k] for k in ['tp','fp','fn','tn']),300)
