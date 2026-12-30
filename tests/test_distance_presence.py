import unittest
from src.distance import (CalibrationError, RssiSmoother, calibrate,
                          estimate_distance)
from src.presence import PresenceDetector


class TestDistance(unittest.TestCase):
    def test_one_metre_at_tx(self):
        self.assertAlmostEqual(estimate_distance(-59, -59, 2.0), 1.0)

    def test_weaker_is_farther(self):
        self.assertGreater(estimate_distance(-80), estimate_distance(-65))

    def test_calibrate_recovers_n(self):
        samples = [(-68.03, 2), (-73.31, 3), (-79.97, 5), (-89, 10)]
        self.assertAlmostEqual(calibrate(samples, -59), 3.0, places=1)

    def test_calibrate_rejects_useless(self):
        with self.assertRaises(CalibrationError):
            calibrate([(-59, 1)], -59)
        with self.assertRaises(CalibrationError):
            calibrate([(-70, 0)], -59)

    def test_smoother(self):
        s = RssiSmoother(alpha=0.5)
        self.assertEqual(s.update(-60), -60)
        self.assertEqual(s.update(-80), -70)


class TestPresence(unittest.TestCase):
    def test_hysteresis_no_flap(self):
        d = PresenceDetector(-70, -85)
        mac = "AA:BB:CC:DD:EE:01"
        self.assertIsNone(d.update(mac, -80, 0))
        self.assertEqual(d.update(mac, -65, 1).kind, "entered")
        self.assertIsNone(d.update(mac, -80, 2))
        self.assertTrue(d.is_present(mac))
        self.assertEqual(d.update(mac, -90, 3).kind, "left")
        self.assertIsNone(d.update(mac, -80, 4))

    def test_timeout(self):
        d = PresenceDetector(timeout=10)
        d.update("AA:BB:CC:DD:EE:01", -60, 0)
        self.assertEqual(d.expire(5), [])
        self.assertEqual([e.kind for e in d.expire(11)], ["left"])

    def test_bad_thresholds(self):
        with self.assertRaises(ValueError):
            PresenceDetector(-85, -70)


if __name__ == "__main__":
    unittest.main()
