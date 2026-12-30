"""RSSI -> distance, log-distance path-loss model.

distance = 10 ** ((tx_power - rssi) / (10 * n))
tx_power = RSSI at 1 m, n ~2 free space, 2.5-4 indoors. Gives
"near / same room / far", not centimetres.
"""
import math


class CalibrationError(ValueError):
    pass


def estimate_distance(rssi, tx_power=-59, path_loss=2.0):
    if path_loss <= 0:
        raise CalibrationError("path-loss exponent must be positive")
    return 10 ** ((tx_power - rssi) / (10 * path_loss))


def calibrate(samples, tx_power=-59):
    """Fit n from (rssi, known_distance_m) samples, least squares.

    rssi = tx - 10*n*log10(d). Samples at exactly 1 m say nothing
    about n, so they are skipped.
    """
    num = den = 0.0
    used = 0
    for rssi, dist in samples:
        if dist <= 0:
            raise CalibrationError(f"distance must be positive, got {dist}")
        if abs(dist - 1.0) < 1e-9:
            continue
        x, y = 10 * math.log10(dist), tx_power - rssi
        num += x * y; den += x * x; used += 1
    if used == 0 or den == 0:
        raise CalibrationError("need at least one sample not at 1 m")
    n = num / den
    if not 0.5 <= n <= 6.0:
        raise CalibrationError(f"fitted path-loss {n:.2f} looks wrong")
    return n


class RssiSmoother:
    """Exponential moving average; raw RSSI jumps around a lot."""

    def __init__(self, alpha=0.35):
        if not 0 < alpha <= 1:
            raise CalibrationError("alpha must be in (0, 1]")
        self.alpha, self.value = alpha, None

    def update(self, rssi):
        self.value = float(rssi) if self.value is None else \
            self.alpha * rssi + (1 - self.alpha) * self.value
        return self.value
