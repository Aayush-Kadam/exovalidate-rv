import unittest
import numpy as np
from scipy.stats import multivariate_normal
from replay import predict,design,replay
from exovalidate import audit,score

class Checks(unittest.TestCase):
    def test_reference(self):
        rng=np.random.default_rng(3)
        for n in range(1,21):
            y,m=rng.normal(size=(2,n))
            x=rng.normal(size=(n,n))
            C=x@x.T+np.eye(n)
            self.assertAlmostEqual(score(y,m,C),multivariate_normal.logpdf(y,m,C),places=9)
    def test_two_group_reversal(self):
        a=audit([2,2,-1],list('abc'),([0]*3,np.eye(3)),([1]*3,np.eye(3)))
        self.assertEqual(a['minimum_groups'],2)
    def test_tie(self):
        m=(np.zeros(3),np.eye(3))
        self.assertIsNone(audit([2,2,-1],list('abc'),m,m)['minimum_groups'])
    def test_block(self):
        a=audit([2,2,-1,0],list('aabc'),([0]*4,np.eye(4)),([1]*4,np.eye(4)))
        self.assertEqual(a['minimum_groups'],1)
    def test_reject(self):
        for c in [[[1,0],[2,1]],[[0,0],[0,0]],[[1,0],[0,np.nan]]]:
            with self.assertRaises((ValueError,np.linalg.LinAlgError)):score([1,2],[1,2],c)
    def test_budget(self):
        with self.assertRaises(ValueError): audit(np.ones(300),range(300),None,None)
    def test_future_values_unused(self):
        t=np.arange(16.)
        def fit(y):return predict(t,y,np.ones(16),10,[6],2,3)
        for x,z in zip(fit(t),fit(t[:10])):np.testing.assert_allclose(x,z)
    def test_predict_vs_conditional_gaussian(self):
        t=np.arange(16.)
        X=design(t,[6])
        C=5*np.eye(16)+9*np.exp(-abs(t[:,None]-t)/5)+1e5*X@X.T
        H=C[10:,:10]@np.linalg.inv(C[:10,:10])
        mu,V=predict(t,t[:10],np.ones(16),10,[6],2,3)
        np.testing.assert_allclose(mu,H@t[:10],atol=.001)
        np.testing.assert_allclose(V,C[10:,10:]-H@C[:10,10:],atol=.001)
    def test_replay(self):
        self.assertEqual(len(replay()['runs']),12)
