import unittest
from identifiers import NAMES, OPTIONS, lookup, option_id, profile_id


class NamesTest(unittest.TestCase):
    def test_vectors(self):
        self.assertEqual(profile_id("ADS2xZoomGamepadSensitivityMultiplier"), "BBB0F415")
        self.assertEqual(profile_id("gyroSensitivityHorizontal"), "886A7671")
        self.assertEqual(profile_id("pingWheelDelayKBM"), "68573C1D")
        self.assertEqual(option_id("telemetry_gpu_time"), "5C26A5FEF2E9CF43")
        self.assertEqual(option_id("telemetry_gpu_clock"), "3E4787FBB8A400FC")
        self.assertGreaterEqual(len(NAMES), 600)
        self.assertGreaterEqual(len(OPTIONS), 140)

    def test_motion_control_token(self):
        token = "3C5B65A6F965D38B"
        self.assertEqual(option_id("motion_reduction_control"), token)
        self.assertEqual(OPTIONS[token]["option"], "motion_reduction_control")

    def test_boundaries(self):
        filename = "g.cod26.1.0.b"
        self.assertIsNotNone(lookup(filename, 1, "BBB0F415@1", "f32"))
        self.assertIsNone(lookup(filename, 1, "BBB0F415@1", "bool"))
        self.assertIsNone(lookup(filename, 2, "BBB0F415@1", "f32"))
        self.assertIsNone(lookup(filename, 1, "BBB0F415@0", "f32"))
        self.assertIsNone(lookup("g.cod26.pm.1.0.b", 1, "BBB0F415@1", "f32"))
