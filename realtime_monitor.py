import time
import random
import pandas as pd
from datetime import datetime

# -----------------------------
# SIMULATION CONFIG
# -----------------------------
BINS = [
    {"name": "Goraguntepalya", "lat": 13.0280, "lon": 77.5439, "capacity": 200},
    {"name": "HMT Layout", "lat": 13.0223, "lon": 77.5515, "capacity": 180},
    {"name": "ISKCON Temple", "lat": 13.0095, "lon": 77.5510, "capacity": 150},
    {"name": "Yeswanthpur Railway Station", "lat": 13.0180, "lon": 77.5500, "capacity": 120},
    {"name": "Mahalakshmi Layout", "lat": 13.0158, "lon": 77.5450, "capacity": 160},
]

FILL_RATE = (5, 15)   # bins fill between 5–15 kg per time unit
THRESHOLD = 0.8       # 80% full → needs collection
LOG_FILE = "reports/realtime_bin_status.csv"

# -----------------------------
# SIMULATE BIN FILLING
# -----------------------------
def simulate_bin_filling(cycles=10, interval=2):
    """
    Simulates bins filling over time and logs when threshold is exceeded.
    cycles   = how many iterations to run
    interval = seconds between updates
    """
    records = []
    for cycle in range(cycles):
        print(f"\n⏱ Cycle {cycle+1}/{cycles} - {datetime.now().strftime('%H:%M:%S')}")
        for bin in BINS:
            increase = random.randint(*FILL_RATE)
            bin["current"] = bin.get("current", 0) + increase
            bin["fill_percent"] = bin["current"] / bin["capacity"]

            status = "OK"
            if bin["fill_percent"] >= THRESHOLD:
                status = "NEEDS COLLECTION"

            print(f" {bin['name']}: {bin['current']}kg ({bin['fill_percent']*100:.1f}%) -> {status}")

            records.append({
                "timestamp": datetime.now(),
                "bin_name": bin["name"],
                "current_kg": bin["current"],
                "capacity": bin["capacity"],
                "fill_percent": round(bin["fill_percent"]*100, 1),
                "status": status
            })

        time.sleep(interval)

    pd.DataFrame(records).to_csv(LOG_FILE, index=False)
    print(f"\n✅ Realtime log saved to {LOG_FILE}")


if __name__ == "__main__":
    simulate_bin_filling(cycles=12, interval=1)
