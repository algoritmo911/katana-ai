# Sapiens · Katana — Philosophy

> Knowledge is the only asset that multiplies when shared.  
> One person — one coin. Value is earned by contribution, not by minting.

This repository is the **public skeleton** of that idea.

## The thesis in one page

### 1. Sapiens Coin (SC)

- **1 coin per human.** Not mined, not sold at ICO. Issued once, bound to a person.
- The coin does not grow by inflation. It grows by **knowledge units (KU)** that the person contributes and that others reuse.
- A KU is a discrete, linkable piece of knowledge: text, model, protocol, measurement, decision.  
  See `sc/models.py` → `KnowledgeUnit`.

### 2. Value = contribution graph

- KUs form a directed weighted graph (`sc/services/ku_graph.py`).
- Weight ≈ relevance / reuse / verified truth.
- Local economies (cities, DAOs, labs) can run their own ledgers on top of the same KU graph — “local coins” backed by the same knowledge base.

### 3. Katana is the agent skeleton

- Katana is not a chatbot product. It is the **exoskeleton** that:
  - talks to humans (Telegram today),
  - holds short-term memory,
  - routes work to specialists (orchestrator / agents),
  - writes and reads KUs,
  - keeps itself alive (heartbeat, self-heal stubs).
- The bot in `bot/` is the first public surface. Everything else hangs off it.

### 4. Memory is a factory, not a log

- Short-term: chat history (`src/memory/`).
- Long-term: neurovault / mnemosyne (still mostly in side branches and Jules patches).
- The goal: every useful interaction becomes a KU or strengthens an edge in the graph.

### 5. Truth is operational

- “Truth Detector”, embeddings, agent-router — attempts to score claims and route them.
- Stubs exist. The philosophy says: **prefer verifiable, linkable claims over slogans.**

### 6. What this repo is *not*

- Not a finished product.
- Not a token sale.
- Not a claim that quantum / VR layers already work.

It **is** a place where the architecture is stated in code and docs so that others can harden the stubs without losing the story.

## How to read the code

| Layer | Path | Status |
|---|---|---|
| Philosophy & map | `PHILOSOPHY.md`, `ARCHITECTURE.md` | written |
| Knowledge core | `sc/` | runnable stubs + APIs |
| Agent surface | `bot/`, `run_bot_locally.py` | runnable Telegram bot |
| Short-term memory | `src/memory/` | Redis + in-memory fallback |
| NLP facade | `src/datafusions/` | stub (ready for real providers) |
| Orchestrator | `src/orchestrator/`, `main.py` | early |
| Long-term memory / VR | other branches + Jules archive | not merged yet |

## Invitation

If you share the thesis — fork, open issues, replace stubs with real implementations.  
The backlog of intentional gaps is in `CONTRIBUTING.md`.
