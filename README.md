# Katana · Sapiens

**Public working tree of the Sapiens Coin / Katana architecture.**

One person — one coin. Value comes from knowledge contributed and reused.  
Katana is the agent exoskeleton; SC is the knowledge economy; memory is the factory.

> Branch **`working`** is the only branch intended for newcomers.  
> `main` is still nearly empty by design — history lives in feature branches and is being folded in carefully.

## Read first

- [PHILOSOPHY.md](PHILOSOPHY.md) — the thesis
- [ARCHITECTURE.md](ARCHITECTURE.md) — layers and runtime paths
- [CONTRIBUTING.md](CONTRIBUTING.md) — stub backlog (fix these)
- [WORKING.md](WORKING.md) — current operational status

## Quick start

```bash
git clone https://github.com/algoritmo911/katana-ai.git
cd katana-ai
git checkout working
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# optional: KATANA_TELEGRAM_TOKEN, OPENAI_API_KEY, ANTHROPIC_API_KEY, Redis
python run_bot_locally.py
```

Without a Telegram token the process starts in **dry-run** (dependencies up, no polling).

### SC knowledge API (optional)

```bash
# from repo root, with dependencies installed
uvicorn sc.api.knowledge:app --reload --port 8000
# POST /api/knowledge/units  {"prompt": "...", "context": {}}
```

## What's solid vs stub

| Piece | State |
|---|---|
| Telegram bot + memory fallback | runnable |
| KnowledgeUnit model + KU graph + generator | runnable stubs |
| FlowShield rate limit | simple threshold |
| DataFusion NLP | stub (keys → real is P0-1) |
| Ledger / Exoskeleton / neurovault | not merged yet |

## License

See repository license files. SC modules originated under MIT in `algoritmo911/SC`.
