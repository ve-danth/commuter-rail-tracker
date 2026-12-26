from monitor import parse_line_statuses, check_alert_triggers

def test_parse_valid_data():
    sample = [{"name": "Elizabeth Line", "lineStatuses": [{"statusSeverityDescription": "Good Service"}]}]
    result = parse_line_statuses(sample)
    assert len(result) == 1
    assert result[0]["IsDisrupted"] is False

def test_parse_empty_or_malformed_data():
    assert parse_line_statuses(None) == []
    assert parse_line_statuses([]) == []

def test_alert_triggers_on_delay():
    rows = [
        {"Line": "Elizabeth Line", "Status": "Severe Delays", "IsDisrupted": True, "Details": "Signal failure"},
        {"Line": "District Line", "Status": "Good Service", "IsDisrupted": False, "Details": "OK"},
    ]
    alerts = check_alert_triggers(rows, watched_lines=["Elizabeth Line", "District Line"])
    assert len(alerts) == 1
    assert "Elizabeth Line" in alerts[0]
