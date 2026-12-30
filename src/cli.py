"""CLI over simulated packets or a JSON packet file.

  python -m src.cli demo
  python -m src.cli run examples/sample_packets.json --log out.csv
  python -m src.cli calibrate --tx -59 --sample=-70:2 --sample=-82:5
"""
import argparse, json, sys

from .advertisement import Packet, build_advertisement
from .distance import calibrate
from .tracker import BeaconTracker


def demo_packets():
    near = build_advertisement(name="desk-beacon", tx_power=-59,
                               manufacturer_id=0x004C,
                               manufacturer_data=b"\x02\x15")
    far = build_advertisement(name="hall-beacon", tx_power=-59)
    packets = []
    for t, rssi in enumerate([-92, -88, -80, -74, -68, -63, -60, -62,
                              -70, -79, -88, -93, -95, -96]):
        packets.append(Packet("AA:BB:CC:DD:EE:01", rssi, near, float(t * 2)))
        packets.append(Packet("AA:BB:CC:DD:EE:02", -90 + (t % 3), far,
                              float(t * 2)))
    return packets


def print_run(tracker):
    for row in tracker.log:
        event = f"  <-- {row['event']}" if row["event"] else ""
        print(f"t={row['timestamp']:5.0f}s {row['mac']} "
              f"{row['name'] or '(unnamed)':12s} rssi={row['rssi']:4d} "
              f"smoothed={row['smoothed_rssi']:6.1f} "
              f"dist~{row['distance_m']:.2f}m present={row['present']}{event}")
    print("\nsummary:")
    for s in tracker.summary():
        print(f"  {s['mac']} {s['name']}: {s['sightings']} sightings, "
              f"last smoothed RSSI {s['smoothed_rssi']} dBm, "
              f"~{s['distance_m']} m, present={s['present']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="BLE beacon tracker (host)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    run = sub.add_parser("run")
    run.add_argument("file"); run.add_argument("--log")
    run.add_argument("--path-loss", type=float, default=2.0)
    cal = sub.add_parser("calibrate")
    cal.add_argument("--tx", type=int, default=-59)
    cal.add_argument("--sample", action="append", required=True)
    args = parser.parse_args(argv)
    if args.cmd == "calibrate":
        samples = [(float(s.partition(":")[0]), float(s.partition(":")[2]))
                   for s in args.sample]
        print(f"path-loss exponent n = {calibrate(samples, args.tx):.2f}")
        return 0
    tracker = BeaconTracker(path_loss=getattr(args, "path_loss", 2.0))
    if args.cmd == "demo":
        tracker.ingest_many(demo_packets())
    else:
        with open(args.file) as f:
            tracker.ingest_many([Packet.from_dict(r) for r in json.load(f)])
        if args.log:
            with open(args.log, "w") as f:
                f.write(tracker.log_csv())
            print(f"log written to {args.log}\n")
    print_run(tracker)
    return 0


if __name__ == "__main__":
    sys.exit(main())
