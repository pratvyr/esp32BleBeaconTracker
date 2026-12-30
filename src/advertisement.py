"""Parse BLE advertisement payloads (AD-structure format).

Payload = sequence of [length][type][data...] blocks, length counts the
type byte plus data. Unknown types are kept raw instead of dropped.
"""
from dataclasses import dataclass, field
import re

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
AD_FLAGS, AD_NAME_SHORT, AD_NAME_COMPLETE = 0x01, 0x08, 0x09
AD_TX_POWER, AD_MANUFACTURER = 0x0A, 0xFF


class AdvertisementError(ValueError):
    pass


@dataclass
class Advertisement:
    name: str | None = None
    tx_power: int | None = None
    flags: int | None = None
    uuid16: list[int] = field(default_factory=list)
    uuid128: list[str] = field(default_factory=list)
    manufacturer_id: int | None = None
    manufacturer_data: bytes = b""
    unknown: dict[int, bytes] = field(default_factory=dict)


@dataclass
class Packet:
    """One sighting, as firmware prints it / simulated JSON gives it."""
    mac: str
    rssi: int
    adv_hex: str
    timestamp: float = 0.0

    def __post_init__(self):
        if not MAC_RE.match(self.mac or ""):
            raise AdvertisementError(f"bad MAC address: {self.mac!r}")
        self.mac = self.mac.upper()
        if not -127 <= int(self.rssi) <= 0:
            raise AdvertisementError(f"RSSI out of plausible range: {self.rssi}")
        bytes.fromhex(self.adv_hex)  # fail early on bad hex

    @classmethod
    def from_dict(cls, d):
        try:
            return cls(mac=d["mac"], rssi=int(d["rssi"]),
                       adv_hex=str(d["adv_hex"]),
                       timestamp=float(d.get("timestamp", 0)))
        except (KeyError, TypeError, ValueError) as e:
            raise AdvertisementError(f"bad packet record {d!r}: {e}") from e


def parse_advertisement(data: bytes) -> Advertisement:
    adv = Advertisement()
    i = 0
    while i < len(data):
        length = data[i]
        if length == 0:
            break  # padding
        end = i + 1 + length
        if end > len(data):
            raise AdvertisementError(
                f"AD structure at offset {i} claims {length} bytes, "
                f"only {len(data) - i - 1} left")
        ad_type, body = data[i + 1], data[i + 2:end]
        if ad_type == AD_FLAGS and body:
            adv.flags = body[0]
        elif ad_type in (AD_NAME_SHORT, AD_NAME_COMPLETE):
            name = body.decode("utf-8", errors="replace").strip("\x00")
            if ad_type == AD_NAME_COMPLETE or adv.name is None:
                adv.name = name
        elif ad_type == AD_TX_POWER and body:
            adv.tx_power = int.from_bytes(body[:1], "little", signed=True)
        elif ad_type in (0x02, 0x03):
            for j in range(0, len(body) - 1, 2):
                adv.uuid16.append(int.from_bytes(body[j:j + 2], "little"))
        elif ad_type in (0x06, 0x07):
            for j in range(0, len(body) - 15, 16):
                adv.uuid128.append(body[j:j + 16][::-1].hex())
        elif ad_type == AD_MANUFACTURER and len(body) >= 2:
            adv.manufacturer_id = int.from_bytes(body[:2], "little")
            adv.manufacturer_data = body[2:]
        else:
            adv.unknown[ad_type] = body
        i = end
    return adv


def parse_hex(adv_hex: str) -> Advertisement:
    try:
        raw = bytes.fromhex(adv_hex)
    except ValueError as e:
        raise AdvertisementError(f"bad advertisement hex: {e}") from e
    return parse_advertisement(raw)


def build_advertisement(name=None, tx_power=None, manufacturer_id=None,
                        manufacturer_data=b"") -> str:
    """Build payload hex. Handy for simulation and tests."""
    out = bytearray(b"\x02\x01\x06")
    if name:
        encoded = name.encode()
        out += bytes([len(encoded) + 1, AD_NAME_COMPLETE]) + encoded
    if tx_power is not None:
        out += bytes([2, AD_TX_POWER, tx_power & 0xFF])
    if manufacturer_id is not None:
        body = manufacturer_id.to_bytes(2, "little") + manufacturer_data
        out += bytes([len(body) + 1, AD_MANUFACTURER]) + body
    return out.hex().upper()
