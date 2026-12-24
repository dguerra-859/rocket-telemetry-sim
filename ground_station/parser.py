import socket
import struct
import sqlite3
from pathlib import Path


UDP_IP = "127.0.0.1"
UDP_PORT = 5005
SYNC_WORD = 0xAA55
PACKET_FMT = "<HIfffBI"
PACKET_SIZE = struct.calcsize(PACKET_FMT) + 1

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "telemetry.db"


def compute_checksum(data: bytes) -> int:
    checksum = 0
    for byte in data:
        checksum ^= byte
    return checksum


def parse_packet(packet: bytes):
    if len(packet) != PACKET_SIZE:
        return None

    payload = packet[:-1]
    expected_checksum = packet[-1]
    if compute_checksum(payload) != expected_checksum:
        return None

    sync_word, timestamp_ms, altitude, velocity, accel_g, state, _ = struct.unpack(
        PACKET_FMT, payload
    )
    if sync_word != SYNC_WORD:
        return None

    return timestamp_ms, altitude, velocity, accel_g, state


def init_database(db_path=DB_PATH):
    connection = sqlite3.connect(db_path)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_ms INTEGER NOT NULL,
            altitude_m REAL NOT NULL,
            velocity_ms REAL NOT NULL,
            accel_g REAL NOT NULL,
            state INTEGER NOT NULL,
            received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.commit()
    connection.close()


def store_packet(db_path, timestamp_ms, altitude, velocity, accel_g, state):
    connection = sqlite3.connect(db_path, timeout=2)
    connection.execute(
        """
        INSERT INTO telemetry
            (timestamp_ms, altitude_m, velocity_ms, accel_g, state)
        VALUES (?, ?, ?, ?, ?)
        """,
        (timestamp_ms, altitude, velocity, accel_g, state),
    )
    connection.commit()
    connection.close()


def run_parser():
    init_database()
    socket_handle = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    socket_handle.bind((UDP_IP, UDP_PORT))
    print(f"Parser listening on UDP {UDP_IP}:{UDP_PORT}")

    while True:
        packet, _ = socket_handle.recvfrom(1024)
        parsed = parse_packet(packet)
        if parsed is None:
            print("Discarded invalid UDP packet")
            continue

        timestamp_ms, altitude, velocity, accel_g, state = parsed
        store_packet(DB_PATH, timestamp_ms, altitude, velocity, accel_g, state)


if __name__ == "__main__":
    run_parser()