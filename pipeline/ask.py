"""Ask the interview library one question (first, simplest version of the RAG pipeline).

Usage:
    python pipeline/ask.py CHUNKS.json "your question"            # retrieval only, no key needed
    python pipeline/ask.py CHUNKS.json "your question" --answer   # also asks Claude, with citations

Make CHUNKS.json first with:  python pipeline/chunk.py CHUNKS.json

What it does today (rung 1 of the evaluation ladder: keyword search only):
  1. Scores every chunk against the question with BM25 keyword search (pure Python).
  2. Keeps the top `retrieval.candidates` (50), then applies the per-speaker cap
     (`max_chunks_per_speaker`, 3) and keeps `rerank_keep` (8). No reranker yet.
  3. Merges hits that sit next to each other in the same interview into one passage.
  4. Adds the previous/next chunk as CONTEXT ONLY when it shares a question word;
     context is never ranked, counted toward the 8, or cited, and no chunk appears twice.
  5. Prints the passages with chunk IDs, speaker, venue, date and URL.
  6. With --answer: sends the passages to Claude as search results with citations on,
     and prints every sentence with its label (Sourced / Inference / Not in library)
     and the chunk IDs it cites.

Not here yet (so do not judge RAG on this alone): vector embeddings, tags/lens
filters, reranker, Qdrant, Phoenix, the second-model support check.
"""
import json, math, os, re, sys, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settings import CFG, source_folder
R = CFG.get('retrieval', {})
CANDIDATES = R.get('candidates', 50)
KEEP = R.get('rerank_keep', 8)
CAP = R.get('max_chunks_per_speaker', 3)
MODEL = CFG.get('model', {}).get('answer', 'claude-opus-5-5') if isinstance(CFG.get('model'), dict) else 'claude-opus-5-5'

STOP = set("""a an the and or but if of to in on at for with by from as is are was were be been being it its this
that these those i you he she we they me him her us them my your his our their what which who whom how why when where
do does did done have has had not no so than then there here about into over under up down out more most very can could
would should will just also any all some such only own same too s t don""".split())


def stem(w):
    """Very light stemming so 'selling'/'sells', 'sized'/'sizing' meet (keyword search has no synonyms)."""
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[:-len(suf)]
            break
    return {"sold": "sell", "bought": "buy", "siz": "size"}.get(w, w)


def words(text):
    return [stem(w) for w in re.findall(r"[a-z0-9']+", text.lower().replace('’', "'")) if w not in STOP and len(w) > 1]


def headers():
    """Speaker / venue / date / URL from each interview file's header (read from the library folder)."""
    folder = source_folder('interviews')
    out = {}
    if not os.path.isdir(folder):
        return out
    for f in os.listdir(folder):
        if not f.endswith('.txt'):
            continue
        head = open(os.path.join(folder, f), encoding='utf-8').read().replace('\r\n', '\n').split('-' * 60)[0]
        h = {}
        for line in head.split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                h[k.strip().lower()] = v.strip()
        out[f[:-4]] = {'date': h.get('date published', h.get('date', '')), 'url': h.get('url', ''),
                       'venue': h.get('channel / venue', h.get('title', ''))}
    return out


_INDEX = {}


def bm25(chunks, query, k1=1.5, b=0.75):
    key = id(chunks)                       # tokenise the library once per run, not once per question
    if key not in _INDEX:
        docs = [words(c['question'] + ' ' + c['answer']) for c in chunks]
        _INDEX[key] = (docs, sum(map(len, docs)) / len(docs), collections.Counter(w for d in docs for w in set(d)))
    docs, avg, df = _INDEX[key]
    n = len(docs)
    q = set(words(query))
    scores = []
    for c, d in zip(chunks, docs):
        tf = collections.Counter(d)   # (fine at a few thousand chunks; a real index replaces this at the Qdrant stage)
        s = sum(math.log(1 + (n - df[w] + .5) / (df[w] + .5)) * tf[w] * (k1 + 1) /
                (tf[w] + k1 * (1 - b + b * len(d) / avg)) for w in q if w in tf)
        scores.append(s)
    return scores, q


