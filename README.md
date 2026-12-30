# esp32-ble-beacon-tracker

An ESP32 scans for BLE beacons; a Python host works out which ones are
actually near. I wanted presence detection ("is my beacon in the room?")
without the enter/leave flapping you get from a single RSSI threshold.

Honest status: the firmware sketch in `firmware/` is **not
hardware-validated** — I wrote it from the ESP32 Arduino BLE examples and
haven't flashed it on a board yet. The Python side is fully tested with
simulated advertisement packets, which is where all the actual logic is.

## How it works

- `firmware/esp32_ble_scan.ino` — scans, prints one CSV line per sighting
  over serial: `timestamp_ms,mac,rssi,adv_hex`. Deliberately dumb.
- `src/advertisement.py` — parses the AD-structure payload (name, TX
  power, manufacturer data, UUIDs; unknown types kept raw).
- `src/distance.py` — log-distance path-loss model,
  `distance = 10 ** ((tx_power - rssi) / (10 * n))`, plus least-squares
  calibration of `n` from samples at known distances, and RSSI smoothing
  (raw RSSI jumps around a lot).
- `src/presence.py` — hysteresis: enter at ≥ -70 dBm, leave below
  -85 dBm, so a beacon near the boundary doesn't spam events. Also a
  timeout for beacons that just stop advertising.
- `src/tracker.py` / `src/cli.py` — per-beacon state, CSV/JSON logging, CLI.

## Run it

Python 3.10+, standard library only.

```bash
python -m src.cli demo
python -m src.cli run examples/sample_packets.json --log out.csv
python -m src.cli calibrate --tx -59 --sample=-70:2 --sample=-82:5
python -m unittest discover -s tests
```

Sample output from `demo` (a beacon walking towards the scanner, then
away, plus a far one that never counts as present) — trimmed:

```
t=    8s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -68 smoothed= -77.3 dist~8.27m present=False
t=   10s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -63 smoothed= -72.3 dist~4.64m present=False
t=   12s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -60 smoothed= -68.0 dist~2.82m present=True  <-- entered
t=   14s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -62 smoothed= -65.9 dist~2.21m present=True
t=   22s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -93 smoothed= -82.7 dist~15.39m present=True
t=   24s AA:BB:CC:DD:EE:01 desk-beacon  rssi= -95 smoothed= -87.0 dist~25.22m present=False  <-- left
```

Note the distance numbers at weak RSSI get silly (the model is
exponential). Treat distance as near/room/far, not metres you can trust.

## Limitations

- Firmware not flashed/tested on hardware yet.
- No live serial reader yet — packets come from simulation or a JSON file.
- RSSI distance is rough indoors; calibration helps but walls win.
