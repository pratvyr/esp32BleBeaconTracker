"""Glue: packets in, per-beacon state + a log out."""
import csv, io, json
from dataclasses import dataclass, field

from .advertisement import Packet, parse_hex
from .distance import RssiSmoother, estimate_distance
from .presence import PresenceDetector


@dataclass
class BeaconState:
    mac: str
    name: str | None = None
    tx_power: int = -59
    smoothed_rssi: float | None = None
    distance_m: float | None = None
    last_seen: float = 0.0
    sightings: int = 0
    _smoother: RssiSmoother = field(default_factory=RssiSmoother, repr=False)


class BeaconTracker:
    def __init__(self, path_loss=2.0, enter_dbm=-70, exit_dbm=-85, timeout=30.0):
        self.path_loss = path_loss
        self.presence = PresenceDetector(enter_dbm, exit_dbm, timeout)
        self.beacons, self.log = {}, []

    def ingest(self, packet: Packet):
        adv = parse_hex(packet.adv_hex)
        state = self.beacons.setdefault(packet.mac, BeaconState(packet.mac))
        if adv.name:
            state.name = adv.name
        if adv.tx_power is not None:
            state.tx_power = adv.tx_power
        state.smoothed_rssi = state._smoother.update(packet.rssi)
        state.distance_m = estimate_distance(
            state.smoothed_rssi, state.tx_power, self.path_loss)
        state.last_seen, state.sightings = packet.timestamp, state.sightings + 1
        event = self.presence.update(packet.mac, state.smoothed_rssi,
                                     packet.timestamp)
        row = {"timestamp": packet.timestamp, "mac": packet.mac,
               "name": state.name or "", "rssi": packet.rssi,
               "smoothed_rssi": round(state.smoothed_rssi, 1),
               "distance_m": round(state.distance_m, 2),
               "present": self.presence.is_present(packet.mac),
               "event": event.kind if event else ""}
        self.log.append(row)
        return row

    def ingest_many(self, packets):
        return [self.ingest(p) for p in packets]

    def summary(self):
        rows = []
        for mac in sorted(self.beacons):
            s = self.beacons[mac]
            rows.append({"mac": mac, "name": s.name or "(unnamed)",
                         "sightings": s.sightings,
                         "smoothed_rssi": round(s.smoothed_rssi, 1),
                         "distance_m": round(s.distance_m, 2),
                         "present": self.presence.is_present(mac),
                         "last_seen": s.last_seen})
        return rows

    def log_csv(self):
        buf = io.StringIO()
        if self.log:
            w = csv.DictWriter(buf, fieldnames=list(self.log[0].keys()))
            w.writeheader(); w.writerows(self.log)
        return buf.getvalue()

    def log_json(self):
        return json.dumps(self.log, indent=2)
