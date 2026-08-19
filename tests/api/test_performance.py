import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def call_screener():
    start = time.perf_counter()

    response = client.get(
        "/api/v1/screener",
        params={"min_roe": 15},
    )

    elapsed = time.perf_counter() - start

    return response.status_code, elapsed


def test_concurrent_screener_requests():
    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(
            executor.map(
                lambda _: call_screener(),
                range(10),
            )
        )

    total_time = time.perf_counter() - start

    assert all(status_code == 200 for status_code, _ in results)

    assert total_time < 10

    print(f"\nTotal time for 10 requests: {total_time:.3f}s")
    print(
        "Individual response times:",
        [round(elapsed, 3) for _, elapsed in results],
    )


def call_company_profile(ticker):
    start = time.perf_counter()

    response = client.get(f"/api/v1/companies/{ticker}")

    elapsed = time.perf_counter() - start

    return ticker, response.status_code, elapsed


def test_company_profile_performance():
    tickers = [
        "BEL",
        "HAL",
        "TCS",
        "INFY",
        "ICICIBANK",
    ]

    for ticker in tickers:
        ticker, status_code, elapsed = call_company_profile(ticker)

        assert status_code == 200
        assert elapsed < 3

        print(f"\n{ticker}: {elapsed:.3f}s")
