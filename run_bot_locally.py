import os
import logging
from dotenv import load_dotenv

# Load .env before reading any logging or bot configuration.
load_dotenv()

# Настройка логирования до загрузки остальных модулей бота, чтобы видеть все с самого начала
# Устанавливаем базовый уровень INFO
log_level_str = os.getenv('LOG_LEVEL', 'INFO').upper()
log_level = getattr(logging, log_level_str, logging.INFO)

# Базовая конфигурация для вывода в консоль
logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__) # Логгер для этого скрипта

# Настройка логирования в файл, если указано в .env
LOG_FILE_PATH = os.getenv('LOG_FILE_PATH')
if LOG_FILE_PATH:
    try:
        # Убедимся, что директория для лог-файла существует
        os.makedirs(os.path.dirname(LOG_FILE_PATH) or '.', exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE_PATH, mode='a', encoding='utf-8')
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(file_formatter)
        logging.getLogger().addHandler(file_handler)
        logger.info(f"✅ Logging to file enabled: {LOG_FILE_PATH}")
    except Exception as e:
        logger.error(f"❌ Failed to configure file logging to {LOG_FILE_PATH}: {e}", exc_info=True)

logger.info("Attempting to load environment variables from .env file...")
if os.path.exists('.env'):
    logger.info("✅ .env file loaded successfully (or was already loaded).")
else:
    logger.warning("⚠️ .env file not found. Relying on system environment variables if already set.")

try:
    from bot.katana_bot import (
        bot,
        logger as bot_logger,
        init_dependencies,
        start_heartbeat_thread,
        stop_heartbeat_thread,
    )
except ImportError as e:
    logger.error(f"❌ Failed to import from bot.katana_bot. Ensure it exists and PYTHONPATH is set correctly. Error: {e}", exc_info=True)
    exit(1)
except Exception as e:
    logger.error(f"❌ An unexpected error occurred during bot import: {e}", exc_info=True)
    exit(1)

if __name__ == '__main__':
    logger.info("🚀 Starting Katana Bot locally...")
    try:
        # Initialize Redis MemoryManager and DataFusion before accepting messages.
        init_dependencies()
        start_heartbeat_thread()
        bot_logger.info("Starting bot polling (from run_bot_locally.py)...")
        bot.polling(none_stop=True)
        logger.info("Katana Bot polling has finished or been interrupted.")
    except KeyboardInterrupt:
        logger.info("🤖 Bot polling interrupted by user (Ctrl+C). Shutting down...")
    except Exception as e:
        logger.error(f"💥 An unexpected error occurred while running the bot: {e}", exc_info=True)
    finally:
        logger.info("Initiating shutdown sequence...")
        stop_heartbeat_thread()
        logger.info("🛑 Katana Bot has shut down.")
