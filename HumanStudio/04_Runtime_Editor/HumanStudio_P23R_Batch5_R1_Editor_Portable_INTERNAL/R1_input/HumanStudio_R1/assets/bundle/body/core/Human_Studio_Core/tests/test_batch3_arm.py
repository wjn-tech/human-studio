"""Run from core: python -m unittest discover -s tests -p test_batch3_arm.py -v."""
import pathlib
import unittest
import numpy as np
from anatomy.landmarks import calibrate as anatomical_landmarks
from deformation.batch3_arm import build
from measurements.batch3 import calibrate,augment
from measurements.engine import measure

class Batch3ArmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f=pathlib.Path(__file__).resolve().parents[1]/"canonical"/"body.npz"
        with np.load(f) as a:
            cls.v,cls.t,cls.h=(np.array(a[k],dtype=int if k=="tri" else float) for k in ("v","tri","head_top"))
        cls.l=anatomical_landmarks(cls.v)
        cls.r=calibrate(cls.v,cls.t,cls.l)
        cls.fields=build(cls.v)
    def measurements(self,v,h):
        m,p=measure(v,self.t,self.l,h,paths=True)
        augment(m,v,self.t,self.l,h,p,self.r)
        return m,p
    def test_guides_and_affine_transport(self):
        v=self.v
        m0,p=self.measurements(v,self.h)
        names=("upper_arm_length","forearm_length","thigh_length","calf_length")
        for n in names:
            x=[np.linalg.norm(np.diff(p[n+"_"+s],axis=0)) for s in ("left","right")]
            self.assertAlmostEqual(m0[n],np.mean(x),places=12)
        self.assertAlmostEqual(m0["upper_arm_length"]+m0["forearm_length"],m0["arm_length"],places=12)
        for scale in (.93,1.07):
            m,_=self.measurements(v*scale+[.023,-.016,.031],self.h*scale+.031)
            for n in names:
                self.assertAlmostEqual(m[n],m0[n]*scale,places=12)
    def test_segment_effects_rigid_hand_and_sane_edges(self):
        v=self.v
        m0,_=self.measurements(v,self.h)
        for name,field in self.fields.items():
            for u in (-1,1):
                with self.subTest(name=name,u=u):
                    m,_=self.measurements(v+field*u,self.h)
                    for k in ("upper_arm_length","forearm_length","thigh_length","calf_length"):
                        dt=m[k]-m0[k]
                        if name==k:self.assertAlmostEqual(dt,u*(.014 if k.startswith("upper") else .015),delta=4e-5)
                        else:self.assertAlmostEqual(dt,0,places=10)
                    for s,sign in (("left",1),("right",-1)):
                        dh=field[self.l["groups"]["hand_"+s]]
                        np.testing.assert_allclose(dh,np.tile(dh[0],(len(dh),1)),atol=1e-12)
                        self.assertEqual(np.sign(dh[0,0]),sign if name!="elbow_contour" else 0)
                    q=v+field*u
                    def normals(a):
                        return np.cross(a[self.t[:,1]]-a[self.t[:,0]],a[self.t[:,2]]-a[self.t[:,0]])
                    nv,nq=normals(v),normals(q)
                    safe=np.linalg.norm(nv,axis=1)>1e-10
                    self.assertTrue(np.all(np.sum(nv[safe]*nq[safe],axis=1)>0))
                    e=self.t[:,[0,1,2,0]]
                    a=np.linalg.norm(np.diff(v[e],axis=1),axis=-1)
                    b=np.linalg.norm(np.diff(q[e],axis=1),axis=-1)
                    ratio=b[a>1e-8]/a[a>1e-8]
                    self.assertGreater(ratio.min(),.80)
                    self.assertLess(ratio.max(),1.20)
if __name__=="__main__":
    unittest.main()
