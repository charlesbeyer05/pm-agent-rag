"""Memory interface — NOT BUILT. The agent will call only these three functions,
so the storage behind them (JSON files, SQLite, an MCP memory server) can change freely."""


def remember(kind: str, text: str) -> None:
    raise NotImplementedError("Memory is not built yet. See agent/memory/README.md")


def recall(query: str, kind: str | None = None) -> list[str]:
    raise NotImplementedError("Memory is not built yet. See agent/memory/README.md")


def forget(entry_id: str) -> None:
    raise NotImplementedError("Memory is not built yet. See agent/memory/README.md")
