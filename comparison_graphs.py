import os
import pandas as pd
import matplotlib.pyplot as plt

# === Paths ===
CSV_PATH = "reports/route_summary.csv"
OUT_DIR = "reports/graphs"
os.makedirs(OUT_DIR, exist_ok=True)

# === 1. Load Project Results ===
df = pd.read_csv(CSV_PATH)

# Aggregate per project (total distance, avg latency simulated, etc.)
project_distance = df["distance_km"].sum()
project_load = df["load_kg"].sum()
project_util = df["utilization_percent"].mean()

# ⚠️ Since your CSV doesn’t have fuel/CO2 directly, approximate from distance
FUEL_EFFICIENCY_KM_PER_L = 2.5
CO2_PER_LITRE = 2.68
project_fuel = project_distance / FUEL_EFFICIENCY_KM_PER_L
project_co2 = project_fuel * CO2_PER_LITRE

# Latency is not in CSV → Assume approx proportional to distance (for demo)
project_latency = project_distance * 2  # arbitrary scaling for comparison

# === 2. Base Paper Values (MANUAL INPUT) ===
# Replace these with values you extract from IEEE/journal papers
base_distance = 52.0   # in km
base_fuel = 20.0       # in litres
base_co2 = 54.0        # in kg
base_latency = 120.0   # in minutes

# === 3. Comparison Data ===
metrics = ["Distance (km)", "Fuel (L)", "CO₂ (kg)", "Latency (min)"]

base_values = [base_distance, base_fuel, base_co2, base_latency]
project_values = [project_distance, project_fuel, project_co2, project_latency]

# === 4. Plot Comparison Graphs ===
for i, metric in enumerate(metrics):
    plt.figure(figsize=(6,4))
    plt.bar(["Base Paper", "Our Project"], [base_values[i], project_values[i]],
            color=["gray", "blue"], alpha=0.8)
    plt.title(f"Comparison of {metric}")
    plt.ylabel(metric)
    plt.grid(axis="y", linestyle="--", alpha=0.7)
    plt.tight_layout()
    
    # Save graph
    save_path = os.path.join(OUT_DIR, f"compare_{metric.replace(' ','_')}.png")
    plt.savefig(save_path)
    print(f"✅ Saved: {save_path}")

print("\nAll comparison graphs generated in reports/graphs/")
