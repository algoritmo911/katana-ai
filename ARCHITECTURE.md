# Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Human interfaces                    │
│         Telegram bot  ·  (future: CLI / web / VR)        │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│                     Katana core                         │
│  bot/katana_bot.py  ·  command router  ·  heartbeat     │
│  short-term memory (src/memory)  ·  DataFusion (NLP)    │
└───────────────┬─────────────────────────┬───────────────┘
                │                         │
┌───────────────▼───────────────┐  ┌──────▼──────────────────┐
│     Agents / Orchestrator     │  │   Sapiens Coin (sc/)     │
│  src/orchestrator             │  │  KnowledgeUnit           │
│  src/agents                   │  │  KU graph · generator    │
│  task rounds, specialists     │  │  FlowShield · APIs       │
└───────────────────────────────┘  └──────────┬───────────────┘
                                              │
                               ┌──────────────▼───────────────┐
                               │  Long-term memory (planned)  │
                               │  neurovault · mnemosyne      │
                               │  embeddings · truth scores   │
                               └──────────────────────────────┘
```

## Runtime paths (today)

1. **Chat path**  
   Telegram → `handle_message` → MemoryManager history → DataFusion stub → reply → history.

2. **Knowledge path**  
   HTTP → `sc/api/knowledge.py` → FlowShield → `generate_ku_from_prompt` → in-memory KU store.  
   HTTP → `sc/api/graph.py` → `ku_graph.add_link`.

3. **Orchestrator path**  
   `main.py` → TaskOrchestrator + JuliusAgent + FastAPI status (early).

## Design rules

1. **Graceful degradation.** Missing Redis, missing LLM keys, missing token → warn and continue with stubs. Never hard-crash the public surface.
2. **One story.** New modules must map to a box on the diagram above or update the diagram.
3. **History stays on GitHub.** Feature experiments live in branches; `working` only accepts pieces that keep the bot + SC APIs runnable.
4. **Stubs are labelled.** Prefer `NotImplementedError` or an explicit "stub" response over silent fake success.
