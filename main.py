import requests
import time
import configparser
from datetime import datetime
import os
import json
import logging
from logging.handlers import TimedRotatingFileHandler
from bs4 import BeautifulSoup
import re

# Set up logging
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

# File Handler (logs to file, rotates daily at midnight)
file_handler = TimedRotatingFileHandler(log_file, when='midnight', interval=1, backupCount=30, encoding='utf-8')
file_handler.setFormatter(JSONFormatter())
file_handler.setLevel(logging.INFO)

# Console Handler (keep human-readable text for terminal)
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
console_handler.setLevel(logging.INFO)

# Logger configuration
logger = logging.getLogger('AppleMonitor')
logger.setLevel(logging.INFO)
if logger.hasHandlers():
    logger.handlers.clear()
logger.addHandler(file_handler)
logger.addHandler(console_handler)

def load_config():
    config = configparser.ConfigParser()
    if os.path.exists('config.ini'):
        config.read('config.ini')
    else:
        logger.warning("config.ini not found. Using defaults.")
    return config

# Initial config load
CONFIG = load_config()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def send_telegram_notification(message):
    try:
        bot_token = CONFIG.get('NOTIFICATION', 'TELEGRAM_BOT_TOKEN', fallback=None)
        chat_id = CONFIG.get('NOTIFICATION', 'TELEGRAM_CHAT_ID', fallback=None)
        
        if not bot_token or not chat_id:
            logger.error("Telegram configuration missing (token or chat_id). Cannot send notification.")
            return

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
    
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            logger.info("Telegram notification sent successfully.")
        else:
            logger.error(f"Failed to send Telegram notification: {response.text}")
    except Exception as e:
        logger.exception(f"Error sending Telegram notification: {e}")

def parse_price(price_str):
    """Extracts numeric price from string like '$1,299.00'"""
    try:
        # Remove currency symbol, commas, and whitespace
        clean_price = re.sub(r'[^\d.]', '', price_str)
        return float(clean_price)
    except ValueError:
        return 0.0

def check_stock():
    url = CONFIG.get('MONITOR', 'URL', fallback="https://www.apple.com/ca/shop/refurbished/mac/mac-mini")
    
    # Filter Settings
    price_min = CONFIG.getfloat('FILTERS', 'PRICE_MIN', fallback=0.0)
    price_max = CONFIG.getfloat('FILTERS', 'PRICE_MAX', fallback=2000.0)
    
    logger.info(f"Checking stock at {url}...")
    logger.info(f"Filters: Price {price_min} - {price_max}")

    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code != 200:
            logger.warning(f"Failed to fetch page. Status: {response.status_code}")
            return

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Apple Refurbished Store usually lists items in a grid/list
        # Selectors might need adjustment if Apple changes their layout
        # Common pattern: div.rf-refurbished-tracker-product-tile
        product_tiles = soup.select('.rf-refurbished-tracker-product-tile')
        
        found_items = []

        if not product_tiles:
            logger.info("No product tiles found on the page (Page might be empty or layout changed).")
        
        for tile in product_tiles:
            try:
                title_elem = tile.select_one('.rf-refurbished-tracker-product-title')
                price_elem = tile.select_one('.rf-refurbished-tracker-product-current-price')
                link_elem = tile.select_one('a')

                if not title_elem or not price_elem:
                    continue

                title = title_elem.text.strip()
                price_text = price_elem.text.strip()
                price = parse_price(price_text)
                link = "https://www.apple.com" + link_elem['href'] if link_elem else url

                # --- FILTER LOGIC ---
                # 1. Price Check
                if not (price_min <= price <= price_max):
                    continue
                
                # 2. Add to list if it passes
                found_items.append({
                    "title": title,
                    "price": price,
                    "link": link
                })

            except Exception as e:
                logger.error(f"Error parsing product tile: {e}")
                continue

        if found_items:
            logger.info(f"Found {len(found_items)} items matching criteria!")
            
            # Construct Notification Message
            msg_lines = [f"🚨 *Found {len(found_items)} Mac Mini(s)!*"]
            for item in found_items:
                msg_lines.append(f"• [{item['title']}]({item['link']}) - *${item['price']}*")
            
            message = "\n\n".join(msg_lines)
            send_telegram_notification(message)
        else:
            logger.info("No items found matching the current filters.")

    except requests.RequestException as e:
        logger.error(f"Network error: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")

# Main loop
if __name__ == "__main__":
    logger.info("Starting Apple Store Monitor (Price Filter Enabled)...")
    while True:
        try:
            # Refresh config
            CONFIG = load_config()
            interval = CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)

            check_stock()
            
            logger.info(f"Run complete. Sleeping for {interval} seconds...")
            time.sleep(interval)
            
        except KeyboardInterrupt:
            logger.info("Monitor script stopped by user.")
            break
        except Exception as e:
            logger.critical(f"Critical error in main loop: {e}", exc_info=True)
            time.sleep(60)