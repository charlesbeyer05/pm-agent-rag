import json, sys, random, re, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import ColorScaleRule
chunks = {c['chunk_id']: c for c in json.load(open(sys.argv[1]))}
STRATS = ["Value","Quality/Growth","Macro","Credit","Event-driven","Volatility","Thematic","Universal"]
# usage: build_review.py CHUNKS.json TAGS.txt OUT.xlsx [SAMPLE_SIZE] [EXCLUDE_IDS_FILE]
SAMPLE_N = int(sys.argv[4]) if len(sys.argv) > 4 else 40
EXCLUDE = set(open(sys.argv[5]).read().split()) if len(sys.argv) > 5 else set()
rows = []
for line in open(sys.argv[2], encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    cid, sc, topics, typ, hor, asset, ret, ev, flag = [x.strip() for x in line.rstrip('\n').split('|')]
    c = chunks[cid]; full = c['question'] + '\n' + c['answer']
    norm = lambda s: re.sub(r'\s+', ' ', s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"'))
    verified = norm(ev) in norm(full)
    scores = list(map(int, sc.split()))
    rows.append(dict(id=cid, source=c['source'], words=c['words'], scores=scores, topics=topics.replace(';', ', '),
        type=typ, horizon=hor, asset=asset, retrieve=ret, evidence=ev, verified=verified, flag=flag, text=full))
missing = set(chunks) - {r['id'] for r in rows}
assert not missing, missing
wb = Workbook()
hdr_fill = PatternFill("solid", fgColor="1F3864"); hf = Font(bold=True, color="FFFFFF")
def header(ws, cols, widths):
    ws.append(cols)
    for c in ws[1]: c.font = hf; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, vertical='top')
    for i, w in enumerate(widths): ws.column_dimensions[ws.cell(1, i+1).column_letter].width = w
    ws.freeze_panes = "B2"
# README
rd = wb.active; rd.title = "Read me"
for t in ["Pilot review sheet: 3 interviews cut into question-and-answer chunks and tagged by Claude (2026-12-06).",
          "Sources: Druckenmiller (In Good Company, Nov 2024), Marks (In Good Company, Jun 2024), Rosenblum (Graham & Doddsville, Fall 2025).",
          "",
          "WHAT TO DO: open the 'Spot check' tab. For each row, read the chunk text and mark Agree? Y or N. If N, write the right label.",
          "You are checking whether the LABELS fit the text. You are not judging whether the investor is right.",
          "",
          "COLUMNS",
          "Strategy scores (0-3): how relevant the chunk is to each strategy. 0 = not at all, 1 = touches it, 2 = clearly relevant, 3 = core material.",
          "  An agent's 'lens' pulls every chunk scoring 2 or more in its strategy, so one chunk can serve several agents.",
          "Topics: what the chunk is about (sizing, selling, risk, valuation, idea generation, regime/cycle, psychology, process/team, portfolio construction, career).",
          "Type: principle (a reusable rule), war_story (a specific past trade), market_view (an opinion tied to its date), stock_pitch, biography, small_talk.",
          "Horizon / Asset: the conditions the view applies to. This is how contradictions get resolved: two views can both be right under different conditions.",
          "Retrieve: Y = the agent can search this chunk. N = biography or small talk, kept on file but not searched.",
          "Evidence: a word-for-word quote from the chunk that justifies the labels. 'Quote verified' is checked by code, not by Claude.",
          "Flag: dated views, source text problems, and conflicts with other sources.",
          "",
          "TABS: Chunks (all), Spot check (random sample), Lenses (what each strategy agent would see), Coverage (gaps)."]:
    rd.append([t])
rd.column_dimensions['A'].width = 140
# Chunks
ws = wb.create_sheet("Chunks")
cols = ["Chunk", "Source", "Words"] + STRATS + ["Topics", "Type", "Horizon", "Asset", "Retrieve", "Evidence quote", "Quote verified", "Flag", "Chunk text"]
header(ws, cols, [16, 30, 7] + [8]*8 + [30, 13, 12, 12, 9, 50, 9, 40, 100])
for r in rows:
    ws.append([r['id'], r['source'], r['words']] + r['scores'] + [r['topics'], r['type'], r['horizon'], r['asset'], r['retrieve'], r['evidence'], "yes" if r['verified'] else "NO", r['flag'], r['text']])
n = ws.max_row
ws.conditional_formatting.add(f"D2:K{n}", ColorScaleRule(start_type='num', start_value=0, start_color='FFFFFF', end_type='num', end_value=3, end_color='5B9BD5'))
for row in ws.iter_rows(min_row=2):
    for c in row: c.alignment = Alignment(vertical='top', wrap_text=(c.column in (15, 20, 22)))
ws.auto_filter.ref = f"A1:T{n}"
# Spot check
random.seed(7)
pool = [r for r in rows if r['id'] not in EXCLUDE and r['retrieve'] == 'Y']
sample = sorted(random.sample(pool, min(SAMPLE_N, len(pool))), key=lambda r: r['id'])
sp = wb.create_sheet("Spot check")
header(sp, ["Chunk", "Value", "Qual/Gr", "Macro", "Credit", "Event", "Vol", "Thematic", "Universal", "Topics", "Type", "Asset", "Retrieve", "Agree? (Y/N)", "Correct label if N", "Chunk text"], [16]+[7]*8+[28, 12, 14, 8, 11, 30, 110])
for r in sample:
    sp.append([r['id']] + r['scores'] + [r['topics'], r['type'], r['asset'], r['retrieve'], "", "", r['text']])
for row in sp.iter_rows(min_row=2):
    for c in row: c.alignment = Alignment(vertical='top', wrap_text=(c.column == 16))
    row[13].fill = PatternFill("solid", fgColor="FFF2CC"); row[14].fill = PatternFill("solid", fgColor="FFF2CC")
m = sp.max_row
sp.append([]); sp.append(["Agreement rate"] + [""]*12 + [f'=IFERROR(COUNTIF(N2:N{m},"Y")/COUNTA(N2:N{m}),"")'])
sp.cell(sp.max_row, 14).number_format = "0%"
# Lenses
ln = wb.create_sheet("Lenses")
header(ln, ["Strategy lens (score >= 2)", "Chunks", "Druckenmiller", "Marks", "Rosenblum", "Also in another lens", "Share of searchable chunks"], [26, 9, 14, 9, 11, 20, 22])
searchable = [r for r in rows if r['retrieve'] == 'Y']
for i, s in enumerate(STRATS):
    hit = [r for r in searchable if r['scores'][i] >= 2]
    by = collections.Counter(r['source'].split(' - ')[0] for r in hit)
    multi = sum(1 for r in hit if sum(1 for x in r['scores'] if x >= 2) > 1)
    ln.append([s, len(hit), by.get('Druckenmiller', 0), by.get('Marks', 0), by.get('Rosenblum', 0), multi, len(hit)/len(searchable)])
    ln.cell(ln.max_row, 7).number_format = "0%"
nolens = [r['id'] for r in searchable if max(r['scores']) < 2]
ln.append([]); ln.append([f"Searchable chunks in no strategy lens (general wisdom, reached by topic search only): {len(nolens)}"])
# Coverage by topic
cv = wb.create_sheet("Coverage")
header(cv, ["Topic", "Searchable chunks", "Speakers", "Druckenmiller", "Marks", "Rosenblum"], [24, 16, 10, 14, 9, 11])
tc = collections.defaultdict(list)
for r in searchable:
    for t in r['topics'].split(', '): tc[t].append(r['source'].split(' - ')[0])
for t, srcs in sorted(tc.items(), key=lambda x: -len(x[1])):
    c = collections.Counter(srcs)
    cv.append([t, len(srcs), len(c), c.get('Druckenmiller', 0), c.get('Marks', 0), c.get('Rosenblum', 0)])
cv.append([]); cv.append(["By type"])
for t, k in collections.Counter(r['type'] for r in rows).most_common(): cv.append([t, k])
wb.save(sys.argv[3])
# console summary
print("chunks", len(rows), "searchable", len(searchable), "quotes verified", sum(r['verified'] for r in rows))
print("unverified:", [r['id'] for r in rows if not r['verified']])
for i, s in enumerate(STRATS):
    hit = [r for r in searchable if r['scores'][i] >= 2]; print(s, len(hit), collections.Counter(r['source'].split(' - ')[0] for r in hit))
print("multi-lens", sum(1 for r in searchable if sum(1 for x in r['scores'] if x >= 2) > 1), "no-lens", len(nolens))
print(collections.Counter(r['type'] for r in rows))
for t, srcs in sorted(tc.items(), key=lambda x: -len(x[1])): print(t, len(srcs), dict(collections.Counter(srcs)))
