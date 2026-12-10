"""Bridge from the agent to the RAG pipeline.

This is the one piece of the agent that runs today. It does no AI: it only calls the pipeline's
search (pipeline/ask.py) and returns the passages, so the agent and the pipeline can change separately.
If retrieval changes (vectors, reranker, Qdrant), only pipeline/ code changes; this file keeps the same shape.
"""
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'pipeline'))

import ask  # noqa: E402  (pipeline/ask.py)
from settings import CFG  # noqa: E402

DEFAULT_CHUNKS = os.path.join(REPO, 'chunks_all34.json')


def load_chunks(path=DEFAULT_CHUNKS):
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found. Build it first: python pipeline/chunk.py chunks_all34.json")
    return json.load(open(path, encoding='utf-8'))


def search(question, chunks=None):
    """Return a list of passages: {'chunk_ids', 'source', 'score', 'text', 'context_before', 'context_after'}."""
    chunks = chunks if chunks is not None else load_chunks()
    out = []
    for p in ask.retrieve(chunks, question):
        out.append({
            'chunk_ids': [h['chunk_id'] for h in p['hits']],
            'source': p['hits'][0]['source'],
            'score': round(p['score'], 2),
            'text': '\n\n'.join(ask.text_of(h) for h in p['hits']),
            'context_before': ask.text_of(p['before']) if 'before' in p else None,   # never cite
            'context_after': ask.text_of(p['after']) if 'after' in p else None,      # never cite
        })
    return out


# TODO (when loop.py is built): the tool definition the model sees, e.g.
# TOOL = {"name": "search_library", "description": "...", "input_schema": {...}}
