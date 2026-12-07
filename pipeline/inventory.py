import os, re, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
d,out=sys.argv[1],sys.argv[2]
wb=Workbook(); ws=wb.active; ws.title="Inventory"
cols=["File","Speaker(s)","Venue","Date published","Year","Source type","Group","Words","Speaker labels","Notes for pipeline"]
ws.append(cols)
for n in sorted(os.listdir(d)):
    t=open(os.path.join(d,n),encoding='utf-8').read(); h,_,b=t.partition('-'*60)
    f=lambda k: (re.search(rf'^{re.escape(k)}:\s*(.*)$',h,flags=re.M) or [None,''])[1]
    yr=re.search(r'\((\d{4})\)\.txt$',n); 
    grp="Graham & Doddsville" if "Graham" in n else ("Masters in Business" if "Masters" in n else ("In Good Company" if "Good Company" in n else "Other talk/article"))
    sc=b.count('[Speaker Changed]')
    lab = f"{sc} turns unnamed" if sc else "named"
    note=[]
    if sc: note.append("infer speaker by alternation; exclude low-confidence turns")
    if "Secondary" in f("Source type"): note.append("secondary source: lower weight")
    if "appears twice" in h: note.append("duplicate Q&A: de-duplicate")
    if "Hard Lessons" in n: note.append("URL is series page")
    if "Graham" in n: note.append("stock pitches dated: method examples, not current views")
    ws.append([n[:-4],f("Speaker(s)").split(';')[0],f("Channel / venue")[:60],f("Date published")[:40],int(yr.group(1)) if yr else None,f("Source type"),grp,len(b.split()),lab,"; ".join(note)])
for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="1F3864")
r=ws.max_row
ws.append([]); ws.append(["Total words","","","","","","",f"=SUM(H2:H{r})"]); ws.append(["Pieces","","","","","","",f"=COUNTA(A2:A{r})"])
for col,w in zip("ABCDEFGHIJ",[58,40,40,22,7,20,20,9,18,60]): ws.column_dimensions[col].width=w
ws.freeze_panes="B2"; ws.auto_filter.ref=f"A1:J{r}"
for row in ws.iter_rows(min_row=2,min_col=8,max_col=8):
    for c in row: c.number_format="#,##0"
s=wb.create_sheet("By group"); s.append(["Group","Pieces","Words"])
for g in ["Graham & Doddsville","In Good Company","Masters in Business","Other talk/article"]:
    s.append([g,f'=COUNTIF(Inventory!G2:G{r},"{g}")',f'=SUMIF(Inventory!G2:G{r},"{g}",Inventory!H2:H{r})'])
for c in s[1]: c.font=Font(bold=True)
s.column_dimensions['A'].width=24
wb.save(out)
