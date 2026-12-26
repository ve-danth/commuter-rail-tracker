import streamlit as st
import requests
from datetime import datetime
from monitor import HOST, FALLBACK_DATA, parse_line_statuses, check_alert_triggers, send_webhook_alert

st.set_page_config(page_title="Essex-London Commuter Tracker", page_icon="🚆", layout="wide")

st.title("🚆 Essex & East London Commuter Line Tracker")
st.markdown("Real-time disruption monitor, automated alert engine, and fault-tolerant API dashboard.")

COMMUTER_LINES = {
    "elizabeth": "Elizabeth Line",
    "district": "District Line",
    "jubilee": "Jubilee Line",
    "dlr": "DLR",
    "central": "Central Line",
}

@st.cache_data(ttl=120)
def fetch_live_tfl(line_ids: list):
    joined_ids = ",".join(line_ids)
    url = f"https://{HOST}/Line/{joined_ids}/Status"
    try:
        res = requests.get(url, timeout=8)
        res.raise_for_status()
        return res.json(), False
    except requests.RequestException:
        return FALLBACK_DATA, True

# Sidebar Controls
st.sidebar.header("1. Route & Alert Rules")
selected_keys = st.sidebar.multiselect(
    "Lines to Monitor:",
    options=list(COMMUTER_LINES.keys()),
    default=list(COMMUTER_LINES.keys()),
    format_func=lambda x: COMMUTER_LINES[x]
)

watched_names = [COMMUTER_LINES[k] for k in selected_keys]
webhook_url = st.sidebar.text_input("Optional Discord/Slack Webhook URL:", placeholder="https://discord.com...")

st.sidebar.divider()
st.sidebar.header("2. Edge-Case Simulator")
sim_mode = st.sidebar.radio(
    "Data Source Mode:",
    ["Live TfL API", "Simulate Severe Delay", "Simulate API Downtime"]
)

if st.sidebar.button("🔄 Refresh Feed"):
    st.cache_data.clear()

# Fetch or Simulate Data
is_fallback = False
if sim_mode == "Live TfL API":
    raw_data, is_fallback = fetch_live_tfl(selected_keys) if selected_keys else ([], False)
elif sim_mode == "Simulate Severe Delay":
    raw_data = [
        {"name": "Elizabeth Line", "lineStatuses": [{"statusSeverityDescription": "Severe Delays", "reason": "Signal failure at Shenfield affecting trains towards Liverpool Street."}]},
        {"name": "District Line", "lineStatuses": [{"statusSeverityDescription": "Good Service"}]},
        {"name": "Jubilee Line", "lineStatuses": [{"statusSeverityDescription": "Minor Delays", "reason": "Train cancellations at West Ham."}]},
    ]
else:
    raw_data = FALLBACK_DATA
    is_fallback = True

if is_fallback:
    st.error("⚠️ **API Connection Warning:** Live TfL feed is unreachable. Gracefully degraded to cached fallback mode.")

rows = parse_line_statuses(raw_data)
alerts = check_alert_triggers(rows, watched_names)

# Alert Banner
if alerts:
    for alert in alerts:
        st.error(alert)
        if webhook_url and st.button(f"Send Push Alert for {alert[:25]}..."):
            sent = send_webhook_alert(webhook_url, alert)
            if sent:
                st.toast("✅ Webhook alert sent!")
            else:
                st.warning("Could not deliver webhook. Check URL.")

# Top KPI Cards
disrupted_count = sum(1 for r in rows if r["IsDisrupted"])
col1, col2, col3 = st.columns(3)
col1.metric("Lines Monitored", len(rows))
col2.metric("Good Service", len(rows) - disrupted_count)
col3.metric("Active Disruptions", disrupted_count, delta_color="inverse")

st.divider()

# Line Status Cards
for item in rows:
    if item["Status"] == "Good Service":
        st.success(f"**{item['Line']}** — ✅ {item['Status']}")
    elif "Unavailable" in item["Status"]:
        st.info(f"**{item['Line']}** — 🔌 {item['Status']}\n\n{item['Details']}")
    else:
        st.warning(f"**{item['Line']}** — ⚠️ **{item['Status']}**\n\n{item['Details']}")
