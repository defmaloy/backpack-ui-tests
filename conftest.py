import os
import time

import pytest
from playwright.sync_api import Page, expect

from pages.landing_page import LandingPage
from pages.login_page import LoginPage
from pages.markets_page import MarketsPage
from pages.signup_page import SignUpPage
from pages.trade_page import TradePage

# Backpack is a heavy live site: give every expect() 10 s instead of the default 5 s
expect.set_options(timeout=10_000)

# Pause after each test, in seconds (0 when not set). The weekly CI run sets it,
# so the live site doesn't block our IP with "Rate limit exceeded"
TEST_DELAY = float(os.getenv("TEST_DELAY", "0"))


# Waits TEST_DELAY seconds after every test (autouse: no test has to ask for it),
# so our page loads are spread out and stay under the site's rate limit
@pytest.fixture(autouse=True)
def pause_between_tests():
    yield
    if TEST_DELAY:
        time.sleep(TEST_DELAY)


# Gives a test the landing page, already opened in a fresh browser tab
@pytest.fixture
def landing_page(page: Page) -> LandingPage:
    landing_page = LandingPage(page)
    landing_page.open()
    return landing_page


# Gives a test the Log in page, already opened in a fresh browser tab
@pytest.fixture
def login_page(page: Page) -> LoginPage:
    login_page = LoginPage(page)
    login_page.open()
    return login_page


# Gives a test the Markets page, already opened in a fresh browser tab
@pytest.fixture
def markets_page(page: Page) -> MarketsPage:
    markets_page = MarketsPage(page)
    markets_page.open()
    return markets_page


# Gives a test the Sign up page, already opened in a fresh browser tab
@pytest.fixture
def signup_page(page: Page) -> SignUpPage:
    signup_page = SignUpPage(page)
    signup_page.open()
    return signup_page


# Gives a test the trade page, already opened in a fresh browser tab
@pytest.fixture
def trade_page(page: Page) -> TradePage:
    trade_page = TradePage(page)
    trade_page.open()
    return trade_page
