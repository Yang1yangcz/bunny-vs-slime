# -*- coding: utf-8 -*-
"""v3.4.2 自检：预演快照/恢复是否无损 + 中途改增益重算 + 三阶段 BGM。"""
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html')
port = 9481
p = R.start_chrome(os.path.join(BASE, '_v42_prof'), 1400, 900, port)
CODE = {'rabbit': '1', 'slime': '2', 'apple': '3'}
try:
    drv = R.CDP(R.page_ws(port))
    drv.send('Page.enable'); drv.send('Runtime.enable')
    drv.send('Page.addScriptToEvaluateOnNewDocument',
             {'source': 'window.__errs=[];window.onerror=function(m){window.__errs.push(String(m))};'})
    drv.send('Page.navigate', {'url': 'file:///' + HTML.replace('\\', '/')})
    for _ in range(80):
        time.sleep(0.2)
        if drv.eval('!!window.__sim'):
            break
    drv.eval('__sim.pause()')

    # 1) 快照/恢复无损：同一 seed 跑 20s，插入一次预演，状态必须一模一样
    bad = 0
    for seed in (11, 222, 3333, 44444):
        drv.eval('__pred.seed(%d); __sim.advance(20, true)' % seed)
        a = drv.eval('__pred.dump()')
        w = drv.eval('__pred.now()')
        b = drv.eval('__pred.dump()')
        ok = (a == b)
        bad += 0 if ok else 1
        print('seed %-6d 预演=%s  恢复无损=%s' % (seed, w, 'OK' if ok else '**不一致**'))
        if not ok:
            print('   A', a)
            print('   B', b)

    # 2) 同 seed：预演算出的结果 == 真打到底的结果
    hit = 0
    for seed in (7, 88, 999, 1234):
        drv.eval('__pred.seed(%d)' % seed)
        pred = drv.eval('__pred.now()')
        drv.eval('__sim.advance(180, true)')
        real = json.loads(drv.eval('JSON.stringify(__sim.state())'))['over']
        hit += 1 if pred == real else 0
        print('seed %-6d 预演=%s 实际=%s %s' % (seed, pred, real, 'OK' if pred == real else '**错**'))
    print('预演命中 %d/4' % hit)

    # 3) 中途改增益 → 数字重算
    drv.eval('__pred.seed(24680)')
    drv.eval('__sim.advance(12, true)')
    before = drv.eval("document.getElementById('predNum').textContent")
    drv.eval('__sim.settle("slime")')            # 弹窗
    time.sleep(0.2)
    drv.eval("document.getElementById('sldHp').value=40; document.getElementById('sldHp').dispatchEvent(new Event('input'));")
    drv.eval("document.getElementById('biliConfirm').click()")
    after = drv.eval("document.getElementById('predNum').textContent")
    print('改增益前 %s → 后 %s  (buffHp=%s)' % (before, after, drv.eval('__sim.duckState().hp')))

    # 4) 三阶段 BGM：第二次大招起播
    drv.eval('__pred.seed(1357)')
    started = None
    st = None
    for i in range(200):
        drv.eval('__sim.advance(0.5, true)')
        st = json.loads(drv.eval('JSON.stringify(__sim.state())'))
        if started is None and int(drv.eval('__ice.stage')) > 0:
            started = (st['clock'], st['ultCount'])
        if st['over']:
            break
    print('BGM 起于 %s（clock, ultCount），结束 %s %.0fs stage=%s'
          % (started, st['over'], st['clock'], drv.eval('__ice.stage')))
    print('errs:', drv.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)
