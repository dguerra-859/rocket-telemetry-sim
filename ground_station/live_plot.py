import sqlite3
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "telemetry.db"
MAX_POINTS = 300        # Number of samples retained in the scrolling window
REFRESH_MS = 100        # Plot refresh interval (100 ms = 10 FPS)

# Circular in-memory buffers
timestamps = deque(maxlen=MAX_POINTS)
altitudes = deque(maxlen=MAX_POINTS)
velocities = deque(maxlen=MAX_POINTS)
accels = deque(maxlen=MAX_POINTS)

# Track the last database ID to avoid reloading all previous samples
last_id = 0

def fetch_new_data():
    global last_id
    try:
        # A short timeout avoids blocking while parser.py is writing
        conn = sqlite3.connect(DB_PATH, timeout=1)
        cursor = conn.execute(
            """
            SELECT id, timestamp_ms, altitude_m, velocity_ms, accel_g, state
            FROM telemetry
            WHERE id > ?
            ORDER BY id ASC
            """,
            (last_id,),
        )
        rows = cursor.fetchall()
        conn.close()
    except sqlite3.OperationalError:
        return None  # The database may not exist yet

    latest_state = None
    for row_id, ts_ms, alt, vel, acc, state in rows:
        last_id = row_id
        # Clear the plot when the simulator starts a new launch and time resets
        if timestamps and (ts_ms / 1000.0) < timestamps[-1]:
            timestamps.clear()
            altitudes.clear()
            velocities.clear()
            accels.clear()

        timestamps.append(ts_ms / 1000.0)
        altitudes.append(alt)
        velocities.append(vel)
        accels.append(acc)
        latest_state = state

    return latest_state

# Set up the window with three stacked subplots
plt.style.use("dark_background")
fig, (ax_alt, ax_vel, ax_acc) = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
fig.canvas.manager.set_window_title("Rocket Telemetry - Live Ground Station")

line_alt, = ax_alt.plot([], [], color="#00e5ff", linewidth=1.8, label="Altitude (m)")
line_vel, = ax_vel.plot([], [], color="#76ff03", linewidth=1.8, label="Velocity (m/s)")
line_acc, = ax_acc.plot([], [], color="#ff6e40", linewidth=1.8, label="Acceleration (G)")

ax_alt.set_ylabel("Altitude [m]")
ax_vel.set_ylabel("Velocity [m/s]")
ax_acc.set_ylabel("Acceleration [G]")
ax_acc.set_xlabel("Mission time [s]")

for ax in (ax_alt, ax_vel, ax_acc):
    ax.grid(True, linestyle="--", alpha=0.25)
    ax.legend(loc="upper right")

title_text = fig.suptitle("Waiting for telemetry...", fontsize=12, fontweight="bold")

def update(frame):
    state = fetch_new_data()
    if not timestamps:
        return line_alt, line_vel, line_acc

    t = list(timestamps)
    line_alt.set_data(t, list(altitudes))
    line_vel.set_data(t, list(velocities))
    line_acc.set_data(t, list(accels))

    # Automatically update axis limits
    for ax in (ax_alt, ax_vel, ax_acc):
        ax.relim()
        ax.autoscale_view()

    if state is not None:
        state_names = {
            0: "IDLE",
            1: "BOOST",
            2: "COAST",
            3: "APOGEE",
            4: "DESCENT",
        }
        title_text.set_text(
            f"State: {state_names.get(state, f'UNKNOWN ({state})')}  |  t = {t[-1]:.2f} s  |  "
            f"Alt: {altitudes[-1]:.1f} m  |  Vel: {velocities[-1]:.1f} m/s  |  Acc: {accels[-1]:.2f} G"
        )

    return line_alt, line_vel, line_acc

if __name__ == "__main__":
    ani = animation.FuncAnimation(fig, update, interval=REFRESH_MS, cache_frame_data=False)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.show()