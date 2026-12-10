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
| `config.yaml` | Every tunable setting (chunk sizes, lens threshold, retrieval sizes, targets) |
| `taxonomy.yaml` | The label menu, versioned |
| `pipeline/extract.py` | Pull plain text out of a .docx |
| `pipeline/split.py` | Split the master document on its `===== FILE:` lines into one file per interview |
| `pipeline/verify.py`, `contain.py` | Prove split files match their originals word for word |
| `pipeline/dupes.py` | Find repeated passages and unnamed speaker turns |
| `pipeline/inventory.py` | Build the inventory spreadsheet |
| `pipeline/chunk.py` | Cut interviews into Q&A chunks with neighbor links |
| `pipeline/build_review.py` | Check evidence quotes and build the human review spreadsheet |
| `tags/` | Tag files (pilot: 3 interviews, 88 chunks; v2 = after first spot check) |
| `data/` | Transcripts go here locally; not committed (see `data/README.md`) |

## Quick start

```
pip install -r requirements.txt
python pipeline/chunk.py chunks.json "TANGEN,G&D" data/interviews/*.txt
python pipeline/build_review.py chunks.json tags/pilot_tags_v1.txt review.xlsx
```

Note: `chunk.py` takes the interviewer labels used in the files (e.g. `TANGEN` for In Good Company,
`G&D` for Graham & Doddsville). Masters in Business files need extra handling: three of them mark turns as
`[Speaker Changed]` instead of by name.

## Status (2026-12-08)

- Done: 34 interviews split and verified; pilot of 3 interviews chunked and tagged (88 chunks, all quotes verified).
- Spot check 1 (taxonomy v1): 21/40 agreement. Taxonomy v2 adds a Universal lens, trading_technicals, portfolio_management and tighter definitions. Spot check 2 (20 new chunks) pending.
- Library: 34 interviews and 74 investor letters collected; textbooks and academic papers to come.
- Next: letter chunker (boilerplate removal), embeddings, Qdrant, retrieval with reranking, citation checker, test questions.

## First test: ask the 34 interviews one question

```
git checkout first-question-test
pip install -r requirements.txt
python pipeline/chunk.py chunks_all34.json                      # 866 chunks from library.root in config.yaml
python pipeline/ask.py chunks_all34.json "When should you sell a position?"            # search only, no key
python pipeline/ask.py chunks_all34.json "When should you sell a position?" --answer   # + cited answer from Claude
```
`--answer` needs Claude API credentials: `ant auth login` (or set ANTHROPIC_API_KEY).
This is keyword search only (rung 1 of the eval ladder): no vectors, tags, reranker or Qdrant yet.

## Review sheet v3 (simple format)
```
python pipeline/build_review_simple.py chunks_all34.json "Pilot tag review v3.xlsx" tags/review_v3_new_tags.txt tags/pilot_tags_v2.txt --ids $(cat tags/review_v3_ids.txt)
```
