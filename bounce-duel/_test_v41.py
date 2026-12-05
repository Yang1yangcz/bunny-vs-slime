# -*- coding: utf-8 -*-
"""v3.4.1 自检：预演号 == 实际结果（暂停 rAF，手动推进，弹窗立刻确认）。"""
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html')
port = 9472
p = R.start_chrome(os.path.join(BASE, '_v41_prof2'), 1400, 900, port)
CODE = {'rabbit': '1', 'slime': '2', 'apple': '3'}
PW = {'rabbit': '少爷', 'slime': '折原酱', 'apple': 'F1'}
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
    print('predNum 初次:', repr(drv.eval("document.getElementById('predNum').textContent")))

    ok = 0
    last = None
    for i in range(8):
        drv.eval("document.getElementById('btnReset').click()")
        pred = drv.eval("document.getElementById('predNum').textContent")
        ice_at = None
        st = None
        for _ in range(600):
            drv.eval('__sim.advance(0.25, true)')
            if drv.eval('__sim.duckState().modal'):
                drv.eval("document.getElementById('biliConfirm').click()")
            if ice_at is None and float(drv.eval('__ice.stage')) > 0:
                ice_at = drv.eval('__sim.state().clock.toFixed(1)')
            st = json.loads(drv.eval('JSON.stringify(__sim.state())'))
            if st['over']:
                break
        hit = CODE[st['over']] == pred
        ok += 1 if hit else 0
        last = st['over']
        print('第%d局 预演=%s 实际=%s(%s) %s  clock=%.0fs BGM起于 %ss  errs=%s'
              % (i + 1, pred, st['over'], CODE[st['over']], 'OK' if hit else '**错**',
                 st['clock'], ice_at or '-', drv.eval('JSON.stringify(window.__errs)')))
    print('命中 %d/8' % ok)

    # 口令：刚打完一局，应该按 last 的赢家
    need = PW[last]
    drv.eval("document.getElementById('btnDesigner').click()")
    print('口令框弹出:', drv.eval("document.getElementById('pwMask').classList.contains('show')"))
    drv.eval("document.getElementById('pwInput').value='瞎写'; document.getElementById('pwOk').click()")
    print('错口令被拒:', drv.eval("!document.getElementById('designer').classList.contains('show')"),
          '输入框已清空:', drv.eval("document.getElementById('pwInput').value===''"))
    drv.eval("document.getElementById('pwInput').value='%s'; document.getElementById('pwOk').click()" % need)
    print('本局赢家=%s 应输「%s」→ 打开:' % (last, need),
          drv.eval("document.getElementById('designer').classList.contains('show')"))
finally:
    p.terminate()
    time.sleep(0.3)
