import os, sys, glob, difflib, re
new_dir, old_dirs = sys.argv[1], sys.argv[2:]
olds = []
for d in old_dirs: olds += glob.glob(os.path.join(d,'*.txt'))
def body(p): return open(p,encoding='utf-8').read().partition('-'*60)[2].split()
for n in sorted(os.listdir(new_dir)):
    key = n.split(' - ')[0].split(',')[0].split(' and ')[0].replace('ODonohue','ODonohue')
    m = [o for o in olds if key.lower() in os.path.basename(o).lower()]
    if 'Griffin' in n:
        m = [o for o in m if ('Stanford' in o) == ('View From' in n)]
    if not m: print('NO ORIGINAL :', n); continue
    a, b = body(m[0]), body(os.path.join(new_dir,n))
    r = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a!=b else 1.0
    print(f"{r:.4f} {len(a)} {len(b)} {n} <- {os.path.basename(m[0])[:50]}")
