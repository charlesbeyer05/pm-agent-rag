"""The PM agent loop — NOT BUILT YET.

Planned steps (each will become a function, tested on its own):
  1. load_definition()  read agent/schema.yaml, persona.md, constraints.md
  2. plan(question)     decide whether to search and with what keywords
  3. search(...)        call agent/tools/search_library.py (the RAG pipeline)
  4. answer(...)        call the model with the passages as citable search results
  5. check(...)         every sentence labelled? every citation supports its sentence?
  6. remember(...)      optional, once agent/memory exists
"""


def run(question: str) -> str:
    raise NotImplementedError("The agent loop is not built yet. See agent/README.md for the build order.")
