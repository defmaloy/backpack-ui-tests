import re

import pytest
from playwright.sync_api import APIRequestContext, expect

# Marks every test in this file as regression (P2 and P3): kept out of the CI smoke run.
# The weekly US run checks the API too
pytestmark = pytest.mark.regression

# A price is a positive decimal sent as a string, e.g. "72.92". We match the format, never a live value
PRICE_PATTERN = re.compile(r"^\d+(\.\d+)?$")

# Markets come in two classes: SPOT and PERP. One representative of each.
# Note: the API calls the quote currency USDC (SOL_USDC_PERP), the UI address says USD (SOL_USD_PERP)
MARKET_CASES = [
    ("SOL_USDC", "SPOT"),
    ("SOL_USDC_PERP", "PERP"),
]


# Equivalence partitioning: one market per class (SPOT, PERP) -> it is in the list with the expected fields
@pytest.mark.parametrize(("symbol", "market_type"), MARKET_CASES)
def test_markets_list_contains_market(api_request: APIRequestContext, symbol: str, market_type: str):
    response = api_request.get("/api/v1/markets")
    expect(response).to_be_ok()

    # Find our market in the list by its symbol: exactly one entry must match
    matches = [market for market in response.json() if market["symbol"] == symbol]
    assert len(matches) == 1, f"{symbol} not found exactly once in /api/v1/markets"
    market = matches[0]

    # Stable fields only (orderBookState is left out: it can change during maintenance)
    assert market["baseSymbol"] == "SOL"
    assert market["quoteSymbol"] == "USDC"
    assert market["marketType"] == market_type
    assert market["visible"] is True


# Equivalence partitioning: a valid symbol of each class -> its own ticker, with a price in the right format
@pytest.mark.parametrize("symbol", [symbol for symbol, _ in MARKET_CASES])
def test_ticker_returns_requested_symbol(api_request: APIRequestContext, symbol: str):
    response = api_request.get("/api/v1/ticker", params={"symbol": symbol})
    expect(response).to_be_ok()

    ticker = response.json()
    # The ticker is for the market we asked for, not another one
    assert ticker["symbol"] == symbol
    # The last price is a positive decimal string (live values change, so only the format is checked)
    assert PRICE_PATTERN.match(ticker["lastPrice"]), f"unexpected lastPrice: {ticker['lastPrice']!r}"


# Error guessing: a symbol that does not exist, and the UI address format (an easy mistake) -> no data.
# The API answers 204 No Content with an empty body, not 404 with an error message.
# This is noted as a question for the team: many APIs answer 404 here.
# to_be_ok() would pass for 204 (any 2xx), so the status is checked directly
@pytest.mark.parametrize("symbol", ["NOTREAL_USD", "SOL_USD_PERP"])
def test_ticker_unknown_symbol_returns_no_content(api_request: APIRequestContext, symbol: str):
    response = api_request.get("/api/v1/ticker", params={"symbol": symbol})

    assert response.status == 204
    assert response.body() == b""


# Error guessing: the required symbol parameter is missing -> 400 Bad Request with a parse error.
# Only checks that the error names the parameter, not the full message (its wording may change)
def test_ticker_without_symbol_returns_bad_request(api_request: APIRequestContext):
    response = api_request.get("/api/v1/ticker")

    assert response.status == 400
    assert "symbol" in response.text()
