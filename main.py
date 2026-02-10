from telegram import Update
from telegram.ext import Application, CommandHandler

from monitor.config import CONFIG, logger
from monitor.commands import start, stop, status
from monitor.scheduler import check_stock_job


def main() -> None:
    token = CONFIG.get('NOTIFICATION', 'TELEGRAM_BOT_TOKEN', fallback=None)
    if not token:
        logger.error("No Telegram Bot Token found in config.ini")
        return

    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("status", status))

    # Schedule first stock check (self-scheduling from there on)
    application.job_queue.run_once(check_stock_job, when=10)

    logger.info("Bot started! Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
