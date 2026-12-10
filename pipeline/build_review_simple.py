"""Simple review sheet: one passage at a time, one row per label, Agree / Fix dropdown.

usage: python pipeline/build_review_simple.py CHUNKS.json OUT.xlsx TAGS.txt [TAGS.txt ...] --ids ID,ID,...

Every label row has a hidden key (column H) so the answers can be read back by code.
"""
import json, math, re, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

args = sys.argv[1:]
ids = args[args.index('--ids') + 1].split(',')
chunks_path, out, tag_files = args[0], args[1], args[2:args.index('--ids')]
chunks = {c['chunk_id']: c for c in json.load(open(chunks_path, encoding='utf-8'))}
STRATS = ["Value", "Quality/Growth", "Macro", "Credit", "Event-driven", "Volatility", "Thematic", "Universal"]
tags = {}
for f in tag_files:
    for line in open(f, encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        cid, sc, topics, typ, hor, asset, ret, ev, flag = [x.strip() for x in line.rstrip('\n').split('|')]
        tags[cid] = dict(scores=list(map(int, sc.split())), topics=topics.replace(';', ', ').replace('_', ' '),
                         type={'war_story': 'trading story'}.get(typ, typ.replace('_', ' ')), horizon=hor, asset=asset, retrieve=ret, evidence=ev, flag=flag)
norm = lambda s: re.sub(r'\s+', ' ', s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"'))

wb = Workbook()
NAVY, YELLOW, GREY = "1F3864", "FFF2CC", "F2F2F2"
thin = Side(style='thin', color='BFBFBF')
wrap = Alignment(wrap_text=True, vertical='top')

# ---- How to
how = wb.active
how.title = "How to"
for t in ["Review v3: 20 passages. Go to the 'Review' tab and work down it.",
          "",
          "For each passage: read the question and answer (grey rows), then look at each yellow row.",
          "  Agree? column: pick Agree or Fix from the dropdown.",
          "  If Fix: type the right label in the next column, in your own words (e.g. 'add Macro 2', 'type should be war story').",
          "You are checking whether the labels fit the text, not whether the investor is right.",
          "",
          "Passages 1-10 come from interviews we have never reviewed (the pipeline now covers all 34).",
          "Passages 11-20 are pilot passages you have not graded yet, now labelled with the updated categories (v2).",
          "",
          "The last yellow row, 'Passage cut cleanly?', checks the chunking, not the labels: does the passage start with",
          "the question, end where the answer ends, and have the right speakers? Where we already spotted a problem, it is written there.",
          "",
          "Your agreement rate per label appears on the 'Score' tab. The 'Label guide' tab explains every label.",
          "Strategy scores: 3 = core material for that strategy, 2 = clearly relevant, 1 = touches it. Only 2 and 3 put a passage in that strategy agent's search."]:
    how.append([t])
how.column_dimensions['A'].width = 130

# ---- Review
ws = wb.create_sheet("Review")
widths = {'A': 5, 'B': 30, 'C': 95, 'D': 11, 'E': 38, 'F': 45, 'H': 22}
for k, v in widths.items():
    ws.column_dimensions[k].width = v
ws.column_dimensions['G'].width = 2
ws.column_dimensions['H'].hidden = True
ws.append(["#", "", "Passage / our label", "Agree?", "If Fix: correct label", "Why we chose it", "", "key"])
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=NAVY)
ws.freeze_panes = "A2"
ws.sheet_properties.pageSetUpPr.fitToPage = True          # prints one page wide
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.page_setup.orientation = 1, 0, 'landscape' 
dv = DataValidation(type="list", formula1='"Agree,Fix"', allow_blank=True)
ws.add_data_validation(dv)


def height(text, width):
    lines = sum(max(1, math.ceil(len(p) / (width * 1.05))) for p in str(text).split('\n'))
    return min(409, 15 * lines + 3)


def label_list(scores, lo, hi):
    got = [f"{s} {v}" for s, v in zip(STRATS, scores) if lo <= v <= hi]
    return ', '.join(got) if got else 'none'


label_rows = []
for n, cid in enumerate(ids, 1):
    c, t = chunks[cid], tags[cid]
    full = c['question'] + '\n' + c['answer']
    assert norm(t['evidence']) in norm(full), f"evidence quote not found in {cid}"
    ws.append([n, f"{c['source']}", f"Passage {n} of {len(ids)}   ({cid})"])
    r = ws.max_row
    for col in range(1, 7):
        ws.cell(r, col).fill = PatternFill("solid", fgColor=NAVY); ws.cell(r, col).font = Font(bold=True, color="FFFFFF")
    ws.cell(r, 2).alignment = wrap
    ws.row_dimensions[r].height = height(c['source'], widths['B'])
    # text rows: question, then each answer paragraph
    paras = [('Question', c['question'] or '(no question: article text)')]
    paras += [('Answer' if i == 0 else '', p) for i, p in enumerate(x for x in c['answer'].split('\n') if x.strip())]
    for lab, p in paras:
        ws.append(["", lab, p])
        r = ws.max_row
        for col in range(1, 7):
            ws.cell(r, col).fill = PatternFill("solid", fgColor=GREY)
        ws.cell(r, 3).alignment = wrap
        ws.cell(r, 2).font = Font(bold=True); ws.cell(r, 2).alignment = wrap
        ws.row_dimensions[r].height = height(p, widths['C'])
    flag = t['flag']
    cut_issues = [x for x in flag.split('; ') if x and not x.startswith('dated')] if flag else []
    rows = [("search", "Should the agent search this?", "Yes" if t['retrieve'] == 'Y' else "No (biography / small talk: kept on file, not searched)", ""),
            ("main", "Main strategies (score 2-3)", label_list(t['scores'], 2, 3), t['evidence']),
            ("touch", "Touches (score 1)", label_list(t['scores'], 1, 1), ""),
            ("topics", "Topics", t['topics'], ""),
            ("type", "Type", t['type'], ""),
            ("asset", "Asset class", t['asset'], ""),
            ("horizon", "Time horizon", t['horizon'], next((x for x in flag.split('; ') if x.startswith('dated')), "") if flag else ""),
            ("cut", "Passage cut cleanly?", "Problem we spotted: " + '; '.join(cut_issues) if cut_issues else "Yes, no problem spotted", "")]
    for key, lab, val, why in rows:
        ws.append(["", lab, val, "", "", why, "", f"{cid}|{key}"])
        r = ws.max_row
        ws.cell(r, 2).font = Font(bold=True)
        for col in (2, 3, 4, 5, 6):
            ws.cell(r, col).alignment = wrap
        for col in (4, 5):
            ws.cell(r, col).fill = PatternFill("solid", fgColor=YELLOW)
            ws.cell(r, col).border = Border(left=thin, right=thin, top=thin, bottom=thin)
        dv.add(ws.cell(r, 4))
        ws.row_dimensions[r].height = max(18, height(val, widths['C']), height(why, widths['F']))
        label_rows.append((key, lab))
    ws.append([])

# ---- Score
sc = wb.create_sheet("Score")
sc.column_dimensions['A'].width = 30
for col in 'BCD':
    sc.column_dimensions[col].width = 14
sc.append(["Label", "Agree", "Fix", "Agreement"])
for c in sc[1]:
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=NAVY)
seen = []
for key, lab in label_rows:
    if key in [k for k, _ in seen]:
        continue
    seen.append((key, lab))
    r = sc.max_row + 1
    sc.append([lab, f'=COUNTIFS(Review!H:H,"*|{key}",Review!D:D,"Agree")', f'=COUNTIFS(Review!H:H,"*|{key}",Review!D:D,"Fix")',
               f'=IFERROR(B{r}/(B{r}+C{r}),"")'])
    sc.cell(r, 4).number_format = "0%"
