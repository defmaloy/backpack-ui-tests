# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A UI test suite (pytest + Playwright, sync API, Python) for the **live production site** https://backpack.exchange, plus a small API test example for its public market data API (https://api.backpack.exchange). No app code lives here. It is a public portfolio project: every line must be clear enough for the owner to explain in an interview.

## Hard rules

- Public pages only. Never log in, never use real credentials.
- Clicking the "Log in" and "Sign up" navigation links is allowed: they only open `/login` and `/signup`. Never click the "Log in" or "Open account" submit buttons.
- Fake data lives only in `tests/data.py` (example.com email). It is typed into forms, never submitted.
- Run tests gently: no loops or repeated runs against the live site. Parallel runs use at most 2 workers (`-n 2`).
- Edit files only with the Edit tool, never with `sed` or other shell text replacement: a broken replacement is hard to see and hard to undo.
- Never run `git push` and never commit to `main`. Work on a branch; the human reviews every diff before committing.
- Don't change `.github/workflows/`, `Dockerfile`, `requirements.txt`, `requirements-dev.txt` or `ruff.toml` unless asked.

## Browser exploration (Playwright MCP)

- Use a 1280x720 viewport. A narrow window shows the mobile layout, which our tests don't cover.
- Read the page with the accessibility snapshot, not with JavaScript. The snapshot shows the roles and names our locators use.
- Only open and read pages. Never click anything that trades, logs in or creates an account.
- When the exploration is finished, always close the browser with `browser_close`. Don't leave it running.

## Test design

- Before writing a test, list its cases and name the technique used: equivalence partitioning, boundary values, decision table, state transition, error guessing, or use case testing. Show this list in the plan for review first.
- Pick the technique that fits: a form with several inputs → decision table; a value with limits → boundary values; tabs, menus or open/closed states → state transition; following a link to another page → use case testing. If no technique fits (e.g. a page simply opens), say so honestly instead of forcing a label.
- One behaviour per test. Check the "before" state too when a test checks a change (e.g. a menu is hidden before it opens). The "before" check also makes a test fail fast and clearly if the site's default state changes.
- Name the technique in the comment above the test, for example: `# Decision table: email filled, password empty -> button disabled`.
- Use `pytest.mark.parametrize` when several cases share the same steps.
- After writing or changing code, run `ruff check --fix .` and `ruff format .` first, then run only the changed test file once (`pytest <file> -v`, without `-n`) and report the result. Never re-run the whole suite in a loop.

## Commands

Local (venv in `.venv/`, Windows):
- Install: `pip install -r requirements-dev.txt` (includes `requirements.txt`) then `playwright install chromium`
- All tests: `pytest`. The full suite (46 tests) can hit the site's rate limit: set a pause first with `$env:TEST_DELAY = "5"` (stays until the terminal is closed; remove with `Remove-Item Env:TEST_DELAY`)
- Smoke suite (what CI runs on every PR): `pytest -m smoke -v`
- Regression suite (P2 and P3): `pytest -m regression -v`
- What the weekly US CI run selects: `pytest -m "regression and not not_us" -v` (keep the quotes)
- See which tests a marker expression selects, without running them: add `--collect-only -q`
- Parallel (full suites only): add `-n 2`, e.g. `pytest -m regression -n 2`. Never `-n auto` or more than 2 workers: 4 workers triggered the site's rate limit. Measured: regression 113 s with 1 worker, 60 s with 2.
- Single test: `pytest tests/ui/test_login_page.py::test_login_form_is_visible`
- Only the UI or only the API tests: `pytest tests/ui` or `pytest tests/api`
- Watch the browser: add `--headed` (and `--slowmo 500` if needed)
- Another site address: set `PYTEST_BASE_URL` or pass `--base-url` (both override `base_url` in `pytest.ini`)

Lint and format (Ruff, settings in `ruff.toml`, line length 120; CI fails if these fail):
- Lint and auto-fix: `ruff check --fix .`
- Format: `ruff format .`
- Check only, change nothing (what CI runs): `ruff check .` and `ruff format --check .`

Docker (same image as CI; the default command runs the smoke suite with `-n 2`):
- `docker build -t backpack-ui-tests .`
- `docker run --rm --ipc=host -v "${PWD}/test-results:/app/test-results" backpack-ui-tests`
- Another command in the same image: add it after the image name, e.g. `... backpack-ui-tests pytest -m regression -v`
- Pass an environment variable into the container with `-e`, e.g. `-e TEST_DELAY=10`

On failure, traces and screenshots go to `test-results/` (configured in `pytest.ini`). Open a trace with `playwright show-trace <path>/trace.zip`.

## Architecture

