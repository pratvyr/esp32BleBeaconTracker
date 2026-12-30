"""Presence detection with hysteresis.

One threshold flaps when a beacon sits right at it. Entering needs
rssi >= enter_dbm, leaving needs rssi < exit_dbm, with a gap between.
Also gone if unseen for timeout seconds.
"""
from dataclasses import dataclass


@dataclass
class PresenceEvent:
    mac: str
    kind: str  # "entered" or "left"
    timestamp: float
    rssi: float | None = None


class PresenceDetector:
    def __init__(self, enter_dbm=-70, exit_dbm=-85, timeout=30.0):
        if exit_dbm >= enter_dbm:
            raise ValueError("exit threshold must be below enter threshold")
        self.enter_dbm, self.exit_dbm, self.timeout = enter_dbm, exit_dbm, timeout
        self._present = {}
        self.events = []

    def is_present(self, mac):
        return mac.upper() in self._present

    def update(self, mac, rssi, timestamp):
        mac = mac.upper()
        event = None
        if mac not in self._present and rssi >= self.enter_dbm:
            self._present[mac] = timestamp
            event = PresenceEvent(mac, "entered", timestamp, rssi)
        elif mac in self._present:
            if rssi < self.exit_dbm:
                del self._present[mac]
                event = PresenceEvent(mac, "left", timestamp, rssi)
            else:
                self._present[mac] = timestamp
        if event:
            self.events.append(event)
        return event

    def expire(self, now):
        gone = [m for m, seen in self._present.items()
                if now - seen > self.timeout]
        events = []
        for mac in gone:
            del self._present[mac]
            ev = PresenceEvent(mac, "left", now, None)
            self.events.append(ev); events.append(ev)
        return events
