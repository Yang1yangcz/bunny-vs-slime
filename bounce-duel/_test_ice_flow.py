# -*- coding: utf-8 -*-
"""多局：记录 冰岛 BGM 的阶段时间线 + 抓一张冰岛画面。"""
import base64
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html')
OUT = os.path.join(BASE, 'shots', 'ice')
os.makedirs(OUT, exist_ok=True)
port = 9460
p = R.start_chrome(os.path.join(BASE, '_ice_prof9'), 1600, 1000, port)
try:
    drv = R.CDP(R.page_ws(port))
    drv.send('Page.enable'); drv.send('Runtime.enable')
    drv.send('Page.addScriptToEvaluateOnNewDocument',
             {'source': 'window.__errs=[];window.onerror=function(m){window.__errs.push(String(m))};'})
    drv.send('Emulation.setDeviceMetricsOverride',
             {'width': 1600, 'height': 1000, 'deviceScaleFactor': 1, 'mobile': False})
    drv.send('Page.navigate', {'url': 'file:///' + HTML.replace('\\', '/')})
    for _ in range(80):
        time.sleep(0.2)
        if drv.eval('!!window.__sim'):
            break
    drv.eval("document.getElementById('btnSfx').click(); document.getElementById('btnSfx').click();")
    drv.eval('__CFG.duck.buff.autoConfirm = true')
    time.sleep(3.2)

    def shot(name):
        s = drv.send('Page.captureScreenshot', {'format': 'png'})
        with open(os.path.join(OUT, name + '.png'), 'wb') as f:
            f.write(base64.b64decode(s['data']))

    for r in range(5):
        drv.eval("document.getElementById('btnReset').click()")
        time.sleep(0.2)
        log = []
        last_key = ''
        shot_done = False
        st = None
        t = 0
        while t < 130:
            drv.eval('__sim.advance(1)')
            t += 1
            st = json.loads(drv.eval('JSON.stringify(__sim.state())'))
            key = drv.eval('__ice.stage + "/" + (__ice.curKey||"-")')
            if key != last_key:
                log.append('%.0fs %s' % (t, key))
                last_key = key
            if not shot_done and float(drv.eval('__ice.stage')) >= 1 and st['iceT'] > 1.5:
                time.sleep(0.2); shot('ice_r%d' % r); shot_done = True
            if st['over']:
                break
        print('第%d局 %s %.0fs  %s  errs=%s' % (r + 1, st['over'], st['clock'], ' | '.join(log),
                                                drv.eval('JSON.stringify(window.__errs)')), flush=True)
finally:
    p.terminate()
    time.sleep(0.3)
