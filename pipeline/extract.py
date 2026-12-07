import sys, docx
d = docx.Document(sys.argv[1])
open(sys.argv[2],'w',encoding='utf-8').write("\n".join(p.text for p in d.paragraphs))
print(len(d.tables), "tables")
