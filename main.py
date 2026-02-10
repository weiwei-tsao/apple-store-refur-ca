import requests
import time
import configparser
from datetime import datetime
import os
import json
import logging
from logging.handlers import TimedRotatingFileHandler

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
# Filename will be monitor.json, rotating to monitor.json.YYYY-MM-DD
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
    logger.handlers.clear() # Clear existing to ensure new formatter is applied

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
            "text": message
        }
    
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            logger.info("Telegram notification sent successfully.")
        else:
            logger.error(f"Failed to send Telegram notification: {response.text}")
    except Exception as e:
        logger.exception(f"Error sending Telegram notification: {e}")

def check_stock():
    url = CONFIG.get('MONITOR', 'URL', fallback="https://www.apple.com/ca/shop/refurbished/mac/mac-mini")
    target_part = CONFIG.get('MONITOR', 'TARGET_PART', fallback="G1CG1LL/A")
    target_spec_substring = CONFIG.get('MONITOR', 'TARGET_SPEC_SUBSTRING', fallback="24GB")
    
    logger.info(f"Checking stock for {target_part}...")
    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            content = response.text
            
            if target_part in content:
                logger.info(f"MATCH FOUND: {target_part} is in stock!")
                return True, f"Target Found! (Part Number: {target_part})"
            
            # Fallback check
            if "M4 Chip" in content and target_spec_substring in content and "1TB" in content:
                 logger.info(f"POSSIBLE MATCH: Text match for M4, {target_spec_substring}, 1TB")
                 return True, f"Target Likely Found! (Text Match for M4, {target_spec_substring}, 1TB)"
                 
        elif response.status_code == 403:
            logger.warning("Access Forbidden (403). Possible IP ban or bot detection.")
        else:
            logger.warning(f"Unexpected status code: {response.status_code}")
            
        return False, "Not found"
    except requests.RequestException as e:
        logger.error(f"Network error during check: {e}")
        return False, f"Network Error: {e}"
    except Exception as e:
        logger.exception(f"Unexpected error during check: {e}")
        return False, f"Error: {e}"

# Main loop
if __name__ == "__main__":
    logger.info("Starting Apple Store Monitor...")
    while True:
        try:
            # Refresh config in case user updates it while running
            CONFIG = load_config()
            
            found, msg = check_stock()
            if found:
                logger.info(f"🔥 ALARM TRIGGERED: {msg}")
                send_telegram_notification(msg)
                break # Stop after finding (or configurable to continue)
            else:
                logger.debug("Target not found.")

            interval = CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=60)
            time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("Monitor script stopped by user.")
            break
        except Exception as e:
            logger.critical(f"Critical error in main loop: {e}", exc_info=True)
            time.sleep(60) # Wait before retrying to avoid rapid failure loops