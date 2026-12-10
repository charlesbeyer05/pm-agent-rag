# Design notes

Each section says what we chose, why, and what could fool us.

## Source files

- One UTF-8 .txt per interview with a standard header. 34 files, about 251k words.
- 26 files were checked word for word against earlier standalone copies, and 4 paragraph by paragraph
  against the original Word document. Nothing was changed except inserted headers.
- Masters in Business dates were filled in by matching opening lines to the published transcripts
  on ritholtz.com. Sandler and Balyasny have the month only.
- **Could fool us:** Fogarty & Nichols repeats one Q&A (~420 words), so de-duplicate. Graham & Doddsville
  extraction cut some sentences mid-thought (seen twice in Rosenblum), so scan all 19 before the full run.
  Einhorn, Sandler and Balyasny label turns `[Speaker Changed]`, so infer speakers by alternation and exclude
  low-confidence turns so a host's question is never quoted as the guest's view.

## Chunking

- Unit: one interviewer question plus the full answer. Bounds of 120 to 650 words (`config.yaml`).
- Too small loses the reasoning. Too big makes the vector an average of several topics that matches nothing well.
- Short back-channel turns ("Yeah.", "Mm.") don't start a new chunk.
- Classic overlap is used only when a long answer is split: the next part repeats the last 2 sentences.
- Pilot: 88 chunks, median 197 words, middle half 150 to 261.

## Tagging

- Fixed, versioned label menu (`taxonomy.yaml`). Strategy relevance is scored 0-3, not a single label,
  so one chunk can serve several specialist agents (lens = score >= 2).
- Every tag set carries an evidence quote that code checks against the chunk. In the pilot, 4 of 88 first
  failed: 3 were curly vs straight apostrophes, and 1 was a real misalignment after re-chunking.
- Human check: a 40-chunk random spot check, with 85%+ agreement required before tagging the full library.
- **Could fool us:** each pilot lens leaned on one voice (Macro 21/25 Druckenmiller, Credit 14/14 Marks,
  Quality 13/13 Rosenblum). Volatility and Event/Activist had zero chunks.

## Contradictions

- Never merged or averaged. Each chunk keeps its speaker, date and conditions (horizon, asset class).
- Example: Marks says macro forecasts are "not right consistently enough to follow". Druckenmiller trades
  macro on 6-24 month views. Both stay in, and the conditions explain when each applies.

## Embeddings

- Transformer embedding model (Voyage finance model or open-source BGE), not GloVe. GloVe gives each word one
  fixed vector and averages them, which loses context ("short bonds" vs "short horizon"), word order and
  negation, and has no post-2014 vocabulary.
- Contextual retrieval: prepend one line (speaker, venue, date, what is being discussed) to each chunk before embedding.
- BM25 keyword search runs alongside the vectors for exact names, tickers and terms.

## Retrieval

1. Hybrid search over core chunks: ~50 candidates.
2. Rerank and keep 8.
3. Apply the per-speaker cap after reranking, so the reranker can't undo diversity.
4. Collapse adjacent hits into one passage (one slot, one vote).
5. Neighbor expansion: attach the previous and next chunk as context, only if they share a topic, at most once
   each by chunk ID. Neighbors are never ranked, counted toward caps, or cited as separate sources.
- **Could fool us:** overlap and neighbors can double count a speaker. A code check requires zero repeated
  text in the agent's context.

## Citations

- Retrieved passages are passed to Claude as search-result blocks, so citations return exact text pulled
  from the source instead of written by the model.
- Every sentence is labeled sourced, inference (listing the sources it rests on) or not in library.
- A second model pass checks that each cited passage supports its sentence (catches a real quote attached
  to a claim it doesn't prove).
- Phoenix logs question, retrieved IDs, reranker scores, citations and check results. Outputs end with a Sources list.
- **Could fool us:** a citation isn't the same as being right. Dated views show their date, and secondary
  sources (e.g. the Hedgefund Alpha summary) are labeled secondary.

## Evaluation

- About 25 test questions with known correct chunks.
- Ladder: keyword only, vectors only, hybrid, hybrid + rerank. A layer stays only if it raises the top-5 hit rate.
- Targets: citation coverage 100%, citation support 95%+, repeated text in context 0.

## Research library layout (added 2026-12-08)

One library, four source types, each in its own subfolder with its own chunker:

| Folder | Chunked by | Notes |
|---|---|---|
| `01 Interviews` | question + answer | 34 files; war stories get case fields (trigger, variant view, catalyst, sizing, exit) |
| `02 Letters` | section heading | 74 letters; strip repeated disclaimers and performance tables (~10% of words), rejoin PDF line wraps, drop chart axis labels |
| `03 Textbooks/<niche>` | chapter > section | Formulas often extract badly from PDFs; flag sections where math is lost instead of chunking garbage |
| `04 Academic papers/<niche>` | paper section (abstract, data, method, results, robustness) | Header must carry sample period, data source, method, replication status |

The root folder path lives in `config.yaml` (`library.root`). Renaming the folder means editing that one line.
Today the local folder is `pm_agent_training_data`, with interviews in `Interviews split 2026-12-06` and letters in
`Investor letters 2026-12-07`; moving them into the numbered subfolders is optional and only needs `library.sources` updated.

## Agents and search profiles (added 2026-12-08)

Every agent searches the same index. What differs is which strategy lenses it sees and how much each source type counts
(`config.yaml` > `agents`).

- **PM agent** sees everything but is practitioner-first: interviews and letters at full weight, textbooks and papers
  at 0.6, and at most 2 academic passages among the 8 it reads. It should sound like a PM, with academic backing in
  the background.
- **Specialist agents** (Macro Strategist, Fundamental Analyst) flip that: textbooks and papers weighted up, interviews down,
  and they only see their own lenses plus Universal.
- **Thesis Architect** leans on war stories and pitches (how ideas started). **Devil's Advocate** leans on risk, selling and
  cycle material.
- **Data Analyst** (new) searches only textbooks and papers in econometrics, statistics, empirical finance and quant methods.
  For every paper it cites, it must state the sample period, the data source and whether the result has been replicated,
  and it runs every number in code rather than estimating in prose.

How the weights work: after reranking, each passage's score is multiplied by its source weight, then caps are applied.
Weights are starting guesses. Each agent gets its own test questions, and a weight stays only if it raises that agent's hit rate.

**Could fool us:**
- **Weights hide gaps.** If the PM agent caps academics at 2, it can't tell whether the academic evidence disagrees with the
  practitioners. Fix: the citation checker flags any answer where a capped-out academic passage scored higher than a kept one.
- **Replication status is often unknown.** Many finance anomalies fail to replicate out of sample. "Unknown" must be shown,
  never treated as "replicated".
- **Sample period drives results.** A factor tested 1963-1990 may not hold after its publication. The Data Analyst states
  the period and whether the result held up after the paper came out.
- **Textbook math.** PDF extraction often mangles formulas; those sections are flagged and the agent is told the formula is missing.
