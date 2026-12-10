"""Chunk interview .txt files into question+answer exchanges.
Usage:
  python pipeline/chunk.py OUT.json                         # all interviews, folders and labels from config.yaml
  python pipeline/chunk.py OUT.json "TANGEN,G&D" FILE...   # explicit labels and files

A chunk = one interviewer turn + the guest's reply.
- Exchanges under chunking.min_words merge into the next one.
- Answers over chunking.max_words split at paragraph breaks; each later part repeats the question
  and starts with the last chunking.split_overlap_sentences sentences of the previous part (marked [overlap]).
- Interviewer back-channel turns ("Yeah.", "Mm.") do not start a new exchange.
- Every chunk records prev_id / next_id within its source, used for neighbor expansion at query time.
- Speaker labels: "NAME:" lines, "Full Name (AB):" intros (mapped to AB), and Masters in Business style
  "00:01:51 [Name] text". "[Speaker Changed]" turns are assigned by alternating between the last two named
  speakers; chunks containing such turns get speaker_inferred=true so they can be excluded or checked.
Settings live in config.yaml at the repo root."""
import re, sys, json, os, hashlib, collections
import glob
try:
    import yaml
    _all = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), '..', 'config.yaml')))
    _cfg = _all['chunking']
except Exception:
    _all, _cfg = {}, {}
MIN = _cfg.get('min_words', 120)
MAX = _cfg.get('max_words', 650)
OVERLAP = _cfg.get('split_overlap_sentences', 2)
out = sys.argv[1]
if len(sys.argv) > 3:
    ivw, files = set(sys.argv[2].split(',')), sys.argv[3:]
else:
    lib = _all['library']; src = lib['sources']['interviews']
    folder = os.path.join(os.path.expanduser(lib['root']), src['folder'])
    ivw, files = set(_cfg.get('interviewer_labels', [])), sorted(glob.glob(os.path.join(folder, '*.txt')))
    print(f"{len(files)} interview files from {folder}")
lab = re.compile(r"^([A-Za-z&() .,'-]{1,40}):\s*(.*)$")
ts = re.compile(r'^\d{1,2}:\d{2}(?::\d{2})?\s+')
bracket = re.compile(r'^\[([A-Za-z .\'-]{2,40})\]\s*(.*)$')
NOISE = {'Music', 'LAUGH', 'APPLAUSE', 'Laughter', 'Applause'}
def id_prefix(name):
    """Speaker (first 12 letters); if that speaker has more than one file, add the venue's initials
    (e.g. Druckenmille-IGC) so chunk IDs never collide across files."""
    spk = re.sub(r'[^A-Za-z0-9]', '', name.split(' - ')[0][:12])   # letters/digits only, e.g. 'Dillon,Hubb' -> 'DillonHubb'
    same = [f for f in files if re.sub(r'[^A-Za-z0-9]', '', os.path.basename(f).split(' - ')[0][:12]) == spk]
    if len(same) < 2:
        return spk
    venue = re.sub(r'\(.*?\)', '', name.split(' - ', 1)[1] if ' - ' in name else name)
    return spk + '-' + ''.join(w[0].upper() for w in venue.split() if w[0].isalnum())
