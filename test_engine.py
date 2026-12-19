import json,pathlib,unittest,copy
import numpy as np
from engine import *
P=pathlib.Path(__file__).parent
class Tests(unittest.TestCase):
 def setUp(self):self.s=json.load(open(P/'snapshot.json'))
 def test_valid(self):self.assertEqual(validate_snapshot(self.s).shape,(20,4))
 def test_duplicate(self):
  self.s['fixtures'][0]=self.s['fixtures'][1]
  with self.assertRaises(AssertionError):validate_snapshot(self.s)
 def test_mismatch(self):
  self.s['standings'][0][0]+=1
  with self.assertRaises(AssertionError):validate_snapshot(self.s)
 def test_matrix(self):
  x=fit(chronological(self.s),3,10);p,l,m=matrix(x,0,1);self.assertAlmostEqual(p.sum(),1);self.assertTrue((p>=0).all());self.assertAlmostEqual(probs(p).sum(),1)
 def test_probabilities(self):
  d=json.load(open(P/'data.json'));r=np.array([t['rank'] for t in d['teams']]);self.assertTrue(np.allclose(r.sum(0),1));self.assertTrue(np.allclose(r.sum(1),1));self.assertAlmostEqual(r[:,17:].sum(),3);self.assertTrue(np.allclose([t['curve'][-1] for t in d['teams']],1-r[:,17:].sum(1)));self.assertTrue(all(np.all(np.diff(t['curve'])>=-1e-10) for t in d['teams']));self.assertTrue(all(abs(sum(f['p'])-1)<1e-8 for f in d['fixtures']))
if __name__=='__main__':unittest.main()
