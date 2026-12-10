# agent/ — the Portfolio Manager agent (shell only)

Nothing in this folder is finished. It is a labelled set of empty rooms so the agent can be built
one piece at a time, in the same VS Code window as the RAG pipeline. Every file says what it will hold,
what has been decided, and what is still open.

| File | What goes here | Status |
|---|---|---|
| `schema.yaml` | The agent's definition in one place: role, model, which search profile it uses, its tools, memory and MCP servers. The code will read this file, so changing the agent should mostly mean editing here. | Draft, placeholders |
| `persona.md` | Who the agent is and how it talks (experienced PM, value tilt for now). Becomes the system prompt. | Outline |
| `constraints.md` | The rules it must never break (citations, no averaging disagreements, numbers in code, dated views...). | Outline of decided rules + open questions |
| `loop.py` | The agent loop: take a question, decide whether to search, read results, answer, check citations. | Empty, raises "not built yet" |
| `tools/search_library.py` | The bridge from the agent to the RAG pipeline (`pipeline/ask.py`). The only piece that runs today. | Thin adapter, retrieval only |
| `memory/` | What the agent remembers between conversations. | Interface only, design options listed |
| `mcp/` | Outside tools reached through MCP servers (e.g. Qdrant search, Bloomberg-style data later). | Placeholder config |
| `run.py` | Launcher. Today it only runs a health check: settings load, library folder found, search works. | Check mode only |

The rest of the research desk (Thesis Architect, Macro Strategist, Fundamental Analyst, Data Analyst,
Devil's Advocate) will copy this same layout once the PM agent's shape settles. Their search profiles
already exist in `config.yaml` under `agents:`.

## Build order (suggested, change freely)

1. Settle the RAG pipeline (tags, embeddings, reranker) — measured with `evals/`.
2. Write `constraints.md` and `persona.md` for real.
3. Build `loop.py` against `tools/search_library.py`.
4. Control test: same questions with and without the library (`evals/README.md`).
5. Add memory, then MCP, each with its own before/after test.
