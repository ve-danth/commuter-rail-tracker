import requests

HOST = "api." + "tfl.gov.uk"

# Fallback data used when the external API is unreachable or timing out
FALLBACK_DATA = [
    {
        "name": "Elizabeth Line (Cached Fallback)",
        "lineStatuses": [{"statusSeverityDescription": "Service Unavailable (API Offline)", "reason": "Live TfL feed unreachable. Showing safe fallback state."}]
    },
    {
        "name": "District Line (Cached Fallback)",
        "lineStatuses": [{"statusSeverityDescription": "Service Unavailable (API Offline)", "reason": "Live TfL feed unreachable. Showing safe fallback state."}]
    }
]

def parse_line_statuses(raw_data: list) -> list:
    """Cleans raw TfL API JSON into standardized commuter status records."""
    if not raw_data or not isinstance(raw_data, list):
        return []
        
    cleaned = []
    for line in raw_data:
        name = line.get("name", "Unknown Line")
        statuses = line.get("lineStatuses", [])
        if not statuses:
            continue
        top_status = statuses[0]
        severity = top_status.get("statusSeverityDescription", "Unknown")
        reason = top_status.get("reason", "No active disruptions reported.")
        
        cleaned.append({
            "Line": name,
            "Status": severity,
            "IsDisrupted": severity not in ["Good Service", "Service Unavailable (API Offline)"],
            "Details": reason
        })
    return cleaned

def check_alert_triggers(cleaned_rows: list, watched_lines: list) -> list:
    """Returns a list of alert messages for watched lines experiencing delays."""
    alerts = []
    for row in cleaned_rows:
        if row["Line"] in watched_lines and row["IsDisrupted"]:
            alerts.append(f"🚨 DELAY ALERT on {row['Line']}: {row['Status']} — {row['Details']}")
    return alerts

def send_webhook_alert(webhook_url: str, message: str) -> bool:
    """Sends a JSON alert payload to a Discord or Slack webhook."""
    if not webhook_url or not webhook_url.startswith("https://"):
        return False
    try:
        res = requests.post(webhook_url, json={"content": message}, timeout=5)
        return res.status_code in [200, 204]
    except requests.RequestException:
        return False
