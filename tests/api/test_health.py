from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"

    expected_tables = [
        "companies",
        "profitandloss",
        "balancesheet",
        "cashflow",
        "financial_ratios",
        "market_cap",
        "peer_groups",
        "peer_percentiles",
        "sectors",
        "documents",
    ]

    assert "db_row_counts" in data

    for table in expected_tables:
        assert table in data["db_row_counts"]

    assert "uptime_seconds" in data
    assert "version" in data
