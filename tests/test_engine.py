import math
import os
import tempfile
import unittest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from band_engine.validator import IncarValidator
from band_engine.kpath import KPathGenerator
from band_engine.extractor import BandFeatureExtractor

class TestBandEngine(unittest.TestCase):
    def test_incar_consistency_catch_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            f_r = os.path.join(tmp, "INCAR_R")
            f_s = os.path.join(tmp, "INCAR_S")
            f_b = os.path.join(tmp, "INCAR_B")
            with open(f_r, "w") as f: f.write("ENCUT = 500\nISPIN = 2\n")
            with open(f_s, "w") as f: f.write("ENCUT = 500\nISPIN = 1\nNSW = 0\nLCHARG = .TRUE.\n")
            with open(f_b, "w") as f: f.write("ENCUT = 500\nISPIN = 2\nICHARG = 11\nISMEAR = 0\n")
            rep = IncarValidator.validate_pipeline_consistency(f_r, f_s, f_b)
            self.assertFalse(rep["passed"])
            self.assertTrue(any("ISPIN" in e for e in rep["errors"]))

    def test_2d_hex_lattice_kpath(self):
        with tempfile.TemporaryDirectory() as tmp:
            pos = os.path.join(tmp, "POSCAR")
            kp = os.path.join(tmp, "KPOINTS")
            with open(pos, "w") as f:
                f.write("2D Hex Monolayer\n1.0\n3.18 0.0 0.0\n-1.59 2.75396 0.0\n0.0 0.0 20.0\nMo S\n1 2\nDirect\n0 0 0.5\n0.333 0.667 0.55\n0.333 0.667 0.45\n")
            res = KPathGenerator.generate_kpoints(pos, kp, npoints=30)
            self.assertEqual(res["system"], "2D_HEX")
            self.assertEqual(res["kpath"], ["Gamma", "M", "K", "Gamma"])

    def test_effective_mass_parabolic_dispersion(self):
        # 构造精确抛物线能带 E(k) = E0 + (hbar^2 / 2 m*) k^2，设定目标有效质量 m* = 0.5 m0
        a = 5.0
        direct_vecs = [[a, 0.0, 0.0], [0.0, a, 0.0], [0.0, 0.0, a]]
        b1 = 2.0 * math.pi / a
        target_me = 0.5
        k_fracs = [-0.02, 0.0, 0.02]
        with tempfile.TemporaryDirectory() as tmp:
            eig = os.path.join(tmp, "EIGENVAL")
            with open(eig, "w") as f:
                f.write("  1  1  1  1\n  0.0 0.0 0.0 0.0 0.0\n  1.0E-4\n  CAR\n  Test\n  2  3  2\n\n")
                for idx, kf in enumerate(k_fracs):
                    k_cart = kf * b1
                    e_cb = 1.5 + (BandFeatureExtractor.HBAR2_OVER_M0 / (2.0 * target_me)) * (k_cart ** 2)
                    e_vb = -0.5 - (BandFeatureExtractor.HBAR2_OVER_M0 / (2.0 * 1.0)) * (k_cart ** 2)
                    f.write(f"  {kf:.6f}  0.000000  0.000000  0.333333\n")
                    f.write(f"    1   {e_vb:.8f}   1.000000\n")
                    f.write(f"    2   {e_cb:.8f}   0.000000\n\n")
            feats = BandFeatureExtractor.extract_features(eig, direct_vecs)
            self.assertEqual(feats["gap_type"], "DIRECT")
            self.assertAlmostEqual(feats["band_gap_ev"], 2.0, places=3)
            self.assertAlmostEqual(feats["electron_eff_mass_m0"], 0.5, places=2)
            self.assertAlmostEqual(feats["hole_eff_mass_m0"], 1.0, places=2)

if __name__ == "__main__":
    unittest.main(verbosity=2)
