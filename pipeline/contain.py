import sys, os
old = " ".join(open(sys.argv[1],encoding='utf-8').read().split())
for n in sys.argv[3:]:
    b = open(os.path.join(sys.argv[2],n),encoding='utf-8').read().partition('-'*60)[2]
    paras=[" ".join(p.split()) for p in b.split('\n') if len(p.split())>3]
    miss=[p for p in paras if p not in old]
    print(n, len(paras), "paragraphs,", len(miss), "not found verbatim in old docx", [m[:80] for m in miss[:3]])
