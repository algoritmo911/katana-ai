import telebot
import json
import os
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

import threading
import time

# Logging is configured by the entrypoint (run_bot_locally.py) or the
# if __name__ == "__main__" block below.
logger = logging.getLogger(__name__)

# --- Heartbeat -------------------------------------------------------------
_heartbeat_thread = None
_heartbeat_stop_event = threading.Event()


def _write_heartbeat(file_path: str):
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
            f.write(datetime.now(timezone.utc).isoformat())
    except Exception as e:
        logger.error("Failed to write heartbeat to %s: %s", file_path, e, exc_info=True)


def _heartbeat_loop(file_path: str, interval: int):
    logger.info("Heartbeat thread started. Updating %s every %s seconds.", file_path, interval)
    while not _heartbeat_stop_event.is_set():
        _write_heartbeat(file_path)
        _heartbeat_stop_event.wait(interval)
    logger.info("Heartbeat thread stopped.")


def start_heartbeat_thread():
    global _heartbeat_thread
    if _heartbeat_thread is not None and _heartbeat_thread.is_alive():
        logger.warning("Heartbeat thread already running.")
        return

    heartbeat_file = os.getenv("HEARTBEAT_FILE_PATH")
    heartbeat_interval_str = os.getenv("HEARTBEAT_INTERVAL_SECONDS", "30")

    if not heartbeat_file:
        logger.info("HEARTBEAT_FILE_PATH not set. Heartbeat thread will not start.")
        return

    try:
        heartbeat_interval = int(heartbeat_interval_str)
        if heartbeat_interval <= 0:
            raise ValueError("Heartbeat interval must be positive.")
    except ValueError:
        logger.error(
            "Invalid HEARTBEAT_INTERVAL_SECONDS: %r. Heartbeat disabled.",
            heartbeat_interval_str,
            exc_info=True,
        )
        return

    _heartbeat_stop_event.clear()
    _heartbeat_thread = threading.Thread(
        target=_heartbeat_loop,
        args=(heartbeat_file, heartbeat_interval),
        daemon=True,
    )
    _heartbeat_thread.start()


def stop_heartbeat_thread():
    global _heartbeat_thread
    if _heartbeat_thread and _heartbeat_thread.is_alive():
        logger.info("Stopping heartbeat thread...")
        _heartbeat_stop_event.set()
        _heartbeat_thread.join(timeout=5)
        if _heartbeat_thread.is_alive():
            logger.warning("Heartbeat thread did not stop in time.")
        _heartbeat_thread = None
    else:
        logger.info("Heartbeat thread not running or already stopped.")


# Message roles
MESSAGE_ROLE_USER = "user"
MESSAGE_ROLE_ASSISTANT = "assistant"

# --- Dependencies ----------------------------------------------------------
try:
    from src.memory.memory_manager import MemoryManager
    from src.datafusions.datafusion import DataFusion
except ImportError:
    import sys

    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from src.memory.memory_manager import MemoryManager
    from src.datafusions.datafusion import DataFusion


memory_manager: Optional[MemoryManager] = None
data_fusion: Optional[DataFusion] = None


def init_dependencies():
    """Initialize MemoryManager and DataFusion (idempotent)."""
    global memory_manager, data_fusion

    if memory_manager is None:
        logger.info("Initializing MemoryManager...")
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", "6379"))
        redis_password = os.getenv("REDIS_PASSWORD", None)
        redis_db = int(os.getenv("REDIS_DB", "0"))
        chat_ttl_str = os.getenv("REDIS_CHAT_HISTORY_TTL_SECONDS")
        chat_ttl = int(chat_ttl_str) if chat_ttl_str else None

        memory_manager = MemoryManager(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            password=redis_password,
            chat_history_ttl_seconds=chat_ttl,
        )
        logger.info("MemoryManager initialized.")
    else:
        logger.info("MemoryManager already initialized.")

    if data_fusion is None:
        logger.info("Initializing DataFusion...")
        data_fusion = DataFusion()
        logger.info("DataFusion initialized.")
    else:
        logger.info("DataFusion already initialized.")


def get_katana_response(history: list) -> str:
    if data_fusion is None:
        logger.error("DataFusion is not initialized.")
        raise RuntimeError("DataFusion service not available.")
    return data_fusion.get_response(history)


# Eager init so handlers never see None after import.
init_dependencies()

