import logging
import os
import json
import configparser
from logging.handlers import TimedRotatingFileHandler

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
SUBSCRIBERS = set()
initial_chat_id = CONFIG.get('NOTIFICATION', 'TELEGRAM_CHAT_ID', fallback=None)
if initial_chat_id:
    SUBSCRIBERS.add(int(initial_chat_id))
