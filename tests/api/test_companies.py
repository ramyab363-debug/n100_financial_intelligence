from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_get_all_companies():
    response = client.get("/api/v1/companies")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 92
    assert len(data["companies"]) == 92


def test_get_tcs_profile():
    response = client.get("/api/v1/companies/TCS")

    assert response.status_code == 200

    data = response.json()

    assert "company" in data
    assert "latest_kpis" in data
    assert "latest_profit_and_loss" in data
    assert "latest_balance_sheet" in data
    assert "latest_cashflow" in data

    assert data["company"]["id"].upper() == "TCS"


def test_invalid_company_returns_404():
    response = client.get("/api/v1/companies/INVALID")

    assert response.status_code == 404


def test_get_company_pl():
    response = client.get("/api/v1/companies/TCS/pl")

    assert response.status_code == 200

    data = response.json()

    assert data["ticker"] == "TCS"
    assert "count" in data
    assert "history" in data
    assert isinstance(data["history"], list)


def test_get_company_balance_sheet():
    response = client.get("/api/v1/companies/TCS/bs")

    assert response.status_code == 200

    data = response.json()

    assert data["ticker"] == "TCS"
    assert "count" in data
    assert "history" in data
    assert isinstance(data["history"], list)


def test_get_company_cashflow():
    response = client.get("/api/v1/companies/TCS/cashflow")

    assert response.status_code == 200

    data = response.json()

    assert data["ticker"] == "TCS"
    assert "count" in data
    assert "history" in data
    assert isinstance(data["history"], list)


def test_get_company_ratios():
    response = client.get("/api/v1/companies/TCS/ratios")

    assert response.status_code == 200

    data = response.json()

    assert data["ticker"] == "TCS"
    assert "count" in data
    assert "history" in data
    assert isinstance(data["history"], list)


def test_get_company_peers():
    response = client.get("/api/v1/companies/TCS/peers/compare")

    assert response.status_code == 200

    data = response.json()

    assert data["ticker"] == "TCS"
    assert "peer_group" in data
    assert "year" in data
    assert "axes" in data
    assert "company" in data
    assert "peer_group_average" in data
    assert "benchmark" in data


def test_invalid_company_pl_returns_404():
    response = client.get("/api/v1/companies/INVALID/pl")

    assert response.status_code == 404


def test_invalid_company_balance_sheet_returns_404():
    response = client.get("/api/v1/companies/INVALID/bs")

    assert response.status_code == 404


def test_invalid_company_cashflow_returns_404():
    response = client.get("/api/v1/companies/INVALID/cashflow")

    assert response.status_code == 404


def test_invalid_company_ratios_returns_404():
    response = client.get("/api/v1/companies/INVALID/ratios")

    assert response.status_code == 404


def test_invalid_company_peers_returns_404():
    response = client.get("/api/v1/companies/INVALID/peers/compare")

    assert response.status_code == 404
