"""Chunk interview .txt files into question+answer exchanges.
Usage: python chunk.py OUT.json INTERVIEWER_LABELS(comma) FILE...

A chunk = one interviewer turn + the guest's reply.
- Exchanges under chunking.min_words merge into the next one.
- Answers over chunking.max_words split at paragraph breaks; each later part repeats the question
  and starts with the last chunking.split_overlap_sentences sentences of the previous part (marked [overlap]).
- Interviewer back-channel turns ("Yeah.", "Mm.") do not start a new exchange.
- Every chunk records prev_id / next_id within its source, used for neighbor expansion at query time.
Settings live in config.yaml at the repo root."""
import re, sys, json, os, hashlib
try:
    import yaml
    _cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), '..', 'config.yaml')))['chunking']
except Exception:
    _cfg = {}
MIN = _cfg.get('min_words', 120)
MAX = _cfg.get('max_words', 650)
OVERLAP = _cfg.get('split_overlap_sentences', 2)
out, ivw = sys.argv[1], set(sys.argv[2].split(','))
lab = re.compile(r'^([A-Za-z&() .]{1,40}):\s*(.*)$')
chunks = []
for path in sys.argv[3:]:
    name = os.path.basename(path)[:-4]
    hdr, _, body = open(path, encoding='utf-8').read().partition('-'*60)
    turns, cur = [], None
    for line in body.split('\n'):
        line = line.strip()
        if not line or line == '[Music]': continue
        m = lab.match(line)
        if m and (m.group(1) in ivw or m.group(1).isupper() or len(m.group(1)) <= 4 or '(' in m.group(1)):
            spk = m.group(1); spk = 'G&D' if 'G&D' in spk else ('AR' if spk.startswith('Andrew') else spk)
            cur = [spk, [m.group(2)]]; turns.append(cur)
        elif cur: cur[1].append(line)
        else: turns.append(cur := ['UNKNOWN', [line]])
    # group into exchanges
    ex, curx = [], None
    for spk, paras in turns:
        txt = ' '.join(paras).strip()
        backchannel = spk in ivw and len(txt.split()) <= 6 and not txt.endswith('?')
        if backchannel and curx is not None:
            curx['a'].append((spk, paras)); continue
        if spk in ivw or curx is None:
            if curx is None or curx['a']: curx = {'q': [], 'a': []}; ex.append(curx)
            (curx['q'] if spk in ivw else curx['a']).append((spk, paras))
        else: curx['a'].append((spk, paras))
    def wc(x): return sum(len(' '.join(p).split()) for _, p in x)
    merged, carry = [], None
    for e in ex:
        if carry: e = {'q': carry['q'], 'a': carry['a'] + e['q'] + e['a']}; carry = None
        if wc(e['q']) + wc(e['a']) < MIN: carry = e; continue
        merged.append(e)
    if carry:
        if merged: merged[-1]['a'] += carry['q'] + carry['a']
        else: merged.append(carry)
    seen = set()
    for i, e in enumerate(merged):
        qtxt = '\n'.join(f"{s}: " + '\n'.join(p) for s, p in e['q'])
        # split answer paragraphs into parts under MAX
        paras = []
        for s, p in e['a']:
            for j, para in enumerate(p): paras.append((f"{s}: " if j == 0 else '') + para)
        parts, buf = [], []
        for para in paras:
            if buf and len(' '.join(buf + [para]).split()) > MAX: parts.append(buf); buf = []
            buf.append(para)
        parts.append(buf)
        prev_tail = ''
        for k, part in enumerate(parts):
            ans = '\n'.join(part)
            h = hashlib.md5(' '.join(ans.split()).encode()).hexdigest()
            dup = h in seen; seen.add(h)
            overlap = f"[overlap] {prev_tail}\n" if (k > 0 and OVERLAP and prev_tail) else ''
            sents = re.split(r'(?<=[.!?])\s+', ans.strip())
            prev_tail = ' '.join(sents[-OVERLAP:]) if OVERLAP else ''
            chunks.append(dict(chunk_id=f"{name.split(' - ')[0][:12].replace(' ','')}-{len([c for c in chunks if c['source']==name])+1:03d}",
                source=name, exchange=i+1, part=k+1, question=qtxt, answer=overlap + ans,
                words=len((qtxt+' '+ans).split()), overlap_words=len(overlap.split()), duplicate=dup))
# neighbor links (within the same source only)
for a, b in zip(chunks, chunks[1:]):
    a.setdefault('prev_id', None)
    if a['source'] == b['source']:
        a['next_id'] = b['chunk_id']; b['prev_id'] = a['chunk_id']
for c in chunks:
    c.setdefault('prev_id', None); c.setdefault('next_id', None)
json.dump(chunks, open(out, 'w'), indent=1, ensure_ascii=False)
import collections
for s, n in collections.Counter(c['source'] for c in chunks).items():
    ws = [c['words'] for c in chunks if c['source'] == s]
    print(f"{s[:40]:40} chunks={n} min={min(ws)} median={sorted(ws)[len(ws)//2]} max={max(ws)}")
