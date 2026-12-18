# Contributing — fix the stubs

This project is intentionally incomplete. The philosophy is public; the gaps are listed so you can pick one and close it.

## Before you start

```bash
git clone https://github.com/algoritmo911/katana-ai.git
cd katana-ai && git checkout working
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: KATANA_TELEGRAM_TOKEN, OPENAI/ANTHROPIC keys, Redis
python run_bot_locally.py   # must still exit cleanly in dry-run
```

Open a PR **against `working`**. Do not target `main` until `working` is stable.

## Stub backlog (priority order)

### P0 — make the public surface honest and useful

| ID | Where | What to do |
|---|---|---|
| P0-1 | `src/datafusions/datafusion.py` | If `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` is set, call the real provider; else keep stub. |
| P0-2 | `sc/services/ku_generator.py` | Replace `MockOpenAIAPI` with real client when key present; keep mock for tests. |
| P0-3 | `sc/models.py` | Real entropy estimate (not `len(data)`); document the formula. |
| P0-4 | `sc/api/*` | Merge knowledge + graph into one FastAPI app under `sc/api/app.py` with routers. |

### P1 — persistence

| ID | Where | What to do |
|---|---|---|
| P1-1 | `sc/api/knowledge.py` | Replace in-memory `knowledge_units_db` with SQLite/Postgres/Redis. |
| P1-2 | `sc/services/ku_graph.py` | Persist edges; optional NetworkX or similar. |
| P1-3 | `src/memory/` | Optional sync of important chat turns into KU store. |

### P2 — agent & ledger

| ID | Where | What to do |
|---|---|---|
| P2-1 | feature branches + Jules patches | Extract SC Ledger / Exoskeleton into `sc/ledger/` without breaking bot. |
| P2-2 | `src/orchestrator/` | Document task format; make one end-to-end round testable without Telegram. |
| P2-3 | bot commands | Map slash/JSON commands to KU create + graph link. |

### P3 — long-term memory & truth

| ID | | |
|---|---|---|
| P3-1 | neurovault / mnemosyne branches | Propose minimal interface (`store`, `search`, `link`) and a first implementation. |
| P3-2 | embeddings | Pluggable embedder; store vectors next to KUs. |
| P3-3 | truth scoring | Explicit, testable score on a KU or edge (even if heuristic). |

## PR rules

1. `python run_bot_locally.py` must still work (dry-run ok).
2. Add or update a test for the stub you replace.
3. One concern per PR when possible.
4. Link the backlog ID in the PR title, e.g. `P0-1: real OpenAI path in DataFusion`.

## Code of collaboration

- Argue with the architecture in issues; don't silently fork the philosophy.
- Prefer small, reversible steps over rewrites of the whole tree.
- Secrets never in the repo. Rotate anything found in old Jules exports.
