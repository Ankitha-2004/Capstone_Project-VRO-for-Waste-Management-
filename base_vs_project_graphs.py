import pandas as pd
import matplotlib.pyplot as plt
import os

# Make folder for saving graphs
os.makedirs("reports/graphs", exist_ok=True)

# Data (replace these with real numbers from IEEE papers + your project)
data = {
    "Method": ["Base Paper (Fixed)", "Base Paper (Greedy)", "Our Project (CVRP)"],
    "Distance_km": [38.0, 30.5, 22.7],
    "Fuel_L": [15.2, 12.1, 9.3],
    "Latency_min": [65, 55, 42]
}
df = pd.DataFrame(data)

# Distance Graph
plt.figure(figsize=(6,4))
plt.bar(df["Method"], df["Distance_km"], color=["red","orange","green"])
plt.title("🚛 Travel Distance Comparison")
plt.ylabel("Distance (km)")
plt.savefig("reports/graphs/distance_comparison.png")
plt.close()

# Fuel Graph
plt.figure(figsize=(6,4))
plt.bar(df["Method"], df["Fuel_L"], color=["red","orange","green"])
plt.title("⛽ Fuel Consumption Comparison")
plt.ylabel("Fuel (Litres)")
plt.savefig("reports/graphs/fuel_comparison.png")
plt.close()

# Latency Graph
plt.figure(figsize=(6,4))
plt.bar(df["Method"], df["Latency_min"], color=["red","orange","green"])
plt.title("⏱ Latency Comparison")
plt.ylabel("Latency (Minutes)")
plt.savefig("reports/graphs/latency_comparison.png")
plt.close()

print("✅ Graphs saved inside reports/graphs/")
