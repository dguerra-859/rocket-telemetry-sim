# Rocket Telemetry Simulator

A local rocket telemetry simulator that uses UDP transmission, an SQLite parser, and a real-time plot.

## Requirements

- Python 3
- `matplotlib`

Install the graphical dependency if needed:

```powershell
python -m pip install matplotlib
```

## Start

Open three terminals in the project directory.

Terminal 1 starts the UDP parser:

```powershell
python ground_station/parser.py
```

Terminal 2 starts the flight simulator:

```powershell
python simulator/flight_sim.py
```

Terminal 3 starts the live ground station:

```powershell
python ground_station/live_plot.py
```

The simulator sends packets to `127.0.0.1:5005`. The parser validates each packet and stores it in `ground_station/telemetry.db`. The live ground station reads the newest samples from the database.

## Packet format

Telemetry packets use little-endian binary data:

```text
sync word (uint16)
timestamp in milliseconds (uint32)
altitude in meters (float32)
velocity in meters per second (float32)
acceleration in G (float32)
flight state (uint8)
padding (uint32)
XOR checksum (uint8)
```

Flight states:

- `0`: IDLE
- `1`: BOOST
- `2`: COAST
- `3`: APOGEE
- `4`: DESCENT

## Tests

Run all parser tests with:

```powershell
python -m unittest discover -s test -p "test*.py"
```