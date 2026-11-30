# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A UI test suite (pytest + Playwright, sync API, Python) for the **live production site** https://backpack.exchange. No app code lives here. It is a public portfolio project: every line must be clear enough for the owner to explain in an interview.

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
- All tests: `pytest`
- Smoke suite (what CI runs): `pytest -m smoke -v`
- Regression suite (P2 and P3, not in CI yet): `pytest -m regression -v`
- Parallel (full suites only): add `-n 2`, e.g. `pytest -m regression -n 2`. Never `-n auto` or more than 2 workers: 4 workers triggered the site's rate limit. Measured: regression 113 s with 1 worker, 60 s with 2.
- Single test: `pytest tests/test_login_page.py::test_login_form_is_visible`
- Watch the browser: add `--headed` (and `--slowmo 500` if needed)
- Another site address: set `PYTEST_BASE_URL` or pass `--base-url` (both override `base_url` in `pytest.ini`)

Lint and format (Ruff, settings in `ruff.toml`, line length 120; CI fails if these fail):
- Lint and auto-fix: `ruff check --fix .`
- Format: `ruff format .`
- Check only, change nothing (what CI runs): `ruff check .` and `ruff format --check .`

Docker (same image as CI; the default command runs the smoke suite with `-n 2`):
- `docker build -t backpack-ui-tests .`
- `docker run --rm --ipc=host -v "${PWD}/test-results:/app/test-results" backpack-ui-tests`

On failure, traces and screenshots go to `test-results/` (configured in `pytest.ini`). Open a trace with `playwright show-trace <path>/trace.zip`.

## Architecture

- `pytest.ini` sets `base_url`, so page paths are relative (`/login`), and `pythonpath = .`, so `pages` and `tests` import from the repo root.
- `pages/base_page.py`: `BasePage` holds the Playwright `page`; `open()` calls `goto(self.PATH, wait_until="domcontentloaded")`. Don't wait for full load: the site streams charts and live data.
- Page objects (`pages/*_page.py`) subclass `BasePage` and set `PATH`: as a class attribute for a fixed page (`LoginPage`), or in `__init__` when the address depends on a parameter (`TradePage(page, market="SOL_USD_PERP")`). Larger pages are made of components in `pages/components/` (plain classes taking `page`, not `BasePage` subclasses). Example: `TradePage` has `order_book` and `order_form`.
- Locators are defined as attributes in `__init__` (lazy; nothing is searched yet). Tests call `expect(...)` on them directly. Page-object methods only perform user actions (`fill_form`, `open_trade_menu`); assertions stay in tests.
- `conftest.py` provides fixtures (`landing_page`, `login_page`, `signup_page`, `markets_page`, `trade_page`) that build the page object and already open it. It also raises the global `expect` timeout to 10 s.
- Tests mark the whole module with `pytestmark`: `pytest.mark.smoke` for P1 user paths (run in CI), `pytest.mark.regression` for P2 and P3 checks (new files, not run in CI yet).

## Conventions and gotchas

- Locator style: prefer `get_by_role` /