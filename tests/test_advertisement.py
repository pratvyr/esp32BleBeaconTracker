import unittest
from src.advertisement import (AdvertisementError, Packet,
                               build_advertisement, parse_advertisement,
                               parse_hex)


class TestAdvertisement(unittest.TestCase):
    def test_round_trip(self):
        adv = parse_hex(build_advertisement("desk-beacon", -59, 0x004C, b"\x02\x15"))
        self.assertEqual((adv.name, adv.tx_power, adv.manufacturer_id),
                         ("desk-beacon", -59, 0x004C))
        self.assertEqual(adv.manufacturer_data, b"\x02\x15")

    def test_sample_hex(self):
        adv = parse_hex("0201060C094465736B2D626561636F6E020AC5")
        self.assertEqual((adv.name, adv.tx_power), ("Desk-beacon", -59))

    def test_truncated_rejected(self):
        with self.assertRaises(AdvertisementError):
            parse_advertisement(bytes.fromhex("05094142"))

    def test_padding_and_unknown(self):
        self.assertEqual(parse_advertisement(bytes.fromhex("0201060000")).flags, 6)
        self.assertEqual(parse_advertisement(bytes([3, 0x16, 0xAA, 0xBB])).unknown[0x16],
                         b"\xaa\xbb")

    def test_packet_validation(self):
        with self.assertRaises(AdvertisementError):
            Packet("not-a-mac", -60, "020106")
        with self.assertRaises(AdvertisementError):
            Packet("AA:BB:CC:DD:EE:01", 5, "020106")
        self.assertEqual(Packet("aa:bb:cc:dd:ee:01", -60, "020106").mac,
                         "AA:BB:CC:DD:EE:01")


if __name__ == "__main__":
    unittest.main()
