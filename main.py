import logging
import os
import json
import re
import configparser
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler

import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.constants import ParseMode

# --- LOGGING SETUP ---
LOG_DIR = 'logs'
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record, "%Y-%m-%d %H:%M:%S"),
            "level": record.levelname,
            "message": record.getMessage()
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry)

log_file = os.path.join(LOG_DIR, 'monitor.json')

file_handler = TimedRotatingFileHandler(log_file, when='midnight', interval=1, backupCount=30, encoding='utf-8')
file_handler.setFormatter(JSONFormatter())
file_handler.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
console_handler.setLevel(logging.INFO)

logger = logging.getLogger('AppleMonitorBot')
logger.setLevel(logging.INFO)
if logger.hasHandlers():
    logger.handlers.clear()
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# --- CONFIGURATION ---
def load_config():
    config = configparser.ConfigParser()
    if os.path.exists('config.ini'):
        config.read('config.ini')
    else:
        logger.warning("config.ini not found. Using defaults.")
    return config

CONFIG = load_config()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- GLOBAL STATE ---
# In a production app, use a database. For now, a set in memory is fine.
# We initialize it with the ID from config if it exists.
SUBSCRIBERS = set()
initial_chat_id = CONFIG.get('NOTIFICATION', 'TELEGRAM_CHAT_ID', fallback=None)
if initial_chat_id:
    SUBSCRIBERS.add(int(initial_chat_id))

# --- HELPER FUNCTIONS ---
def parse_price(price_str):
    try:
        clean_price = re.sub(r'[^\d.]', '', price_str)
        return float(clean_price)
    except ValueError:
        return 0.0

# --- BOT COMMANDS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message and subscribes the user."""
    chat_id = update.effective_chat.id
    SUBSCRIBERS.add(chat_id)
    logger.info(f"New subscriber: {chat_id}")
    await update.message.reply_text(
        f"👋 Hello! Monitoring started.\n"
        f"I will check for Mac Minis every {CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)} seconds.\n"
        f"You will be notified here if I find anything."
    )

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Unsubscribes the user."""
    chat_id = update.effective_chat.id
    if chat_id in SUBSCRIBERS:
        SUBSCRIBERS.remove(chat_id)
        logger.info(f"Subscriber removed: {chat_id}")
        await update.message.reply_text("🛑 Monitoring stopped. You will no longer receive alerts.")
    else:
        await update.message.reply_text("You are not currently subscribed.")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Checks bot status."""
    await update.message.reply_text(
        f"✅ Bot is running.\n"
        f"👥 Active Subscribers: {len(SUBSCRIBERS)}\n"
        f"⏱ Check Interval: {CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)}s"
    )

# --- JOB QUEUE TASK ---
async def check_stock_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Background task to check stock."""
    if not SUBSCRIBERS:
        logger.debug("No subscribers. Skipping check.")
        return

    # Reload config to support dynamic updates
    global CONFIG
    CONFIG = load_config()
    
    url = CONFIG.get('MONITOR', 'URL', fallback="https://www.apple.com/ca/shop/refurbished/mac/mac-mini")
    price_min = CONFIG.getfloat('FILTERS', 'PRICE_MIN', fallback=0.0)
    price_max = CONFIG.getfloat('FILTERS', 'PRICE_MAX', fallback=2000.0)

    logger.info(f"Checking stock... (Filters: ${price_min}-${price_max})")

    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code != 200:
            logger.warning(f"Failed to fetch page. Status: {response.status_code}")
            return

        # Apple's refurbished page is JS-rendered. Product data is embedded
        # in a REFURB_GRID_BOOTSTRAP JSON object in the raw HTML source.
        found_items = []
        match = re.search(r'window\.REFURB_GRID_BOOTSTRAP\s*=\s*(\{.*?\});', response.text, re.DOTALL)
        if not match:
            logger.warning("Could not find REFURB_GRID_BOOTSTRAP data in page source.")
            return

        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse REFURB_GRID_BOOTSTRAP JSON: {e}")
            return

        for tile in data.get('tiles', []):
            try:
                # Filter to Mac Mini only (the bootstrap data includes all Mac models)
                model = tile.get('filters', {}).get('dimensions', {}).get('refurbClearModel', '')
                if model != 'macmini':
                    continue

                title = tile.get('title', '')
                price_info = tile.get('price', {})
                raw_amount = price_info.get('currentPrice', {}).get('raw_amount', 0)
                price = float(raw_amount) if raw_amount else 0.0
                detail_url = tile.get('productDetailsUrl', '')
                link = "https://www.apple.com" + detail_url if detail_url else url

                if price_min <= price <= price_max:
                    found_items.append({"title": title, "price": price, "link": link})
            except Exception as e:
                logger.error(f"Error parsing tile: {e}")

        if found_items:
            logger.info(f"Found {len(found_items)} items!")
            message = f"🚨 *Found {len(found_items)} Mac Mini(s)!*\n\n"
            for item in found_items:
                message += f"• [{item['title']}]({item['link']}) - *${item['price']}*\n"
            
            # Broadcast to all subscribers
            for chat_id in SUBSCRIBERS:
                try:
                    await context.bot.send_message(chat_id=chat_id, text=message, parse_mode=ParseMode.MARKDOWN)
                except Exception as e:
                    logger.error(f"Failed to send to {chat_id}: {e}")
        else:
            logger.info("No items found.")

    except Exception as e:
        logger.error(f"Error in check_stock_job: {e}")

# --- MAIN ---
def main() -> None:
    token = CONFIG.get('NOTIFICATION', 'TELEGRAM_BOT_TOKEN', fallback=None)
    if not token:
        logger.error("No Telegram Bot Token found in config.ini")
        return

    # Create Application
    application = Application.builder().token(token).build()

    # Add Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("status", status))

    # Add Job
    job_queue = application.job_queue
    interval = CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)
    job_queue.run_repeating(check_stock_job, interval=interval, first=10) # First run after 10s

    # Start Bot
    logger.info("Bot started! Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()