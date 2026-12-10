# pm-agent-rag

A retrieval pipeline over one research library (investor interviews, investor letters, textbooks and academic papers)
that serves a Portfolio Manager agent and its specialist subagents, with every statement cited.
Each agent searches the same library with its own profile (see `config.yaml` > `agents`).

The agent should advise from what these investors actually said, not from Claude's general knowledge,
and it should show where sources disagree instead of averaging them.

## How it works, in plain English

1. **Split** – one text file per interview, each with a standard header (speaker, venue, date, link).
2. **Chunk** – cut each interview into question-and-answer exchanges of about 120 to 650 words.
3. **Tag** – label every chunk from a fixed menu (`taxonomy.yaml`): a 0-3 score per strategy, topics,
   type (principle, war story, dated market view...), and the conditions it applies to. Every tag must quote
   the chunk word for word, and code checks the quote.
4. **Embed and index** – turn each chunk into a vector and store it in Qdrant with its tags. *(next stage)*
5. **Retrieve** – hybrid search (vectors + keywords + strategy filters) pulls ~50 candidates, a reranker keeps
   the best 8, then a per-speaker cap is applied and neighboring chunks are attached as context. *(next stage)*
6. **Answer with citations** – every sentence is labeled sourced, inference (with the sources it rests on) or
   not in library, and a checker confirms each citation supports its sentence. Phoenix logs every step. *(next stage)*
7. **Evaluate** – a fixed set of test questions measures whether each layer actually helps. *(next stage)*

See `docs/design.md` for why each choice was made and what could fool us.

## Layout

| Path | What it is |
|---|---|
| `config.yaml` | Every tunable pipeline setting (library folder, chunk sizes, retrieval sizes, per-agent search profiles) |
| `taxonomy.yaml` | The label menu, versioned |
| `pipeline/` | **The RAG pipeline (working).** `settings.py` loads config + `.env`; `chunk.py` cuts interviews into Q&A chunks; `ask.py` searches them (BM25 today); the rest split, verify and review the source files |
| `agent/` | **The PM agent (empty shell).** Definition (`schema.yaml`), persona, constraints, loop, tools, memory, MCP. See `agent/README.md` |
| `evals/` | Control-group test plan and test questions (not running yet) |
| `tags/` | Tag files (pilot: 3 interviews, 88 chunks; v2 = after first spot check) |
| `docs/` | `design.md` (why each choice), `SETUP_WINDOWS.md` (install and run) |
| `.vscode/` | One-click run entries (F5) and interpreter settings |
| `data/` | Transcripts stay out of git; the library lives in the folder set by `LIBRARY_ROOT` |

**Setup on Windows:** see `docs/SETUP_WINDOWS.md`.

## Quick start

```
pip install -r requirements.txt
python pipeline/chunk.py chunks.json "TANGEN,G&D" data/interviews/*.txt
python pipeline/build_review.py chunks.json tags/pilot_tags_v1.txt review.xlsx
```

Note: `chunk.py` takes the interviewer labels used in the files (e.g. `TANGEN` for In Good Company,
`G&D` for Graham & Doddsville). Masters in Business files need extra handling: three of them mark turns as
`[Speaker Changed]` instead of by name.

## Status (2026-12-10)

- Agent: shell only (`agent/`). Nothing decided is coded; only the search bridge runs.
- Done: 34 interviews split and verified; pilot of 3 interviews chunked and tagged (88 chunks, all quotes verified).
- Spot check 1 (taxonomy v1): 21/40 agreement. Taxonomy v2 adds a Universal lens, trading_technicals, portfolio_management and tighter definitions. Spot check 2 (20 new chunks) pending.
- Library: 34 interviews and 74 investor letters collected; textbooks and academic papers to come.
- Next: letter chunker (boilerplate removal), embeddings, Qdrant, retrieval with reranking, citation checker, test questions.

## First test: ask the 34 interviews one question

```
pip install -r requirements.txt
python pipeline/chunk.py chunks_all34.json                      # 866 chunks from library.root in config.yaml
python pipeline/ask.py chunks_all34.json "When should you sell a position?"            # search only, no key
python pipeline/ask.py chunks_all34.json "When should you sell a position?" --answer   # + cited answer from Claude
```
`--answer` needs Claude API credentials: `ant auth login` (or set ANTHROPIC_API_KEY).
This is keyword search only (rung 1 of the eval ladder): no vectors, tags, reranker or Qdrant yet.
