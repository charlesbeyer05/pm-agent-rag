import re, sys, os, json
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
text = open(src, encoding='utf-8').read()
parts = re.split(r'^===== FILE: (.+?) =====\n', text, flags=re.M)
rows = []
for name, body in zip(parts[1::2], parts[2::2]):
    body = body.strip() + "\n"
    open(os.path.join(out, name), 'w', encoding='utf-8').write(body)
    hdr, sep, tx = body.partition('-'*60)
    fields = dict(re.findall(r'^([A-Za-z /()\']+?):\s*(.*)$', hdr, flags=re.M))
    rows.append(dict(file=name, has_rule=bool(sep), words=len(tx.split()), header_lines=hdr.count('\n'), **{k:fields.get(k,'') for k in ['Speaker(s)','Title','Channel / venue','Date published','URL','Source type','Theme']}))
json.dump(rows, open(os.path.join(out,'..','inventory.json'),'w'), indent=1)
for r in rows: print(r['words'], r['has_rule'], r['file'])
