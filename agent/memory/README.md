# Memory — design notes (nothing built)

What "memory" could mean for the PM agent. Pick one, build it, and test it against no memory.

| Option | What it remembers | Good for | Risk |
|---|---|---|---|
| Conversation history | The current chat only | Follow-up questions | Long chats get expensive |
| User profile | Your preferences (format, strategies you care about) | Fewer repeated instructions | Stale preferences |
| Decision log | Past questions, answers and which sources were used | "What did we say about X last week?" | Old answers treated as library sources |
| Positions / watchlist | Names you hold or follow | Context for every answer | Needs updating; must be dated |

Rules if built: memory is never cited as a source (only the library is), every entry is dated,
and you can read and delete everything it stores (plain files in `memory/store/`, not hidden).

`store.py` holds the interface the agent will call; it does nothing yet.
