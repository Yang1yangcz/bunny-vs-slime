# -*- coding: utf-8 -*-
"""连续跑多组配置：python _sweep.py 24 apple.lightStep=1.2 rabbit.maxHp=29000 ... ; 每组用 -- 分隔"""
import re, statistics, subprocess, sys, io, json

n = int(sys.argv[1])
det = '--det' in sys.argv
groups = []
cur = []
for a in sys.argv[2:]:
    if a == '--det':
        continue
    if a == '--':
        groups.append(cur); cur = []
    else:
        cur.append(a)
if cur: groups.append(cur)

for i, g in enumerate(groups):
    out = subprocess.run([sys.executable, '_tune.py', str(n)] + ([] if det else ['--rand']) + g,
                         capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout
    rows = []
    for ln in out.splitlines():
        m = re.match(r'\s+#\d+\s+(\S+)\s+([\d.]+)s', ln)
        if m: rows.append((m.group(1), float(m.group(2))))
    ds = [d for _, d in rows]
    cnt = {k: sum(1 for o, _ in rows if o == k) for k in ('rabbit', 'slime', 'apple')}
    tot = len(rows) or 1
    print('CONFIG %d: %s' % (i + 1, ' '.join(g)))
    print('  胜率  兔 %2d(%2.0f%%)  史 %2d(%2.0f%%)  苹 %2d(%2.0f%%)  超时 %d'
          % (cnt['rabbit'], cnt['rabbit'] / tot * 100, cnt['slime'], cnt['slime'] / tot * 100,
             cnt['apple'], cnt['apple'] / tot * 100, tot - sum(cnt.values())))
    if ds:
        q = sorted(ds)
        print('  时长  平均 %.1f  中位 %.1f  P25 %.1f  P75 %.1f  min %.1f max %.1f'
              % (statistics.mean(ds), statistics.median(ds), q[len(q)//4], q[len(q)*3//4], min(ds), max(ds)))
    for ln in out.splitlines():
        if '苹果:' in ln or '被增益方赢' in ln:
            print('  ' + ln.strip())
    sys.stdout.flush()
