# MCP — placeholder

MCP (Model Context Protocol) lets the agent use outside tools through a standard plug, without writing
custom code for each one. Nothing is connected yet.

Candidates (none chosen):
- **Qdrant MCP server** — once chunks are embedded in Qdrant, the agent searches through it directly.
  Already in the plan.
- **Memory server** — an alternative to building `agent/memory/` ourselves.
- **Market data** — prices or fundamentals (Bloomberg exports via a file-reading server to start).

Each server gets an entry in `servers.yaml`, and each one gets a before/after test in `evals/`.