- Layout: UI tests in `tests/ui/`, API tests in `tests/api/`, shared fake data in `tests/data.py`. The root `conftest.py` applies to both.
- `pytest.ini` sets `base_url`, so page paths are relative (`/login`), and `pythonpath = .`, so `pages` and `tests` import from the repo root.
- `pages/base_page.py`: `BasePage` holds the Playwright `page`; `open()` calls `goto(self.PATH, wait_until="domcontentloaded")`. Don't wait for full load: the site streams charts and live data.
- Page objects (`pages/*_page.py`) subclass `BasePage` and set `PATH`: as a class attribute for a fixed page (`LoginPage`), or in `__init__` when the address depends on a parameter (`TradePage(page, market="SOL_USD_PERP")`). Larger pages are made of components in `pages/components/` (plain classes taking `page`, not `BasePage` subclasses). Example: `TradePage` has `order_book` and `order_form`.
- Locators are defined as attributes in `__init__` (lazy; nothing is searched yet). Tests call `expect(...)` on them directly. Page-object methods only perform user actions (`fill_form`, `open_trade_menu`); assertions stay in tests.
- The root `conftest.py` provides fixtures (`landing_page`, `login_page`, `signup_page`, `markets_page`, `trade_page`) that build the page object and already open it. It also raises the global `expect` timeout to 10 s, and has an autouse fixture that pauses `TEST_DELAY` seconds after every test (0 when not set).
- `tests/api/conftest.py` has its own `API_BASE_URL` (https://api.backpack.exchange; the `base_url` in `pytest.ini` is the UI site and doesn't apply) and the session-scoped `api_request` fixture: a Playwright `APIRequestContext` from `playwright.request.new_context(base_url=API_BASE_URL)`, disposed at the end. It sends plain HTTP requests without a browser; use it instead of the `requests` library.
- Tests mark the whole module with `pytestmark`: `pytest.mark.smoke` for P1 user paths (CI on every PR), `pytest.mark.regression` for P2 and P3 checks (new files, run weekly in CI). A module that doesn't work for US visitors adds `pytest.mark.not_us` in a list: `pytestmark = [pytest.mark.regression, pytest.mark.not_us]`.

## Conventions and gotchas

- Locator style: prefer `get_by_role` / `get_by_label` with `exact=True`. Scope to a container (`header`, `main`, or a component `root`) when the same text appears twice on the page (e.g. two "Sign up" buttons). For elements without stable ids, describe them by content (see `OrderBook.root`) and match numbers by regex pattern, never by live values.
- `to_be_hidden()` also passes when the element doesn't exist. To prove something is absent, use `to_have_count(0)`; to prove a locator is right, also check it is visible in some state.
- Region differences: the CI runners are in the US, and Backpack shows US visitors a different site (no Stocks, shorter descriptions, a different search button name and Markets page). Assert only on text common to all regions. If a test can't avoid region-specific content, mark its module `not_us`, with a comment saying what differs; the weekly US run skips it. Smoke tests must never be `not_us`: they run on every PR from the US.
- The site changes without notice (Nov 2026: "Futures" became "Perps" in titles; the app sidebar now starts collapsed). When tests that passed before fail with no code change, compare with the live site first and decide: intended site change (update the test) or site bug (report it).
- "Rate limit exceeded. Please try again later." in a failure means the site blocked our IP: not a bug. It counts page loads per IP over a few minutes (a new browser context doesn't help), and GitHub's cloud IPs hit it sooner than a home connection. Stop, wait about 20 minutes, then run once, with `TEST_DELAY` for long runs.
- API symbols differ from UI addresses: the API names the quote currency USDC (`SOL_USDC_PERP`, `SOL_USDC`), the UI trade page uses USD (`/trade/SOL_USD_PERP`). A UI address passed to the API returns no data.
- An unknown symbol in `/api/v1/ticker` returns 204 No Content with an empty body, not 404. `expect(response).to_be_ok()` passes for any 2xx, including 204, so negative API tests check `response.status` directly (and the empty body).
- A contains-match without `exact=True` is allowed only on purpose, with a comment saying why (see `LandingHeader.trade_menu_perpetuals`).
- Version pinning: `playwright` in `requirements.txt` must match the Docker base image tag in `Dockerfile` (`mcr.microsoft.com/playwright/python:vX.Y.Z-noble`). Bump them together. Ruff is pinned in `requirements-dev.txt`.
- Code style: a short comment above every test, fixture and method, and a docstring for every class, explaining *what* and *why* in plain English. Layout and import order are left to Ruff.
- CI (`.github/workflows/ui-tests.yml`) has two jobs on every push and PR to `main`: `lint` (Ruff) and `smoke` (builds the Docker image and runs the smoke suite with 2 workers). `.github/workflows/weekly-regression.yml` runs `regression and not not_us` every Monday from GitHub's US runners, sequentially with `TEST_DELAY=10` (also by hand from the Actions tab); a failure there usually means the site changed. Failure artifacts are uploaded for 7 days. `main` is protected: a PR is required, and both `ui-tests` jobs must pass before merging.