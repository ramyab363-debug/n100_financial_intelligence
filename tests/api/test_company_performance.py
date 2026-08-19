import time

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_company_profile_performance():
    tickers = [
        "TCS",
        "INFY",
        "RELIANCE",
        "HDFCBANK",
        "ITC",
    ]

    results = []

    for ticker in tickers:
        start = time.perf_counter()

        response = client.get(f"/api/v1/companies/{ticker}")

        elapsed = time.perf_counter() - start

        assert response.status_code == 200
        assert elapsed < 3

        results.append((ticker, elapsed))

    print("\nCompany Profile response times:")

    for ticker, elapsed in results:
        print(f"{ticker}: {elapsed:.3f}s")
