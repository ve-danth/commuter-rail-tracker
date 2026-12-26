import streamlit as st
import requests
from datetime import datetime
from monitor import HOST, FALLBACK_DATA, parse_line_statuses, check_alert_triggers, send_webhook_alert

st.set_page_config(
    page_title="Essex–London Rail Pulse",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern transit cards and sleek dark-mode styling
st.markdown("""
<style>
    /* Clean metric cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #161b26, #1e2536);
        border: 1px solid #2d3748;
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.25);
    }
    /* Custom transit line status cards */
    .rail-card {
        background: #161b26;
        border-radius: 12px;
        padding: 18px 22px;
        margin-bottom: 14px;
        border: 1px solid #2a3245;
        border-left-width: 6px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    }
    .rail-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #f8fafc;
        margin-bottom: 4px;
    }
    .rail-sub {
        font-size: 0.9rem;
        color: #94a3b8;
    }
    .badge-good {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid #10b981;
        padding: 5px 14px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.85rem;
        white-space: nowrap;
    }
    .badge-delay {
        background-color: rgba(245, 158, 11, 0.15);
        color: #fbbf24;
        border: 1px solid #f59e0b;
        padding: 5px 14px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.85rem;
        white-space: nowrap;
    }
    .badge-offline {
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid #ef4444;
        padding: 5px 14px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.85rem;
        white-space: nowrap;
    }
</style>
""", unsafe_allow_html=True)

# Official TfL Line Brand Colors & Route Descriptions
LINE_META = {
    "elizabeth": {"name": "Elizabeth line", "color": "#6950a1", "route": "Shenfield ↔ Stratford ↔ Liverpool Street ↔ Heathrow"},
    "district": {"name": "District", "color": "#00782a", "route": "Upminster ↔ Barking ↔ West Ham ↔ Central London"},
    "jubilee": {"name": "Jubilee", "color": "#a0a5a9", "route": "Stratford ↔ West Ham ↔ Canary Wharf ↔ Waterloo"},
    "dlr": {"name": "DLR", "color": "#00a4a7", "route": "Stratford ↔ Limehouse ↔ Canary Wharf ↔ Bank"},
    "central": {"name": "Central", "color": "#e32017", "route": "Stratford ↔ Liverpool Street ↔ Oxford Circus"},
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

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## 🎛️ Control Panel")
    selected_keys = st.multiselect(
        "Active Commuter Routes:",
        options=list(LINE_META.keys()),
        default=list(LINE_META.keys()),
        format_func=lambda k: LINE_META[k]["name"]
    )
    
    st.divider()
    st.markdown("### 🔔 Push Alert Setup")
    alert_channel = st.radio("Notification Method:", ["Email Alert", "Discord / Slack Webhook"])
    
    if alert_channel == "Email Alert":
        user_email = st.text_input("Commuter Email:", placeholder="you@example.com")
        webhook_url = ""
    else:
        webhook_url = st.text_input("Webhook URL:", placeholder="https://discord.com...")
        user_email = ""

    st.divider()
    st.markdown("### 🧪 Resilience Testing")
    sim_mode = st.radio(
        "Feed Source:",
        ["Live TfL API", "Simulate Severe Delay", "Simulate API Downtime"]
    )
    
    if st.button("🔄 Force Refresh Feed", use_container_width=True):
        st.cache_data.clear()

# --- HEADER ---
st.markdown("# 🚆 Essex–London Commuter Rail Pulse")
st.caption(f"Live interchange telemetry for Southend, Shenfield & East London corridors • Last sync: {datetime.now().strftime('%H:%M:%S')} GMT")

# --- DATA FETCHING ---
is_fallback = False
if sim_mode == "Live TfL API":
    raw_data, is_fallback = fetch_live_tfl(selected_keys) if selected_keys else ([], False)
elif sim_mode == "Simulate Severe Delay":
    raw_data = [
        {"name": "Elizabeth line", "lineStatuses": [{"statusSeverityDescription": "Severe Delays", "reason": "Signal failure at Shenfield affecting services towards Liverpool Street."}]},
        {"name": "District", "lineStatuses": [{"statusSeverityDescription": "Good Service"}]},
        {"name": "Jubilee", "lineStatuses": [{"statusSeverityDescription": "Minor Delays", "reason": "Train cancellations at West Ham."}]},
        {"name": "DLR", "lineStatuses": [{"statusSeverityDescription": "Good Service"}]},
        {"name": "Central", "lineStatuses": [{"statusSeverityDescription": "Good Service"}]},
    ]
else:
    raw_data = FALLBACK_DATA
    is_fallback = True

if is_fallback:
    st.error("⚠️ **Upstream Feed Offline:** TfL Unified API unreachable. Gracefully degraded to cached fallback mode.")

watched_names = [LINE_META[k]["name"] for k in selected_keys]
rows = parse_line_statuses(raw_data)
alerts = check_alert_triggers(rows, watched_names)

# --- TOP KPI SUMMARY ---
disrupted_count = sum(1 for r in rows if r["IsDisrupted"])
good_count = len(rows) - disrupted_count
health_score = f"{round((good_count / len(rows)) * 100)}%" if rows else "N/A"

k1, k2, k3, k4 = st.columns(4)
k1.metric("Monitored Lines", len(rows))
k2.metric("Normal Service", good_count)
k3.metric("Active Disruptions", disrupted_count, delta="Action Needed" if disrupted_count else "All Clear", delta_color="inverse")
k4.metric("Corridor Health", health_score)

st.markdown("<br>", unsafe_allow_html=True)

# --- TABS FOR CLEAN NAVIGATION ---
tab_board, tab_alerts, tab_arch = st.tabs(["📡 Live Departure & Line Board", "🚨 Alert Center", "⚙️ System Architecture"])

with tab_board:
    if not rows:
        st.info("Select at least one route in the sidebar to view live status.")
    else:
        # Map line names back to official colors and routes
        meta_by_name = {v["name"].lower(): v for v in LINE_META.values()}
        
        for item in rows:
            lookup = meta_by_name.get(item["Line"].lower(), {"color": "#64748b", "route": "Essex ↔ London Corridor"})
            border_color = lookup["color"]
            route_desc = lookup["route"]
            
            if item["Status"] == "Good Service":
                badge_html = '<span class="badge-good">● GOOD SERVICE</span>'
                detail_text = route_desc
            elif "Unavailable" in item["Status"]:
                badge_html = '<span class="badge-offline">● API OFFLINE</span>'
                detail_text = item["Details"]
            else:
                badge_html = f'<span class="badge-delay">▲ {item["Status"].upper()}</span>'
                detail_text = f"<strong>Reason:</strong> {item['Details']}"
                
            st.markdown(f"""
            <div class="rail-card" style="border-left-color: {border_color};">
                <div>
                    <div class="rail-title">{item['Line']}</div>
                    <div class="rail-sub">{detail_text}</div>
                </div>
                <div>{badge_html}</div>
            </div>
            """, unsafe_allow_html=True)

with tab_alerts:
    st.subheader("Automated Disruption Notifications")
    if not alerts:
        st.success("✅ No active disruptions on your watched lines. No alerts triggered.")
    else:
        for idx, alert in enumerate(alerts):
            st.warning(alert)
            if user_email:
                if st.button(f"📧 Queue Email Alert to {user_email}", key=f"email_{idx}"):
                    st.toast(f"✅ Alert queued for {user_email}!")
                    st.info(f"Simulated email dispatch to **{user_email}**: `{alert}`")
            elif webhook_url:
                if st.button(f"🚀 Send Webhook Push", key=f"hook_{idx}"):
                    if send_webhook_alert(webhook_url, alert):
                        st.toast("✅ Webhook delivered!")
                    else:
                        st.error("Failed to reach webhook URL.")
            else:
                st.caption("💡 Enter an email address or Discord webhook in the sidebar to dispatch live notifications.")

with tab_arch:
    st.subheader("Fault-Tolerant Engineering Overview")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        * **Caching Layer:** `@st.cache_data(ttl=120)` caches upstream JSON responses for 120 seconds to prevent rate-limiting.
        * **Graceful Degradation:** Network timeouts (`timeout=8`) automatically trigger `FALLBACK_DATA` rather than crashing the UI.
        """)
    with c2:
        st.markdown("""
        * **Separation of Concerns:** UI rendering (`app.py`), data sanitization (`monitor.py`), and unit tests (`test_monitor.py`) are isolated.
        * **Automated QA:** Verified with `pytest` against malformed JSON and null payloads.
        """)
