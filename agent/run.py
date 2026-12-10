"""Launcher for the PM agent. Today it only runs a health check.

    python agent/run.py --check                    # settings, library folder, search
    python agent/run.py --check "When do you sell?" # also prints the top passages for a question
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, 'pipeline'))
try:
    sys.stdout.reconfigure(encoding='utf-8')   # Windows terminals can choke on curly quotes otherwise
except AttributeError:
    pass

import yaml  # noqa: E402
from settings import library_root, source_folder  # noqa: E402


def ok(flag, msg):
    print(('  OK   ' if flag else '  MISSING ') + msg)
    return flag


def check(question=None):
    print('PM agent health check (the agent itself is not built yet)\n')
    schema = yaml.safe_load(open(os.path.join(REPO, 'agent', 'schema.yaml'), encoding='utf-8'))
    ok(True, f"agent/schema.yaml loads (status: {schema['agent']['status']})")
    ok(os.path.isdir(library_root()), f"library folder: {library_root()}")
    folder = source_folder('interviews')
    n = len([f for f in os.listdir(folder) if f.endswith('.txt')]) if os.path.isdir(folder) else 0
    ok(n > 0, f"interviews folder has {n} .txt files")
    key = bool(os.environ.get('ANTHROPIC_API_KEY'))
    print(f"  {'OK  ' if key else 'INFO'}  ANTHROPIC_API_KEY {'set' if key else 'not set (only needed for answers, not search)'}")
    from agent.tools import search_library
    if not ok(os.path.exists(search_library.DEFAULT_CHUNKS), 'chunks_all34.json built (python pipeline/chunk.py chunks_all34.json)'):
        return
    chunks = search_library.load_chunks()
    print(f"  OK   {len(chunks)} chunks load")
    if question:
        print(f'\nTop passages for: "{question}"')
        for p in search_library.search(question, chunks):
            print(f"  {p['score']:>5}  {', '.join(p['chunk_ids'])}  {p['source']}")


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--check']
    if '--check' not in sys.argv:
        sys.exit('Only --check works today. The agent loop is not built yet (see agent/README.md).')
    check(args[0] if args else None)
