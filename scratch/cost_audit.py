import csv, io, glob, os

BASE = r'E:\ds_workplace\projects\game-theory-final'
print('=== runs token 统计 ===')
for pat in ('runs\\repro_*_20261214_*.csv',):
    files = glob.glob(os.path.join(BASE, pat))
    tot = 0
    for f in sorted(files):
        rows = list(csv.DictReader(io.open(f, encoding='utf-8')))
        tk = sum(int(r['tokens']) for r in rows if r.get('tokens') and r['tokens'].isdigit())
        tot += tk
        print(os.path.basename(f), 'calls=%d' % len(rows), 'tokens=%d' % tk)
    print('  total tokens:', tot)

print()
print('=== pilot runs 统计 ===')
pfiles = sorted(glob.glob(os.path.join(BASE, 'experiments', 'pilot', 'runs', '*.csv')))
print('pilot csv count:', len(pfiles))
for f in pfiles[:3]:
    print(os.path.basename(f))
