from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_screener_min_roe():
    response = client.get(
        "/api/v1/screener",
        params={"min_roe": 15},
    )

    assert response.status_code == 200

    data = response.json()

    assert "count" in data
    assert "filters" in data
    assert "companies" in data

    assert data["filters"]["min_roe"] == 15

    for company in data["companies"]:
        assert company["return_on_equity_pct"] >= 15


def test_screener_invalid_negative_parameter():
    response = client.get(
        "/api/v1/screener",
        params={"min_roe": -1},
    )

    assert response.status_code == 400


def test_screener_invalid_min_roe():
    response = client.get(
        "/api/v1/screener",
        params={"min_roe": 101},
    )

    assert response.status_code == 400


def test_screener_sector_filter():
    response = client.get(
        "/api/v1/screener",
        params={"sector": "IT"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["filters"]["sector"] == "IT"

    for company in data["companies"]:
        assert company["broad_sector"].lower() == "it"
