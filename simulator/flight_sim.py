import socket
import struct
import time
import random

UDP_IP = "127.0.0.1"
UDP_PORT = 5005
RATE_HZ = 20

# Packet format: < (little-endian), H (uint16), I (uint32), f (float32) x3, B (uint8), I (uint32 padding)
PACKET_FMT = "<HIfffBI"
SYNC_WORD = 0xAA55

def compute_checksum(data: bytes) -> int:
    chk = 0
    for b in data:
        chk ^= b
    return chk

def run_simulation():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print(f"sim started on {UDP_IP}:{UDP_PORT} ({RATE_HZ} Hz)")

    t = 0.0
    dt = 1.0 / RATE_HZ
    alt = 0.0
    vel = 0.0
    state = 0  # 0=IDLE

    while True:
        # Simplified flight state machine
        if t < 1.0:
            state = 0  # Ramp
            acc = 0.0
        elif t < 3.5:
            state = 1  # Motor boost
            acc = 45.0 - 9.81
        elif vel > 0:
            state = 2  # Coast
            acc = -9.81 - 0.02 * vel * abs(vel)
        elif alt > 0.5:
            if abs(vel) < 1.5 and state == 2:
                state = 3  # Apogee
            else:
                state = 4  # Parachute descent
            acc = -9.81 - 0.8 * vel * abs(vel)  # Parachute drag
        else:
            state = 0
            alt, vel, acc = 0.0, 0.0, 0.0
            print("Landing! Starting a new launch in 3 seconds...")
            time.sleep(3)
            t = 0.0
            continue

        vel += acc * dt
        alt = max(0.0, alt + vel * dt)

        # Add realistic sensor noise
        noisy_alt = alt + random.uniform(-0.3, 0.3)
        noisy_vel = vel + random.uniform(-0.2, 0.2)
        noisy_acc = (acc / 9.81) + random.uniform(-0.05, 0.05)

        timestamp_ms = int(t * 1000)
        payload = struct.pack(PACKET_FMT, SYNC_WORD, timestamp_ms, noisy_alt, noisy_vel, noisy_acc, state, 0)
        checksum = compute_checksum(payload)
        packet = payload + struct.pack("<B", checksum)

        sock.sendto(packet, (UDP_IP, UDP_PORT))
        t += dt
        time.sleep(dt)

if __name__ == "__main__":
    run_simulation()