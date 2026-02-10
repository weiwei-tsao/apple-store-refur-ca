# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Python Telegram bot that monitors Apple's Canadian Refurbished Store for Mac Mini availability. It parses product listings from embedded JSON data, filters by price/specs, and sends real-time Telegram notifications to subscribers. Features adaptive backoff to reduce polling when no stock is available.

## Running the Application

```bash
# Setup
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp config.ini.example config.ini  # then fill in credentials

# Run (recommended)
./run.sh

# Run directly
./venv/bin/python main.py

# Run tests
./venv/bin/pytest tests/ -v

# Test Telegram connectivity
./venv/bin/python tests/test_telegram.py
```

## Architecture

```
main.py                  # Thin entry point — wires modules together
monitor/
├── config.py            # Logging (JSONFormatter), load_config(), HEADERS, SUBSCRIBERS
├── scraper.py           # fetch_and_parse(), parse_refurb_data() — Apple page parsing
├── commands.py          # Bot command handlers: /start, /stop, /status
└── scheduler.py         # check_stock_job(), compute_next_interval(), broadcast()
tests/
├── test_scraper.py      # Scraper unit tests with HTML fixture
├── test_scheduler.py    # Backoff computation tests
├── test_telegram.py     # Manual Telegram connectivity test
└── fixtures/
    └── refurb_page.html # Saved Apple refurbished page for offline testing
```

### Key modules

- **`monitor/config.py`** — Structured JSON logs to `logs/monitor.json` (daily rotation, 30-day retention) plus console output. `configparser` reads `config.ini` at startup and re-reads each monitoring cycle for runtime config changes. In-memory `SUBSCRIBERS` set seeded from config.
- **`monitor/scraper.py`** — Extracts `REFURB_GRID_BOOTSTRAP` JSON from Apple's page source (the page is JS-rendered, so raw HTML has no product tiles). Filters tiles by `refurbClearModel == "macmini"` and price range.
- **`monitor/commands.py`** — `/start` (subscribe), `/stop` (unsubscribe), `/status` (health check with current interval and backoff state).
- **`monitor/scheduler.py`** — Self-scheduling job with adaptive exponential backoff. Doubles check interval every 3 consecutive empty results, caps at `MAX_INTERVAL` (default 30 min). Adds random jitter (0-60s) to avoid bot-like periodic patterns. Sends heartbeat every 2 hours at max backoff.

## Key Configuration (config.ini)

- `[MONITOR]` — Target URL, `CHECK_INTERVAL` (base seconds), `MAX_INTERVAL` (backoff cap)
- `[FILTERS]` — Price range (CAD), minimum memory/storage, target part number, spec substring
- `[NOTIFICATION]` — Telegram bot token and default chat ID

`config.ini` is gitignored; `config.ini.example` is the template.

## Conventions

- Commit messages follow semantic format: `feat:`, `fix:`, `chore:`, `test:`
- Web scraping uses a Chrome User-Agent header to avoid blocks
- Apple Store data extraction relies on `REFURB_GRID_BOOTSTRAP` JS variable — changes to Apple's page structure will break parsing
- Tests use pytest; run with `./venv/bin/pytest tests/ -v`
