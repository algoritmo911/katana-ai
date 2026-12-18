# Katana — working branch

Дата: 2026-12-18  
Цель: один runnable end-to-end контур. Недостатки чиним по ходу. История — в GitHub.

## Что сейчас работает

| Компонент | Состояние |
|---|---|
| Telegram bot (`bot/katana_bot.py`) | Запускается, отвечает, не падает без Redis/NLP-ключей |
| `run_bot_locally.py` | Точка входа |
| MemoryManager | Redis primary + **in-memory fallback** |
| DataFusion | **Stub NLP** — осмысленный ответ без внешних API |
| JSON-команды | log_event / mind_clearing / сохранение файла |
| systemd + logrotate + heartbeat | Шаблоны в `deploy/` |
| CI | `.github/workflows/ci.yml` на `dev`/`main` |

## Как запустить

```bash
git clone https://github.com/algoritmo911/katana-ai.git
cd katana-ai
git checkout working
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Впиши KATANA_TELEGRAM_TOKEN (обязательно для живого Telegram)
python run_bot_locally.py
```

Без токена бот стартует в dry-run (логирует, polling не поднимает).  
Без Redis — история живёт в памяти процесса.

## Что намеренно отложено (не блокирует запуск)

1. Реальные NLP-провайдеры (Anthropic/OpenAI) поверх DataFusion  
2. SC Ledger / Katana Exoskeleton — куски в других ветках и патчах Jules  
3. neurovault / mnemosyne как backbone памяти  
4. Слияние 191 feature-веток (история сохранена, код не потерян)  
5. Второй аккаунт (AWAITING_USER_FEEDBACK) — отдельный трек

## Правила этой ветки

- Любое изменение должно оставлять `python run_bot_locally.py` работоспособным.  
- Новые фичи — через graceful degradation (нет ключа / нет Redis → stub, не crash).  
- Крупные куски из старых веток подключаем **по одному** и только после smoke-теста бота.  
- В `main` ничего не мержим, пока `working` стабильно отвечает в Telegram.

## Следующие шаги (порядок)

1. ~~Сделать runnable контур~~ ← сейчас  
2. Подключить реальный NLP при наличии ключей (fallback на stub)  
3. Вытащить из feature-веток самый зрелый SC Ledger / Exoskeleton  
4. Подключить memory/notes pipeline (sapiens_notes / neurovault)  
5. Чистка: удалить/архивировать дубли scheduled-веток после извлечения полезного кода
