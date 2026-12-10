# evals/ — control-group tests, stage by stage

Each change to the pipeline or the agent is tested against a control: the same questions, with and
without the change, everything else held fixed. Nothing here runs yet; this is the plan.

| Stage | Test | Control | What we measure |
|---|---|---|---|
| Retrieval rung 1 | BM25 keyword search (`pipeline/ask.py`) | — (baseline) | Do the right passages appear in the top 8? |
| Retrieval rungs 2-4 | vectors, hybrid, hybrid + reranker | the rung below | Hit rate on `questions.yaml` |
| Agent | PM agent with the library | same model and persona, no library | Citations, quotes verified in library, disagreements shown |
| Memory | with memory | without | Follow-up accuracy, no memory cited as a source |
| MCP tools | with a server | without | Task success, cost |

**Could fool us:** judging answers while knowing which one used the library. Score the agent stage blind
(shuffle the two answers as A/B and keep the key in a separate file).
