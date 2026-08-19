from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_get_all_sectors():
    response = client.get("/api/v1/sectors")

    assert response.status_code == 200

    data = response.json()

    assert "count" in data
    assert "sectors" in data

    assert data["count"] == 10
    assert len(data["sectors"]) == 10

    for sector in data["sectors"]:
        assert "sector" in sector
        assert "company_count" in sector
        assert "median_roe" in sector
        assert "median_de" in sector


def test_get_it_sector_companies():
    response = client.get("/api/v1/sectors/Information%20Technology/companies")

    assert response.status_code == 200

    data = response.json()

    assert data["sector"].lower() == "information technology"
    assert "companies" in data
    assert "count" in data

    for company in data["companies"]:
        assert company["broad_sector"].lower() == "information technology"


def test_invalid_sector_returns_404():
    response = client.get("/api/v1/sectors/INVALID_SECTOR/companies")

    assert response.status_code == 404
