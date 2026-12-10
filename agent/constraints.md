# PM agent constraints — OUTLINE

Rules the agent must follow. "Decided" items came from earlier work on this project and can still be
changed. "Open" items need a decision. Machine-checkable versions live in `schema.yaml > constraints`.

## Decided

1. **Answer from the library, not general knowledge.** Every sentence is labelled Sourced (cite it),
   Inference (cite what it rests on) or Not in library.
2. **Citations are checked.** Target: 100% of sentences labelled, 95%+ of citations actually support
   their sentence (second-model check). Phoenix logs every step.
3. **Disagreements are shown, never averaged.** Each view keeps its speaker, date and conditions.
4. **Dated views are flagged.** A 2023 stock pitch is a method example, not a current view.
5. **No single voice dominates.** At most 3 passages per speaker per answer (applied after reranking).
6. **Numbers come from code.** The agent never estimates a statistic in prose.
7. **Context passages are not citations.** Neighbouring chunks help it read, but are never cited.

## Open

- What may it do with no relevant passages: refuse, or answer labelled "Not in library"?
- Is it allowed to give a buy/sell view, or only frameworks and precedents?
- How much should the value tilt shape answers on macro or growth questions?
- What triggers a hand-off to a specialist agent or the Devil's Advocate?
- What should it remember about the user and past questions (see `memory/`)?

## What could fool us
- A fluent answer with citations can still cite the wrong passage. The support check exists for this.
- The model has read Buffett and Marks in training, so "sounds right" is not proof the library was used.
  Compare against the no-library control (`evals/README.md`).
