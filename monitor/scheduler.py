import random
import re
from datetime import datetime

from telegram.constants import ParseMode

from monitor.config import SUBSCRIBERS, logger, load_config
from monitor.scraper import fetch_and_parse


def parse_price(price_str):
    try:
        clean_price = re.sub(r'[^\d.]', '', price_str)
        return float(clean_price)
    except ValueError:
        return 0.0


def compute_next_interval(consecutive_empty, base_interval, max_interval):
    """Exponential backoff: doubles every 3 consecutive empties, capped at max."""
    multiplier = 2 ** (consecutive_empty // 3)
    interval = base_interval * multiplier
    return min(interval, max_interval)


async def broadcast(context, text):
    """Send a message to all subscribers."""
    for chat_id in SUBSCRIBERS:
        try:
            await context.bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            logger.error(f"Failed to send to {chat_id}: {e}")


async def check_stock_job(context) -> None:
    """Background task to check stock with adaptive backoff."""
    import monitor.config as cfg_module

    bot_data = context.bot_data
    bot_data.setdefault('consecutive_empty', 0)
    bot_data.setdefault('last_heartbeat', 0)
    bot_data.setdefault('prev_interval_level', 0)

    # Reload config to support dynamic updates
    cfg_module.CONFIG = load_config()
    config = cfg_module.CONFIG

    base_interval = config.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)
    max_interval = config.getint('MONITOR', 'MAX_INTERVAL', fallback=1800)
    url = config.get('MONITOR', 'URL', fallback="https://www.apple.com/ca/shop/refurbished/mac/mac-mini")
    price_min = config.getfloat('FILTERS', 'PRICE_MIN', fallback=0.0)
    price_max = config.getfloat('FILTERS', 'PRICE_MAX', fallback=2000.0)

    if SUBSCRIBERS:
        logger.info(f"Checking stock... (Filters: ${price_min}-${price_max}, Interval: {compute_next_interval(bot_data['consecutive_empty'], base_interval, max_interval)}s)")
        try:
            all_mac_minis, found_items = fetch_and_parse(url, price_min, price_max)

            if found_items:
                logger.info(f"Found {len(found_items)} matching items!")
                bot_data['consecutive_empty'] = 0
                message = f"🚨 *Found {len(found_items)} Mac Mini(s)!*\n\n"
                for item in found_items:
                    message += f"• [{item['title']}]({item['link']}) - *${item['price']}*\n"
                await broadcast(context, message)
            elif all_mac_minis:
                logger.info(f"{len(all_mac_minis)} Mac Mini(s) on page but none match filters. Staying at base interval.")
                bot_data['consecutive_empty'] = 0
            else:
                bot_data['consecutive_empty'] += 1
                logger.info(f"No Mac Minis on page. Consecutive empty: {bot_data['consecutive_empty']}")
        except Exception as e:
            logger.error(f"Error in check_stock_job: {e}")
    else:
        logger.debug("No subscribers. Skipping check.")

    # --- Always schedule next check ---
    next_interval = compute_next_interval(bot_data['consecutive_empty'], base_interval, max_interval)
    jitter = random.uniform(0, 60)
    next_run = next_interval + jitter

    # Notify subscribers when backoff level changes
    new_level = bot_data['consecutive_empty'] // 3
    if new_level > bot_data['prev_interval_level'] and new_level > 0:
        await broadcast(context, f"😴 No Mac Minis found. Slowing checks to every *{next_interval // 60} min*.")
    elif new_level == 0 and bot_data['prev_interval_level'] > 0:
        await broadcast(context, f"👀 Mac Minis detected on page! Resuming checks every *{next_interval // 60} min*.")
    bot_data['prev_interval_level'] = new_level

    # Heartbeat: at max backoff, send a message every 2 hours
    now = datetime.now().timestamp()
    if bot_data['consecutive_empty'] >= 9 and (now - bot_data['last_heartbeat']) >= 7200:
        await broadcast(context, f"💓 Still monitoring. Next check in *{next_interval // 60} min*.")
        bot_data['last_heartbeat'] = now

    logger.info(f"Next check in {next_run:.0f}s (base={next_interval}s + jitter={jitter:.0f}s)")
    context.job_queue.run_once(check_stock_job, when=next_run)
