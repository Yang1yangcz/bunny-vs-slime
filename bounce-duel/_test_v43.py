# -*- coding: utf-8 -*-
"""v3.4.3 自检：周期重算不扰动正式局 + 倒计时牌 + 预测耗时。"""
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html')
port = 9491
p = R.start_chrome(os.path.join(BASE, '_v43_prof'), 1400, 900, port)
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

    # 1) 预演耗时
    print('单次预演耗时(ms):', drv.eval("""(function(){
      var out=[];
      for (var i=0;i<5;i++){ __pred.seed(1000+i); __sim.advance(20,true);
        var t0=performance.now(); __pred.now(); out.push(+(performance.now()-t0).toFixed(1)); }
      return JSON.stringify(out);
    })()"""))

    # 2) 每 20s 插一次预演，最终结果必须和一口气跑到底一致
    bad = 0
    for seed in (11, 222, 3333, 44444, 55555, 66):
        drv.eval('__pred.seed(%d)' % seed)
        drv.eval('__sim.advance(200, true)')
        a = json.loads(drv.eval('JSON.stringify(__sim.state())'))['over']
        drv.eval('__pred.seed(%d)' % seed)
        for _ in range(10):
            drv.eval('__sim.advance(20, true)')
            drv.eval('__pred.now()')
            if json.loads(drv.eval('JSON.stringify(__sim.state())'))['over']:
                break
        b = json.loads(drv.eval('JSON.stringify(__sim.state())'))['over']
        ok = (a == b)
        bad += 0 if ok else 1
        print('seed %-6d 直跑=%s 插预演=%s %s' % (seed, a, b, 'OK' if ok else '**不一致**'))
    print('扰动检查:', '全部一致' if bad == 0 else '%d 组不一致' % bad)

    # 3) 倒计时牌：逼一次发车，截图 + 读数
    drv.eval('__pred.seed(4242)')
    got = None
    for i in range(400):
        drv.eval('__sim.advance(0.2, true)')
        st = json.loads(drv.eval('JSON.stringify(__sim.state())'))
        if st['apple']['phase'] == 'count':
            got = st
            break
    if got:
        drv.eval('__sim.closeModal()')
        drv.eval('__sim.advance(0.4, true)')
        lamps = drv.eval("document.querySelectorAll('#f1Board .f1-lamps i.on').length")
        bar = drv.eval("document.getElementById('f1Bar').style.width")
        mini = drv.eval("document.getElementById('f1Mini').textContent")
        board = drv.eval("document.getElementById('f1Board').classList.contains('show')")
        print('倒计时: 亮灯 %s 盏 | 进度条 %s | 状态条 %s | 灯板显示=%s' % (lamps, bar, mini, board))
        s = drv.send('Page.captureScreenshot', {'format': 'png'})
        import base64
        open(os.path.join(BASE, 'shots', 'v43_cd.png'), 'wb').write(base64.b64decode(s['data']))
    else:
        print('这一局没触发发车')
    print('errs:', drv.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)
