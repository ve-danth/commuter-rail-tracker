# 🚆 Essex & East London Commuter Line Tracker

A fault-tolerant Python web dashboard that monitors live commuter rail disruptions across key Essex-to-London interchange routes (Elizabeth Line, District, Jubilee, DLR, and Central) using the **Transport for London (TfL) Unified API**, featuring automated webhook alerting and graceful API downtime recovery.

---

## 🎯 Problem & Real-World Use Case
* **The Problem:** Commuters traveling between South Essex (Southend, Shenfield, Upminster) and Central London rely on tight multi-line connections at major hubs like West Ham, Barking, Stratford, and Liverpool Street. Signal failures or line delays can cause cascading missed connections.
* **The Solution:** Consolidates real-time line status telemetry into a single dashboard, flags active disruptions immediately, and supports configurable push alerts via Discord or Slack webhooks so commuters know about delays before leaving home.

---

## 🏗️ System Architecture & Fault-Tolerant Design
To maintain separation of concerns and testability, the codebase is decoupled into three modules:
* **`app.py` (Presentation & Caching Layer):** Built with **Streamlit**, implementing TTL response caching (`@st.cache_data(ttl=120)`) to prevent API rate-limiting and providing an interactive **Edge-Case Simulator** to test severe delays and API outages on demand.
* **`monitor.py` (Data Cleaning & Alert Engine):** Decouples JSON sanitization, disruption classification, and Discord/Slack webhook HTTP POST dispatch logic from the UI, with built-in fallback states (`FALLBACK_DATA`) when upstream APIs time out.
* **`test_monitor.py` (Automated Quality Assurance):** **Pytest** suite verifying JSON parsing resilience against `None`/malformed responses and validating alert trigger rules.

---

## 🐛 Engineering Challenges & Solutions
1. **External API Downtime & Timeouts:** Wrapped all network requests in `try/except` blocks with strict timeouts (`timeout=8`) and graceful fallback handling so the dashboard never crashes if the live TfL feed becomes unreachable.
2. **API Rate-Limiting:** Implemented 2-minute TTL caching with a manual cache-clear refresh button to keep live status accurate without spamming the upstream API on every UI interaction.
3. **Testing Rare Disruptions:** Added a sidebar **Data Source Mode** simulator (*Live TfL API*, *Simulate Severe Delay*, *Simulate API Downtime*) alongside automated `pytest` tests to verify alert banners and error recovery reliably.

---

## 🛠️ Tech Stack
* **Language:** Python 3
* **Frontend & Caching:** Streamlit
* **API & Networking:** Requests, TfL Unified API, Discord/Slack Webhooks
* **Testing:** Pytest

---

## 💻 Running Locally & Running Tests
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run automated unit tests
pytest -v

# 3. Launch the Streamlit dashboard
streamlit run app.py