last = sc.max_row
sc.append(["All labels", f"=SUM(B2:B{last})", f"=SUM(C2:C{last})", f'=IFERROR(B{last+1}/(B{last+1}+C{last+1}),"")'])
sc.cell(sc.max_row, 4).number_format = "0%"
for c in sc[sc.max_row]:
    c.font = Font(bold=True)
sc.append([])
sc.append(["Labels left to review", f'=COUNTIF(Review!H:H,"*|*")-B{last+1}-C{last+1}'])

# ---- Label guide
g = wb.create_sheet("Label guide")
g.column_dimensions['A'].width = 24; g.column_dimensions['B'].width = 110
guide = [
    ("STRATEGIES", "Scored 0-3 each. 2-3 = main (goes into that strategy agent's search), 1 = touches it, 0 = not relevant."),
    ("Value", "Buying below intrinsic value; margin of safety; cheap vs. fundamentals."),
    ("Quality/Growth", "Durable compounders, moats, long-term earnings growth."),
    ("Macro", "Rates, central banks, currencies, growth/inflation cycles, top-down calls."),
    ("Credit", "Corporate bonds, loans, distressed debt, spreads, default risk. Government bonds are Macro (asset class: rates), not Credit."),
    ("Event-driven", "Corporate events only: M&A, spin-offs, activism, restructurings, IPOs."),
    ("Volatility", "Options, tail hedging, trading volatility itself."),
    ("Thematic", "Long-running themes such as AI, energy transition, demographics."),
    ("Universal", "Wisdom that applies to any strategy: risk, psychology, process, sizing in general."),
    ("", ""),
    ("TOPICS", "idea generation, valuation, sizing, selling, risk, portfolio management, psychology, process team, regime cycle, trading technicals, career"),
    ("", ""),
    ("TYPE", "principle = reusable rule | trading story = a specific past trade (formerly 'war story') | market view = an opinion tied to its date | stock pitch = case for one security | biography | small talk"),
    ("ASSET CLASS", "equities, rates, credit, fx, commodities, multi-asset, any"),
    ("TIME HORIZON", "How long the view or rule applies: e.g. months, 1-2 years, 3-5 years, cycle, any."),
    ("SEARCH THIS?", "No = biography or small talk. Kept on file but never handed to the agent."),
    ("PASSAGE CUT", "A good passage starts at the interviewer's question, ends where that answer ends, and has the right speaker names."),
]
for a, b in guide:
    g.append([a, b])
    g.cell(g.max_row, 1).font = Font(bold=True)
    g.cell(g.max_row, 2).alignment = wrap
wb.move_sheet("Score", offset=-1)
wb.save(out)
print(f"{len(ids)} passages, {len(label_rows)} labels to review -> {out}")
