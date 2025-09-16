import os
import pandas as pd
import matplotlib.pyplot as plt

# Read the route summary
df = pd.read_csv("reports/route_summary.csv")

# --- Calculate missing columns ---
df["fuel_litres"] = df["distance_km"] / 2.5
df["co2_kg"] = df["fuel_litres"] * 2.68

# Ensure reports folder exists
os.makedirs("reports/graphs", exist_ok=True)

# --- Distance per vehicle ---
df.groupby("vehicle_id")["distance_km"].sum().plot(
    kind="bar", color="blue", title="Total Distance per Vehicle (km)"
)
plt.ylabel("Distance (km)")
plt.xlabel("Vehicle ID 🚛")
plt.savefig("reports/graphs/project_distance.png")
plt.close()

# --- Fuel per vehicle ---
df.groupby("vehicle_id")["fuel_litres"].sum().plot(
    kind="bar", color="green", title="Fuel Consumption per Vehicle"
)
plt.ylabel("Fuel (litres)")
plt.xlabel("Vehicle ID 🚛")
plt.savefig("reports/graphs/project_fuel.png")
plt.close()

# --- CO2 emissions per vehicle ---
df.groupby("vehicle_id")["co2_kg"].sum().plot(
    kind="bar", color="red", title="CO₂ Emissions per Vehicle"
)
plt.ylabel("CO₂ (kg)")
plt.xlabel("Vehicle ID 🚛")
plt.savefig("reports/graphs/project_co2.png")
plt.close()

print("✅ Graphs saved in reports/graphs/")
