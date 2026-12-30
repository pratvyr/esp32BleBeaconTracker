# Report — esp32-ble-beacon-tracker (2026-12-30)

## Objective

Build the host side of an ESP32 BLE beacon tracker: parse advertisement
packets, estimate distance from RSSI with calibration, detect presence
without threshold flapping, and log sightings. Include the ESP32 scan
sketch that would feed it.

## How it works

Firmware prints `timestamp_ms,mac,rssi,adv_hex` per sighting. The Python
host parses AD structures (`src/advertisement.py`), smooths RSSI with an
exponential moving average, estimates distance with the log-distance
path-loss model (`src/distance.py`, calibratable by least squares from
known-distance samples), and runs presence detection with separate
enter (-70 dBm) / exit (-85 dBm) thresholds plus a seen-timeout
(`src/presence.py`). `src/tracker.py` keeps per-beacon state and exports
the sighting log as CSV/JSON; `src/cli.py` has demo/run/calibrate modes.

## Tests actually run

`python3 -m unittest discover -s tests` — **17 tests, OK** (run
2026-12-30). Covers advertisement round-trip and truncated-payload
rejection, packet validation, distance at 1 m, calibration recovering a
known exponent (n=3 from synthetic samples), hysteresis no-flap
behaviour, timeout expiry, tracker enter/leave on the demo stream, log
formats, and the CLI demo/calibrate paths. Two failures found and fixed
during development: argparse rejecting `--sample -70:2` (now
`--sample=-70:2`) and the demo stream ending before smoothed RSSI crossed
the exit threshold.

Demo run (`python3 -m src.cli demo`) verified manually: desk-beacon
enters at t=12s and leaves at t=24s; hall-beacon never becomes present.

## Honest limitations

- **Firmware is not hardware-validated.** Not flashed, not compiled in
  Arduino IDE; written from the ESP32 BLE examples.
- All packets are simulated; no live serial ingestion yet.
- Distance estimates blow up at weak RSSI (exponential model) — useful
  as near/room/far only. No accuracy measurements taken.

## Next steps

Flash the sketch, capture real serial output, add a serial reader mode,
and calibrate `n` in my room with a beacon at measured distances.
