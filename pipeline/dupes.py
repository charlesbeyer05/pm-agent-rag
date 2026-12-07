import sys, os, collections, re
d=sys.argv[1]
for n in sorted(os.listdir(d)):
    t=open(os.path.join(d,n),encoding='utf-8').read().partition('-'*60)[2]
    paras=[" ".join(p.split()) for p in t.split('\n') if len(p.split())>=15]
    c=collections.Counter(paras); dup=sum((v-1)*len(k.split()) for k,v in c.items() if v>1)
    sc=t.count('[Speaker Changed]'); named=len(re.findall(r'^\d\d:\d\d:\d\d \[[A-Z][a-z]+ [A-Z]',t,flags=re.M))
    if dup or sc: print(f"{n[:45]:45} dup_words={dup} speaker_changed={sc} named_ts={named}")
