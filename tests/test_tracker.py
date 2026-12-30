import json, unittest
from src.advertisement import Packet, build_advertisement
from src.cli import demo_packets, main
from src.tracker import BeaconTracker


class TestTracker(unittest.TestCase):
    def test_ingest(self):
        t = BeaconTracker()
        t.ingest(Packet("AA:BB:CC:DD:EE:01", -59,
                        build_advertisement("desk-beacon", -59), 0))
        s = t.summary()[0]
        self.assertEqual(s["name"], "desk-beacon")
        self.assertAlmostEqual(s["distance_m"], 1.0)
        self.assertTrue(s["present"])

    def test_demo_enter_leave_far_never_present(self):
        t = BeaconTracker(); t.ingest_many(demo_packets())
        kinds = [e.kind for e in t.presence.events]
        self.assertIn("entered", kinds); self.assertIn("left", kinds)
        far = [s for s in t.summary() if s["name"] == "hall-beacon"][0]
        self.assertFalse(far["present"])

    def test_logs(self):
        t = BeaconTracker(); t.ingest_many(demo_packets())
        self.assertIn("mac", t.log_csv().splitlines()[0])
        self.assertEqual(len(json.loads(t.log_json())), len(t.log))

    def test_cli(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["calibrate", "--sample=-70:2", "--sample=-82:5"]), 0)


if __name__ == "__main__":
    unittest.main()
