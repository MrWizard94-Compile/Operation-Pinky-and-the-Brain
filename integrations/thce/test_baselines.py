"""Independent conventional outcomes and admission-boundary controls."""
from pathlib import Path
import math
import tempfile
import unittest
import numpy as np

from baselines import (q8_product,q8_table,representations,discrete_q8,
                       coaxial_vectorized,complex_euler,analytic_field,
                       ring_observations,admit_ring,contour_samples,
                       guarded_conventional,field_chirality)
from experiment import admitted_winding,comparable_history_measurement,load_pinned


class ArithmeticTests(unittest.TestCase):
    def test_q8_representation_all_products(self):
        mats=representations()
        table=q8_table()
        for a in range(8):
            for b in range(8):
                self.assertTrue(np.array_equal(mats[a]@mats[b],mats[table[a,b]]))
        self.assertEqual((q8_product(1,2),q8_product(2,1)),(3,7))

    def test_q8_associativity(self):
        for a in range(8):
            for b in range(8):
                for c in range(8):
                    self.assertEqual(q8_product(q8_product(a,b),c),q8_product(a,q8_product(b,c)))

    def test_disjoint_writes_cannot_encode_order(self):
        a,compact_a=discrete_q8(0)
        b,compact_b=discrete_q8(1)
        self.assertTrue(np.array_equal(a,b))
        self.assertEqual((a.nbytes,compact_a,compact_b),(65536,1024,1024))

    def test_coaxial_matrix_is_unitary_and_distinct(self):
        a,b=coaxial_vectorized(0),coaxial_vectorized(1)
        self.assertGreater(np.sum(np.abs(a-b)),1)
        for x in (a,b):
            self.assertTrue(np.allclose(x@x.conj().transpose(0,2,1),np.eye(2),atol=1e-10,rtol=1e-10))

    def test_complex_solver_mass_normalization(self):
        for gauge in (0.0,2.5,15.0):
            u,d=complex_euler(gauge,1)
            self.assertAlmostEqual(float(np.sum(np.abs(u)**2+np.abs(d)**2)),100.0,places=10)
            self.assertTrue(np.all(np.isfinite(u)) and np.all(np.isfinite(d)))

    def test_invalid_parameters(self):
        for bad in (-1,2,True,1.5):
            with self.assertRaises(ValueError):
                discrete_q8(bad)
            with self.assertRaises(ValueError):
                coaxial_vectorized(bad)
        with self.assertRaises(ValueError):
            complex_euler(3,1)


class ReadoutTests(unittest.TestCase):
    def test_known_contour_charges_and_orientation(self):
        for charge in (-2,-1,0,1,2):
            psi,c,r=analytic_field(64,charge,11)
            self.assertAlmostEqual(guarded_conventional(psi,c,r,"CCW",64)["winding"],charge,places=9)
            self.assertAlmostEqual(guarded_conventional(psi,c,r,"CW",64)["winding"],-charge,places=9)

    def test_zero_is_undefined_not_vacuum(self):
        raw=ring_observations(np.zeros(64,dtype=complex))
        self.assertEqual(raw["winding"],0)
        with self.assertRaises(ValueError):
            admit_ring(np.zeros(64,dtype=complex))
        self.assertEqual(admit_ring(np.ones(64,dtype=complex))["winding"],0)

    def test_admission_before_upstream_call(self):
        class NeverCalled:
            def classify_field(self,*args,**kwargs):
                raise AssertionError("upstream was invoked for inadmissible field")
        psi,c,r=analytic_field(64,1,23)
        for a,center,rad,dr,n in [(np.zeros_like(psi),c,r,"CW",64),
                                  (psi,c,100,"CW",64),(psi,c,r,"invalid",64),
                                  (psi,c,r,"CCW",16),(psi,c,r,"CCW",257)]:
            with self.assertRaises(ValueError):
                admitted_winding(NeverCalled(),a,center,rad,dr,n)

    def test_near_aliased_sample_rejected(self):
        psi,c,r=analytic_field(64,16,47,noise=False)
        with self.assertRaisesRegex(ValueError,"phase step"):
            guarded_conventional(psi,c,r,"CCW",32)

    def test_identical_field_and_orientation_confounds(self):
        self.assertFalse(comparable_history_measurement("a","a","CW","CCW"))
        self.assertFalse(comparable_history_measurement("a","a","CCW","CCW"))
        self.assertFalse(comparable_history_measurement("a","b","CW","CCW"))
        self.assertTrue(comparable_history_measurement("a","b","CCW","CCW"))

    def test_readout_separates_winding_from_mass(self):
        d=np.exp(2j*math.pi*np.arange(64)/64)
        u=np.zeros(64,dtype=complex);u[20]=1
        got=field_chirality(u,d)
        self.assertEqual((got["winding_prediction"],got["centroid_prediction"]),(1,-1))

    def test_pinned_source_missing_or_wrong_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                load_pinned(Path(d))
            p=Path(d)/"discrete_cellular_matrix.py"
            p.write_text("raise AssertionError('must not run')\n")
            with self.assertRaisesRegex(ValueError,"pinned source mismatch"):
                load_pinned(Path(d))


if __name__=="__main__":
    unittest.main()
