# dashboard.py
import os
import streamlit as st
import pandas as pd
import plotly.express as px
import streamlit.components.v1 as components
from datetime import datetime

st.set_page_config(page_title="Smart Waste Route Dashboard", layout="wide")
st.title("🚛 Smart Waste Route Optimization — Dashboard")

REPORTS_DIR = "reports"

# --- helper functions ---
def get_html_maps():
    if not os.path.exists(REPORTS_DIR):
        return []
    files = sorted([f for f in os.listdir(REPORTS_DIR) if f.endswith(".html")])
    return files

def read_html_map(filename):
    path = os.path.join(REPORTS_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def read_csv(filename):
    path = os.path.join(REPORTS_DIR, filename)
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)

def safe_number(x):
    try:
        return float(x)
    except:
        return 0.0

# --- Sidebar controls ---
st.sidebar.header("Controls")
maps = get_html_maps()
if maps:
    selected_map = st.sidebar.selectbox("Select route map (latest by default)", maps, index=len(maps)-1)
else:
    selected_map = None
st.sidebar.write(" ")
if st.sidebar.button("Refresh files"):
    st.experimental_rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("*Trigger actions*")
if st.sidebar.button("Trigger Re-optimize (run dynamic solver)"):
    # Run the dynamic solver script and wait (blocking) — ensure python path is correct
    import subprocess, sys
    cmd = [sys.executable, "backend/dynamic_cvrp.py"]
    try:
        st.sidebar.info("Running dynamic_cvrp.py — this may take a few seconds...")
        proc = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
        st.sidebar.success("Re-optimize finished.")
        st.sidebar.text(proc.stdout[-2000:])
    except subprocess.CalledProcessError as e:
        st.sidebar.error("Error running solver. See logs.")
        st.sidebar.text(e.stderr[:1000])
    except Exception as e:
        st.sidebar.error(f"Failed: {e}")

st.sidebar.markdown("---")
st.sidebar.info("Upload CSV of bins (lat,lon,name,demand_kg) to test custom data")
uploaded = st.sidebar.file_uploader("Upload bins CSV", type=["csv"])

# --- Main layout ---
map_col, info_col = st.columns((2,1))

with map_col:
    st.subheader("Map: Optimized Routes")
    if selected_map:
        html = read_html_map(selected_map)
        if html:
            components.html(html, height=700, scrolling=True)
        else:
            st.warning("Selected map file not found.")
    else:
        st.info("No maps found yet. Run the solver to create report HTML maps.")

with info_col:
    st.subheader("Route Summary / KPIs")

    # show latest route summary if available
    summary = read_csv("route_summary.csv")
    if summary is None:
        st.warning("route_summary.csv not found in reports/. If missing, the solver must save it.")
    else:
        # high-level KPIs
        total_distance = summary['distance_km'].sum()
        avg_util = summary['utilization_percent'].mean()
        total_load = summary['load_kg'].sum()
        vehicles_used = summary['vehicle_id'].nunique()

        st.metric("Vehicles used", vehicles_used)
        st.metric("Total distance (km)", f"{total_distance:.2f}")
        st.metric("Total load (kg)", f"{int(total_load)}")
        st.metric("Average utilization", f"{avg_util:.1f}%")

        st.markdown("*Per-vehicle stats*")
        st.dataframe(summary.style.format({"distance_km":"{:.2f}","utilization_percent":"{:.1f}"}), height=240)

        # bar chart distance per vehicle
        fig = px.bar(summary, x="vehicle_id", y="distance_km", text="distance_km",
                     labels={"vehicle_id":"Vehicle","distance_km":"Distance (km)"},
                     title="Distance per Vehicle")
        st.plotly_chart(fig, use_container_width=True)

    # show recent route segments if available (for debugging)
    st.markdown("---")
    st.subheader("Route segments (latest)")
    segments = read_csv("cvrp_route_segments.csv")
    if segments is None:
        st.info("No cvrp_route_segments.csv found")
    else:
        st.dataframe(segments.head(10), height=220)

# --- Bottom: realtime bin status and history ---
st.markdown("---")
st.header("Realtime / Simulation Logs")

realtime = read_csv("realtime_bin_status.csv")
if realtime is None:
    st.info("No realtime_bin_status.csv found (run realtime_monitor.py or dynamic simulation).")
else:
    st.write("Recent bin fill logs")
    st.dataframe(realtime.tail(20))

    # time series: fill percent per bin
    if 'timestamp' in realtime.columns:
        try:
            realtime['timestamp'] = pd.to_datetime(realtime['timestamp'])
            last_24h = realtime  # small dataset anyway
            fig2 = px.line(last_24h, x='timestamp', y='fill_percent', color='bin_name',
                           title="Bin Fill % over time")
            st.plotly_chart(fig2, use_container_width=True)
        except Exception as e:
            st.write("Could not parse timestamps:", e)

# --- handle uploaded CSV to create a quick test file for solver ---
if uploaded:
    st.success("CSV uploaded. Saving to reports/custom_bins.csv")
    dfu = pd.read_csv(uploaded)
    os.makedirs(REPORTS_DIR, exist_ok=True)
    dfu.to_csv(os.path.join(REPORTS_DIR, "custom_bins.csv"), index=False)
    st.info("Saved as reports/custom_bins.csv — modify your solver to read this if needed.")