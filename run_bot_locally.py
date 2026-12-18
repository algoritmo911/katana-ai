import os
import logging
from dotenv import load_dotenv

log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)

logging.basicConfig(
    level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

LOG_FILE_PATH = os.getenv("LOG_FILE_PATH")
if LOG_FILE_PATH:
    try:
        os.makedirs(os.path.dirname(LOG_FILE_PATH), exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE_PATH, mode="a", encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
        logging.getLogger().addHandler(file_handler)
        logger.info("Logging to file enabled: %s", LOG_FILE_PATH)
    except Exception as e:
        logger.error("Failed to configure file logging to %s: %s", LOG_FILE_PATH, e, exc_info=True)

logger.info("Loading environment variables from .env ...")
if load_dotenv():
    logger.info(".env loaded.")
else:
    logger.warning(".env not found — relying on process environment.")

try:
    from bot.katana_bot import (
        bot,
        logger as bot_logger,
        start_heartbeat_thread,
        stop_heartbeat_thread,
        run_polling,
        DRY_RUN,
    )
except ImportError as e:
    logger.error("Failed to import bot.katana_bot: %s", e, exc_info=True)
    raise SystemExit(1)
except Exception as e:
    logger.error("Unexpected error importing bot: %s", e, exc_info=True)
    raise SystemExit(1)


if __name__ == "__main__":
    logger.info("Starting Katana Bot locally...")
    if DRY_RUN:
        logger.warning(
            "DRY-RUN mode: no Telegram token. Dependencies initialized; polling skipped."
        )
        logger.info("Set KATANA_TELEGRAM_TOKEN in .env to go live.")
        raise SystemExit(0)

    start_heartbeat_thread()
    try:
        bot_logger.info("Starting bot polling (from run_bot_locally.py)...")
        run_polling()
    except KeyboardInterrupt:
        logger.info("Bot interrupted by user (Ctrl+C).")
    except Exception as e:
        logger.error("Unexpected error while running the bot: %s", e, exc_info=True)
    finally:
        logger.info("Shutdown sequence...")
        stop_heartbeat_thread()
        logger.info("Katana Bot has shut down.")
