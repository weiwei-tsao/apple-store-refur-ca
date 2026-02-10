# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Python Telegram bot that monitors Apple's Canadian Refurbished Store for Mac Mini availability. It scrapes product listings, filters by price/specs, and sends real-time Telegram notifications to subscribers.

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

# Test Telegram connectivity
./venv/bin/python test_telegram.py
```

There is no automated test suite, linter, or build step configured.

## Architecture

The entire application lives in `main.py` as a single-file monolith:

- **JSONFormatter + logging setup** — Structured JSON logs to `logs/monitor.json` (daily rotation, 30-day retention) plus human-readable console output.
- **Configuration** — `configparser` reads `config.ini` at startup and re-reads it each monitoring cycle, enabling runtime config changes without restart.
- **Subscriber management** — In-memory `set` of chat IDs (not persisted across restarts). Seeded from `config.ini`'s `TELEGRAM_CHAT_ID`.
- **Bot commands** — `/start` (subscribe), `/stop` (unsubscribe), `/status` (health check). Registered as handlers on `python-telegram-bot`'s `Application`.
- **Stock monitoring** — `check_stock_job()` runs on a repeating job queue interval (default 300s). Fetches Apple's refurbished page, parses with BeautifulSoup using CSS selectors (`.rf-refurbished-tracker-product-tile`, etc.), filters by price range and spec substrings, broadcasts Markdown-formatted results to all subscribers.
- **Bot lifecycle** — Uses `python-telegram-bot` v20.8 async polling mode with `Application.run_polling()`.

## Key Configuration (config.ini)

- `[MONITOR]` — Target URL, check interval in seconds
- `[FILTERS]` — Price range (CAD), minimum memory/storage, target part number, spec substring
- `[NOTIFICATION]` — Telegram bot token and default chat ID

`config.ini` is gitignored; `config.ini.example` is the template.

## Conventions

- Commit messages follow semantic format: `feat:`, `fix:`, `chore:`, `test:`
- Web scraping uses a Chrome User-Agent header to avoid blocks
- Apple Store HTML selectors are hardcoded — changes to Apple's site structure will break parsing
