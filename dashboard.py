import os
import time
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

# -------------------- CONFIG --------------------
NR_URL = os.getenv("NR_URL", "http://localhost:1880/microgrid")  # Node-RED endpoint
LOG_FILE = "microgrid_log.csv"
REFRESH_SEC = 2

COLUMNS = [
    "timestamp",
    "solar_voltage",
    "solar_current",
    "solar_power",
    "battery_voltage",
    "battery_current",
    "battery_percentage",
    "load_power",
    "status",
]

# -------------------- DATA SOURCE --------------------
def fetch_from_nodered() -> dict | None:
    try:
        r = requests.get(NR_URL, timeout=5)
        if r.status_code == 200:
            return r.json()
        else:
            st.error(f"Node-RED returned HTTP {r.status_code}")
    except Exception as e:
        st.error(f"Error fetching from Node-RED: {e}")
    return None

def enrich_payload(raw: dict) -> dict:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sv = float(raw.get("solar_voltage", 0.0))
    sc = float(raw.get("solar_current", 0.0))
    bpct = float(raw.get("battery_percentage", 0.0))
    lp = float(raw.get("load_power", 0.0))

    s_power = round(sv * sc, 2)
    b_volt = round(11.0 + 0.02 * bpct, 2)
    safe_v = b_volt if b_volt > 0.1 else 0.1
    b_curr_est = round((s_power - lp) / safe_v, 2)

    status = "OK"
    if bpct < 20:
        status = "Battery Low"
    elif sv < 16:
        status = "Solar Underperforming"
    elif lp > 250:
        status = "High Load"

    return {
        "timestamp": ts,
        "solar_voltage": round(sv, 2),
        "solar_current": round(sc, 2),
        "solar_power": s_power,
        "battery_voltage": b_volt,
        "battery_current": b_curr_est,
        "battery_percentage": round(bpct, 2),
        "load_power": round(lp, 2),
        "status": status,
    }

# -------------------- LOGGING --------------------
def ensure_log_header():
    if not os.path.exists(LOG_FILE):
        pd.DataFrame(columns=COLUMNS).to_csv(LOG_FILE, index=False)

def append_row(row: dict):
    df = pd.DataFrame([[row.get(c, None) for c in COLUMNS]], columns=COLUMNS)
    df.to_csv(LOG_FILE, mode="a", header=False, index=False)

# -------------------- STREAMLIT UI --------------------
st.set_page_config(page_title="Microgrid Monitoring", layout="wide")
st.title("⚡ Smart Microgrid Monitoring Dashboard (ESP8266 → MQTT → Node-RED → Streamlit)")

st.sidebar.header("🔍 Data Controls")
time_window = st.sidebar.selectbox(
    "Select Range", ["Last 5 min", "Last 1 hr", "Last 24 hr", "All Data"]
)
st.sidebar.caption(f"Data source: {NR_URL}")

if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "rb") as f:
        st.sidebar.download_button("📥 Download Full Data", f, file_name="microgrid_log.csv")

placeholder = st.empty()
ensure_log_header()

# -------------------- REALTIME LOOP --------------------
while True:
    raw = fetch_from_nodered()
    if not raw:
        time.sleep(REFRESH_SEC)
        continue

    row = enrich_payload(raw)
    append_row(row)

    try:
        df = pd.read_csv(LOG_FILE, parse_dates=["timestamp"], on_bad_lines="skip")
    except Exception:
        df = pd.DataFrame([row])

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    now = datetime.now()
    df_plot = df.copy()
    if time_window == "Last 5 min":
        df_plot = df[df["timestamp"] > (now - pd.Timedelta(minutes=5))]
    elif time_window == "Last 1 hr":
        df_plot = df[df["timestamp"] > (now - pd.Timedelta(hours=1))]
    elif time_window == "Last 24 hr":
        df_plot = df[df["timestamp"] > (now - pd.Timedelta(hours=24))]

    latest = row

    with placeholder.container():
        st.subheader("🌞 Generation → 🔋 Storage → 💡 Consumption")
        c1, c2, c3 = st.columns(3)
        c1.metric("☀️ Solar Power", f"{latest['solar_power']} W")
        c2.metric("🔋 Battery %", f"{latest['battery_percentage']} %")
        c3.metric("💡 Load Power", f"{latest['load_power']} W")

        st.subheader("🚨 System Status")
        if latest["status"] == "OK":
            st.success("🟢 System running normally")
        elif latest["status"] == "Battery Low":
            st.error("🔴 Battery critically low – reduce usage")
        elif latest["status"] == "Solar Underperforming":
            st.warning("🟡 Solar panel underperforming")
        elif latest["status"] == "High Load":
            st.error("🔴 High load detected")

        st.subheader("📊 Trends (Realtime)")
        if not df_plot.empty:
            st.line_chart(df_plot.set_index("timestamp")[["solar_power", "battery_percentage", "load_power"]])

        st.subheader("📜 Recent Events")
        st.dataframe(df.tail(10), use_container_width=True)

    time.sleep(REFRESH_SEC)
