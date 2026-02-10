from telegram import Update
from telegram.ext import ContextTypes

from monitor.config import SUBSCRIBERS, CONFIG, logger
from monitor.scheduler import compute_next_interval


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
    consecutive = context.bot_data.get('consecutive_empty', 0)
    base = CONFIG.getint('MONITOR', 'CHECK_INTERVAL', fallback=300)
    max_int = CONFIG.getint('MONITOR', 'MAX_INTERVAL', fallback=1800)
    current = compute_next_interval(consecutive, base, max_int)
    await update.message.reply_text(
        f"✅ Bot is running.\n"
        f"👥 Active Subscribers: {len(SUBSCRIBERS)}\n"
        f"⏱ Current Interval: {current}s (base: {base}s)\n"
        f"📊 Consecutive empty checks: {consecutive}"
    )