# --- Telegram token --------------------------------------------------------
API_TOKEN = os.getenv("KATANA_TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DRY_RUN = False
if API_TOKEN and ":" in API_TOKEN and not API_TOKEN.startswith("YOUR_"):
    logger.info("KATANA_TELEGRAM_TOKEN loaded successfully.")
    bot = telebot.TeleBot(API_TOKEN)
else:
    logger.warning(
        "KATANA_TELEGRAM_TOKEN missing or placeholder. "
        "Bot will run in dry-run mode (no Telegram polling)."
    )
    DRY_RUN = True
    bot = None  # type: ignore

if ANTHROPIC_API_KEY:
    logger.info("ANTHROPIC_API_KEY loaded.")
else:
    logger.warning("ANTHROPIC_API_KEY not found.")

if OPENAI_API_KEY:
    logger.info("OPENAI_API_KEY loaded.")
else:
    logger.warning("OPENAI_API_KEY not found.")

COMMAND_FILE_DIR = Path("commands")
COMMAND_FILE_DIR.mkdir(parents=True, exist_ok=True)


def handle_log_event(command_data, chat_id_str: str):
    logger.info("handle_log_event chat_id=%s data=%s", chat_id_str, command_data)


def handle_mind_clearing(command_data, chat_id_str: str):
    logger.info("handle_mind_clearing chat_id=%s data=%s", chat_id_str, command_data)


def handle_message_impl(message):
    chat_id_str = str(message.chat.id)
    user_message_text = message.text or ""

    current_history = memory_manager.get_history(chat_id_str)
    logger.info("History for %s: %s messages", chat_id_str, len(current_history))

    is_json_command = False
    command_data = None
    try:
        parsed_json = json.loads(user_message_text)
        required_fields = {"type": str, "module": str, "args": dict, "id": (str, int)}
        is_valid = True
        for field, expected in required_fields.items():
            if field not in parsed_json:
                is_valid = False
                break
            if field == "id":
                if not any(isinstance(parsed_json[field], t) for t in expected):
                    is_valid = False
                    break
            elif not isinstance(parsed_json[field], expected):
                is_valid = False
                break
        if is_valid:
            is_json_command = True
            command_data = parsed_json
    except json.JSONDecodeError:
        pass

    memory_manager.add_message_to_history(
        chat_id_str, {"role": MESSAGE_ROLE_USER, "content": user_message_text}
    )
    current_history.append({"role": MESSAGE_ROLE_USER, "content": user_message_text})

    if is_json_command and command_data:
        command_type = command_data.get("type")
        logger.info("JSON command type=%s chat=%s", command_type, chat_id_str)

        if command_type == "log_event":
            handle_log_event(command_data, chat_id_str)
            bot_response_text = "OK: log_event processed (stub)."
            bot.reply_to(message, bot_response_text)
            memory_manager.add_message_to_history(
                chat_id_str, {"role": MESSAGE_ROLE_ASSISTANT, "content": bot_response_text}
            )
            return
        if command_type == "mind_clearing":
            handle_mind_clearing(command_data, chat_id_str)
            memory_manager.clear_history(chat_id_str)
            bot_response_text = "OK: dialog context cleared."
            bot.reply_to(message, bot_response_text)
            memory_manager.add_message_to_history(
                chat_id_str, {"role": MESSAGE_ROLE_ASSISTANT, "content": bot_response_text}
            )
            return

        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        command_file_name = f"{timestamp_str}_{chat_id_str}.json"
        module_name = command_data.get("module", "telegram_general")
        module_command_dir = (
            COMMAND_FILE_DIR / f"telegram_mod_{module_name}"
            if module_name != "telegram_general"
            else COMMAND_FILE_DIR / "telegram_general"
        )
        module_command_dir.mkdir(parents=True, exist_ok=True)
        command_file_path = module_command_dir / command_file_name
        with open(command_file_path, "w", encoding="utf-8") as f:
            json.dump(command_data, f, ensure_ascii=False, indent=2)
        bot_response_text = f"OK: command saved as `{command_file_path}`."
        bot.reply_to(message, bot_response_text)
        memory_manager.add_message_to_history(
            chat_id_str, {"role": MESSAGE_ROLE_ASSISTANT, "content": bot_response_text}
        )
        return

    try:
        katana_response_text = get_katana_response(current_history)
        bot.reply_to(message, katana_response_text)
        memory_manager.add_message_to_history(
            chat_id_str, {"role": MESSAGE_ROLE_ASSISTANT, "content": katana_response_text}
        )
    except Exception as e:
        error_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S_%f")
        logger.error(
            "[ErrorID: %s] get_katana_response/reply failed for %s: %s",
            error_id,
            chat_id_str,
            e,
            exc_info=True,
        )
        bot.reply_to(
            message,
            f"Internal error while processing your request. Code: {error_id}",
        )


def _register_handlers(bot_instance):
    @bot_instance.message_handler(commands=["start"])
    def handle_start(message):
        chat_id_str = str(message.chat.id)
        response_text = "Привет! Я — Katana. Готов к диалогу или JSON-команде."
        bot_instance.reply_to(message, response_text)
        logger.info("/start from %s", chat_id_str)
        memory_manager.add_message_to_history(
            chat_id_str, {"role": MESSAGE_ROLE_ASSISTANT, "content": response_text}
        )

    @bot_instance.message_handler(func=lambda message: True)
    def handle_message(message):
        logger.info(
            "Message from %s (%s): %s",
            message.chat.id,
            getattr(message.from_user, "username", None),
            message.text,
        )
        try:
            handle_message_impl(message)
        except Exception as e:
            error_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S_%f")
            logger.error(
                "[ErrorID: %s] Unhandled in handle_message for %s: %s",
                error_id,
                message.chat.id,
                e,
                exc_info=True,
            )
            try:
                bot_instance.reply_to(
                    message,
                    f"Unexpected error. Code: {error_id}",
                )
            except Exception as ex_reply:
                logger.error(
                    "[ErrorID: %s] Failed to send error reply: %s",
                    error_id,
                    ex_reply,
                    exc_info=True,
                )


if bot is not None:
    _register_handlers(bot)


def run_polling():
    """Start Telegram polling. No-op in dry-run."""
    if bot is None:
        logger.error(
            "Cannot start polling: no valid KATANA_TELEGRAM_TOKEN. "
            "Set it in .env and restart."
        )
        return
    logger.info("Starting bot polling (none_stop=True)...")
    bot.polling(none_stop=True)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    start_heartbeat_thread()
    try:
        run_polling()
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        stop_heartbeat_thread()
        logger.info("Katana bot stopped.")
