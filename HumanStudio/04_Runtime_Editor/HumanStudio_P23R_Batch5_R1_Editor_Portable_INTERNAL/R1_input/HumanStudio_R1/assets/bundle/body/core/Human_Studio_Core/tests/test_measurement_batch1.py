"""Run: python -m unittest discover -s tests -p test_measurement_batch1.py from core."""
import pathlib
import unittest
import numpy as np
from anatomy.landmarks import calibrate as landmarks_of
from measurements.engine import measure
from measurements.batch1 import augment, calibrate

DIMENSIONS = ["body_width","body_depth","torso_length","neck_length","neck_width",
              "neck_depth","rib_length","pelvis_depth"]
RATIOS = ["shoulder_waist_ratio","waist_hip_ratio","armspan_height_ratio",
          "leg_height_ratio","torso_height_ratio","neck_width_depth_ratio","rib_width_depth_ratio"]

class Batch1Measurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = pathlib.Path(__file__).resolve().parents[1] / "canonical" / "body.npz"
        with np.load(f) as a:
            cls.v, cls.tri, cls.head = (np.array(a[k],dtype=float if k!="tri" else int)
                                      for k in ("v","tri","head_top"))
        cls.landmarks = landmarks_of(cls.v)
        cls.refs = calibrate(cls.v, cls.tri)

    def get(self, v, h):
        m, p = measure(v,self.tri,self.landmarks,h,paths=True)
        augment(m,v,self.tri,self.landmarks,h,p,self.refs)
        return m,p

    def test_baseline(self):
        m,p = self.get(self.v,self.head)
        for name in DIMENSIONS+RATIOS+["shoulder_slope"]:
            with self.subTest(name=name):
                self.assertTrue(0 < m[name] < 10)
        for name in DIMENSIONS:
            if name == "rib_length":
                for side in ("left","right"):
                    k = f"{name}_{side}"
                    self.assertAlmostEqual(np.linalg.norm(np.diff(p[k],axis=0)),m[k],places=10)
            else:
                self.assertAlmostEqual(np.linalg.norm(np.diff(p[name],axis=0)),m[name],places=10)

    def test_frozen_carriers_follow_affine_scaling_and_translation(self):
        shift = np.array([.031,-.038,.021])
        m0,_ = self.get(self.v,self.head)
        for scale in (.93,1.07):
            m,_ = self.get(self.v*scale+shift,self.head*scale+shift[2])
            for name in DIMENSIONS:
                with self.subTest(scale=scale,name=name):
                    self.assertAlmostEqual(m[name],m0[name]*scale,delta=.0004)
            for name in RATIOS+["shoulder_slope"]:
                with self.subTest(scale=scale,name=name):
                    self.assertAlmostEqual(m[name],m0[name],delta=.001)

    def test_frozen_carriers_follow_local_warp(self):
        m0,_ = self.get(self.v,self.head)
        v = self.v.copy()
        local = np.exp(-((v[:,2]-1.185)/.035)**4)
        v[:,0] *= 1+.07*local
        v[:,1] *= 1+.05*local
        m,_ = self.get(v,self.head)
        self.assertAlmostEqual(m["body_width"]/m0["body_width"],1.07,delta=.003)
        self.assertAlmostEqual(m["body_depth"]/m0["body_depth"],1.05,delta=.003)
        for name in ("neck_length","neck_width","neck_depth","pelvis_depth","shoulder_slope"):
            self.assertAlmostEqual(m[name],m0[name],delta=1e-10)

if __name__=="__main__":
    unittest.main()