chunks = []
for path in files:
    name = os.path.basename(path)[:-4]
    hdr, _, body = open(path, encoding='utf-8').read().replace('\r\n', '\n').partition('-'*60)
    raw = [l.strip() for l in body.split('\n') if l.strip()]
    stamped = [bool(ts.match(l)) for l in raw]          # MiB-style '00:01:51 [Name] text' lines
    keep = [not re.fullmatch(r'\[(?:Music|LAUGH|APPLAUSE|Laughter|Applause)\]', l) for l in raw]
    raw = [l for l, k in zip(raw, keep) if k]
    stamped = [s for s, k in zip(stamped, keep) if k]
    lines = [ts.sub('', l) for l in raw]
    # labels used at least 3 times in this file count as speakers; "Full Name (AB):" maps to AB
    counts = collections.Counter(m.group(1) for l in lines if (m := lab.match(l)))
    alias = {}
    for l in lines:
        m = lab.match(l)
        if m and (a := re.search(r'\(([A-Z&]{1,4})\)$', m.group(1))): alias[m.group(1)] = a.group(1)
    def speaker(label):
        if label in alias: return alias[label]
        if label in ivw or counts[label] >= 3: return label
        return None
    turns, cur, recent, inferred = [], None, [], 0
    for line, has_ts in zip(lines, stamped):
        b = bracket.match(line) if has_ts else None
        if b and b.group(1) in NOISE:
            line = b.group(2)
            if not line: continue
            b = None
        if b:
            spk, txt = b.group(1), b.group(2)
            if spk == 'Speaker Changed':
                cand = [x for x in recent if not cur or x != cur[0]]
                spk = cand[-1] if cand else 'UNKNOWN'; inferred += 1
                cur = [spk, [txt], True]; turns.append(cur); continue
            cur = [spk, [txt], False]; turns.append(cur)
        elif (m := lab.match(line)) and (spk := speaker(m.group(1))):
            cur = [spk, [m.group(2)], False]; turns.append(cur)
        elif cur: cur[1].append(line); continue
        else: cur = ['UNKNOWN', [line], False]; turns.append(cur); continue
        if cur[0] != 'UNKNOWN':
            if cur[0] in recent: recent.remove(cur[0])
            recent = (recent + [cur[0]])[-2:]
    if inferred: print(f"  {name[:40]}: {inferred} '[Speaker Changed]' turns assigned by alternation")
    is_ivw = lambda spk: spk in ivw or any(spk == x or spk.endswith(' ' + x) or x.endswith(' ' + spk) for x in ivw)
    inferred_turns = {id(t) for t in turns if t[2]}
    turns = [(t[0], t[1], t[2]) for t in turns]
    # group into exchanges
    ex, curx = [], None
    for spk, paras, inf in turns:
        txt = ' '.join(paras).strip()
        backchannel = is_ivw(spk) and len(txt.split()) <= 6 and not txt.endswith('?')
        if backchannel and curx is not None:
            curx['a'].append((spk, paras)); curx['inf'] |= inf; continue
        if is_ivw(spk) or curx is None:
            if curx is None or curx['a']: curx = {'q': [], 'a': [], 'inf': False}; ex.append(curx)
            (curx['q'] if is_ivw(spk) else curx['a']).append((spk, paras))
        else: curx['a'].append((spk, paras))
        curx['inf'] |= inf
    def wc(x): return sum(len(' '.join(p).split()) for _, p in x)
    merged, carry = [], None
    for e in ex:
        if carry: e = {'q': carry['q'], 'a': carry['a'] + e['q'] + e['a'], 'inf': carry['inf'] or e['inf']}; carry = None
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
        def pieces(para):   # a single paragraph over MAX is split at sentence ends
            if len(para.split()) <= MAX: return [para]
            out_, cur_ = [], []
            for sent in re.split(r'(?<=[.!?])\s+', para):
                if cur_ and len(' '.join(cur_ + [sent]).split()) > MAX: out_.append(' '.join(cur_)); cur_ = []
                cur_.append(sent)
            return out_ + [' '.join(cur_)]
        paras = [x for p_ in paras for x in pieces(p_)]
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
            chunks.append(dict(chunk_id=f"{id_prefix(name)}-{len([c for c in chunks if c['source']==name])+1:03d}",
                source=name, exchange=i+1, part=k+1,
                question=qtxt if k == 0 else ' '.join(qtxt.split()[:60]) + (' [question continues in part 1]' if len(qtxt.split()) > 60 else ''),
                answer=overlap + ans,
                words=len(((qtxt if k == 0 else ' '.join(qtxt.split()[:60])) + ' ' + ans).split()), overlap_words=len(overlap.split()), duplicate=dup,
                speaker_inferred=bool(e.get('inf'))))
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