def retrieve(chunks, query):
    scores, qwords = bm25(chunks, query)
    by_id = {c['chunk_id']: c for c in chunks}
    ranked = [c for s, c in sorted(zip(scores, chunks), key=lambda x: -x[0]) if s > 0 and not c['duplicate']][:CANDIDATES]
    score = {c['chunk_id']: s for s, c in zip(scores, chunks)}
    per_speaker, hits = collections.Counter(), []
    for c in ranked:                                   # per-speaker cap applied after ranking
        spk = c['source'].split(' - ')[0]
        if per_speaker[spk] < CAP:
            per_speaker[spk] += 1
            hits.append(c)
        if len(hits) == KEEP:
            break
    hit_ids = {c['chunk_id'] for c in hits}
    # merge hits that are neighbours in the same interview into one passage
    passages, used = [], set()
    for c in hits:
        if c['chunk_id'] in used:
            continue
        group = [c]
        while group[0]['prev_id'] in hit_ids and group[0]['prev_id'] not in used:
            group.insert(0, by_id[group[0]['prev_id']])
        while group[-1]['next_id'] in hit_ids and group[-1]['next_id'] not in used:
            group.append(by_id[group[-1]['next_id']])
        used.update(g['chunk_id'] for g in group)
        passages.append({'hits': group, 'score': max(score[g['chunk_id']] for g in group)})
    # neighbours as context only: on-topic (shares a question word), never a hit, never twice
    shown = set(used)
    for p in passages:
        for side, key in (('before', 'prev_id'), ('after', 'next_id')):
            nid = p['hits'][0 if side == 'before' else -1][key]
            nb = by_id.get(nid)
            if nb and nid not in shown and qwords & set(words(nb['question'] + ' ' + nb['answer'])):
                p[side] = nb
                shown.add(nid)
    assert len(shown) == len(set(shown))                # repeated-text check
    return passages


def text_of(c):
    return (c['question'] + '\n' + c['answer']).strip()


def show(passages, meta):
    for i, p in enumerate(passages, 1):
        src = p['hits'][0]['source']
        m = meta.get(src, {})
        ids = ', '.join(h['chunk_id'] for h in p['hits'])
        flag = ' | speaker inferred' if any(h['speaker_inferred'] for h in p['hits']) else ''
        print(f"\n=== [{i}] {ids} | score {p['score']:.1f} | {src} | {m.get('date', '?')}{flag}")
        if m.get('url'):
            print(f"    {m['url']}")
        if 'before' in p:
            print(f"  (context, not cited) {p['before']['chunk_id']}: {text_of(p['before'])[:300]}...")
        for h in p['hits']:
            print('  ' + text_of(h)[:900].replace('\n', '\n  ') + (' ...' if len(text_of(h)) > 900 else ''))
        if 'after' in p:
            print(f"  (context, not cited) {p['after']['chunk_id']}: {text_of(p['after'])[:300]}...")


SYSTEM = """You answer questions for a portfolio manager using ONLY the search results provided.
Rules:
- Every sentence must be one of: [Sourced] stated in a search result (cite it), [Inference] your
  reasoning from the results (cite every result it rests on), or [Not in library] (no citation).
- Start each sentence with its label in square brackets.
- Keep each investor's view in their own words where possible. If investors disagree, show both
  sides; do not resolve the disagreement.
- Search results marked CONTEXT ONLY are background; do not cite them.
- If the results do not answer the question, say so with [Not in library]."""


def answer(passages, meta, question):
    import anthropic
    blocks = []
    for p in passages:
        src = p['hits'][0]['source']
        m = meta.get(src, {})
        ids = ', '.join(h['chunk_id'] for h in p['hits'])
        content = [{'type': 'text', 'text': text_of(h)} for h in p['hits']]
        blocks.append({'type': 'search_result', 'source': m.get('url') or src,
                       'title': f"{ids} | {src} | {m.get('date', '')}",
                       'content': content, 'citations': {'enabled': True}})
        for side in ('before', 'after'):
            if side in p:
                nb = p[side]
                blocks.append({'type': 'search_result', 'source': m.get('url') or src,
                               'title': f"CONTEXT ONLY {nb['chunk_id']} | {src}",
                               'content': [{'type': 'text', 'text': text_of(nb)}],
                               'citations': {'enabled': True}})   # same setting on every result; citing it is flagged below
    blocks.append({'type': 'text', 'text': question})
    client = anthropic.Anthropic()
    with client.messages.stream(model=MODEL, max_tokens=16000, system=SYSTEM,
                                thinking={'type': 'adaptive'},
                                messages=[{'role': 'user', 'content': blocks}]) as s:
        msg = s.get_final_message()
    print('\n' + '=' * 70 + '\nANSWER\n' + '=' * 70)
    uncited_sourced = cited_context = 0
    for b in msg.content:
        if b.type != 'text':
            continue
        cites = sorted({c.title.split(' | ')[0] for c in (b.citations or [])})
        print(b.text + (f"  <- {'; '.join(cites)}" if cites else ''), end='')
        if '[Sourced]' in b.text and not cites:
            uncited_sourced += 1
        cited_context += sum(c.startswith('CONTEXT ONLY') for c in cites)
    print(f"\n\n[check] text blocks labelled Sourced with no citation: {uncited_sourced}")
    print(f"[check] citations pointing at context-only neighbours (should be 0): {cited_context}")
    print(f"[check] tokens in/out: {msg.usage.input_tokens}/{msg.usage.output_tokens}")


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    chunks = json.load(open(sys.argv[1], encoding='utf-8'))
    question = sys.argv[2]
    meta = headers()
    passages = retrieve(chunks, question)
    print(f"{len(chunks)} chunks searched | {sum(len(p['hits']) for p in passages)} hits in {len(passages)} passages"
          f" | keyword search only (no vectors, no reranker, no tags yet)")
    show(passages, meta)
    if '--answer' in sys.argv:
        answer(passages, meta, question)
