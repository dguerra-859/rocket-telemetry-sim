import struct
import tempfile
import unittest
from pathlib import Path

from ground_station.parser import (
    PACKET_FMT,
    SYNC_WORD,
    compute_checksum,
    init_database,
    parse_packet,
)


class ParserTests(unittest.TestCase):
    def make_packet(self):
        payload = struct.pack(PACKET_FMT, SYNC_WORD, 1250, 42.5, 10.25, 3.5, 1, 0)
        return payload + struct.pack("<B", compute_checksum(payload))

    def test_valid_packet_is_decoded(self):
        parsed = parse_packet(self.make_packet())
        self.assertEqual(
            parsed,
            (1250, 42.5, 10.25, 3.5, 1),
        )

    def test_checksum_rejects_corrupt_packet(self):
        packet = bytearray(self.make_packet())
        packet[-1] ^= 0xFF
        self.assertIsNone(parse_packet(bytes(packet)))

    def test_sync_word_rejects_unknown_packet(self):
        payload = struct.pack(PACKET_FMT, 0x0000, 1250, 42.5, 10.25, 3.5, 1, 0)
        packet = payload + struct.pack("<B", compute_checksum(payload))
        self.assertIsNone(parse_packet(packet))

    def test_database_is_initialized(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "telemetry.db"
            init_database(db_path)
            self.assertTrue(db_path.exists())


if __name__ == "__main__":
    unittest.main()