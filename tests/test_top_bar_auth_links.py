import re

import pytest
from playwright.sync_api import expect

from pages.login_page import LoginPage
from pages.signup_page import SignUpPage

# Marks every test in this file as regression (P2) and not_us: the top bar is found through
# the search button, whose name ("...stocks...") differs for US visitors (weekly CI run, Dec 2026)
pytestmark = [pytest.mark.regression, pytest.mark.not_us]


# Use case testing: a guest on the trade page follows a top bar link.
# Only the navigation LINK is clicked; nothing is typed or submitted on the new page.
# Checks the address and one element that proves the right page loaded.
def test_log_in_link_opens_login_page(trade_page):
    trade_page.top_bar.log_in_link.click()

    expect(trade_page.page).to_have_url(re.compile(r"/login$"))
    expect(LoginPage(trade_page.page).email_input).to_be_visible()


# Use case testing: a guest on the trade page follows the "Sign up" link
def test_sign_up_link_opens_signup_page(trade_page):
    trade_page.top_bar.sign_up_link.click()

    expect(trade_page.page).to_have_url(re.compile(r"/signup$"))
    expect(SignUpPage(trade_page.page).heading).to_be_visible()
