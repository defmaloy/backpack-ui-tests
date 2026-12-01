from collections.abc import Iterator

import pytest
from playwright.sync_api import APIRequestContext, Playwright

# Backpack's public market data API. It is a different host from the UI site,
# so the base_url in pytest.ini (the UI address) does not apply here
API_BASE_URL = "https://api.backpack.exchange"


# One HTTP client for all API tests (session scope: built once, not per test).
# Playwright's APIRequestContext sends plain HTTP requests without opening a browser;
# it is disposed at the end so no connections stay open
@pytest.fixture(scope="session")
def api_request(playwright: Playwright) -> Iterator[APIRequestContext]:
    context = playwright.request.new_context(base_url=API_BASE_URL)
    yield context
    context.dispose()
