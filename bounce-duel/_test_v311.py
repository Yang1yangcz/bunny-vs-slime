# -*- coding: utf-8 -*-
"""v3.4.11 自检：首局口令 first / 历史胜场 / 音量基准 / 回归"""
import io
import json
import os
import shutil
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html').replace(os.sep, '/')
PORT = 9560
PROF = os.path.join(BASE, '_t311_prof')
ok = fail = 0


def chk(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  OK   %s %s' % (name, extra))
    else:
        fail += 1
        print('  FAIL %s %s' % (name, extra))


def boot(d):
    d.send('Page.navigate', {'url': 'file:///' + HTML})
    for _ in range(80):
        time.sleep(0.25)
        if d.eval('!!window.__sim'):
            break
    time.sleep(0.5)


shutil.rmtree(PROF, ignore_errors=True)
p = R.start_chrome(PROF, 1500, 950, PORT)
try:
    d = R.CDP(R.page_ws(PORT))
    d.send('Page.enable')
    d.send('Runtime.enable')
    d.send('Emulation.setDeviceMetricsOverride',
           {'width': 1500, 'height': 950, 'deviceScaleFactor': 1, 'mobile': False})
    d.send('Page.addScriptToEvaluateOnNewDocument',
           {'source': 'window.__errs=[];window.onerror=function(m){__errs.push(String(m))};'})
    boot(d)

    # -------------- 1) 首局口令 first --------------
    print('\n[1] 首局口令')
    d.eval("localStorage.removeItem('bunny_vs_slime_wins_v1')")
    boot(d)   # 重开一次，确保 lastWinner 为空
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.3)
    d.eval("document.getElementById('pwInput').value='first';document.getElementById('pwOk').click()")
    time.sleep(0.35)
    chk('首局口令 first 能进面板', d.eval("document.getElementById('designer').classList.contains('show')"))
    d.eval("document.getElementById('dClose').click()")
    time.sleep(0.25)
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.25)
    d.eval("document.getElementById('pwInput').value='少爷';document.getElementById('pwOk').click()")
    time.sleep(0.35)
    chk('首局用「少爷」进不去', not d.eval("document.getElementById('designer').classList.contains('show')"))
    d.eval("document.getElementById('pwNo').click()")
    time.sleep(0.2)

    # -------------- 2) 历史胜场 --------------
    print('\n[2] 历史胜场')
    zero = d.eval("""(function(){
      return document.getElementById('winA').textContent + ' / ' + document.getElementById('winB').textContent;
    })()""")
    chk('初始显示（0）/（0）', zero.strip() == '（0） / （0）', str(zero))

    # 打一局到结束（兔子赢）
    res = d.eval("""(function(){
      __sim.pause(); __sim.setAuto(true);
      for (var s = 1; s < 200; s++) {
        __pred.seed(s * 31);
        for (var i = 0; i < 400; i++) { __sim.advance(0.5, true); if (__sim.state().over) break; }
        if (__sim.state().over === 'rabbit') return JSON.stringify({seed: s * 31, over: 'rabbit'});
      }
      return JSON.stringify({over: null});
    })()""")
    print('   ', res)
    time.sleep(0.3)
    after = d.eval("""(function(){
      return document.getElementById('winA').textContent + ' / ' + document.getElementById('winB').textContent;
    })()""")
    chk('兔子赢一局后 winA +1', after.strip() == '（1） / （0）', str(after))

    stored = d.eval("localStorage.getItem('bunny_vs_slime_wins_v1')")
    print('    localStorage:', stored)
    chk('已写入 localStorage', stored and '"rabbit":1' in stored.replace(' ', ''), str(stored))

    # 刷新页面后仍在
    boot(d)
    kept = d.eval("""(function(){
      return document.getElementById('winA').textContent + ' / ' + document.getElementById('winB').textContent;
    })()""")
    chk('刷新后历史仍在', kept.strip() == '（1） / （0）', str(kept))

    # 打完一局后口令应换成上局赢家
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.3)
    d.eval("document.getElementById('pwInput').value='first';document.getElementById('pwOk').click()")
    time.sleep(0.3)
    chk('有上局赢家后 first 失效', not d.eval("document.getElementById('designer').classList.contains('show')"))
    d.eval("document.getElementById('pwInput').value='少爷';document.getElementById('pwOk').click()")
    time.sleep(0.35)
    chk('改用上局赢家的口令可进入', d.eval("document.getElementById('designer').classList.contains('show')"))
    d.eval("document.getElementById('dClose').click()")
    time.sleep(0.2)

    # -------------- 3) 音量 --------------
    print('\n[3] 音量基准')
    # CFG 在闭包里，测试看不到，这里直接查源码里的数值
    src = io.open(os.path.join(BASE, 'live.template.html'), encoding='utf-8').read()
    import re as _re
    ice_gain = float(_re.search(r"gain: ([0-9.]+),\s+// 冰岛 BGM 总线音量", src).group(1))
    bgm_gain = float(_re.search(r"const BGM_GAIN = ([0-9.]+);", src).group(1))
    chk('兔子 BGM 0.42', abs(ice_gain - 0.42) < 1e-6, str(ice_gain))
    chk('F1 BGM 0.50（原本硬编码 0.6）', abs(bgm_gain - 0.50) < 1e-6, str(bgm_gain))
    # 最响的音效不能再出现 0.6 以上
    loud = [m for m in _re.findall(r"tone\('[a-z]+',[^;]*?([0-9]\.[0-9]+)\);", src) if float(m) > 0.60]
    chk('没有超过 0.60 的音效', not loud, str(loud[:4]))

    # -------------- 4) 回归 --------------
    print('\n[4] 完整性')
    chk('标题仍是「兔子 … vs … 史莱姆」',
        d.eval("document.querySelector('.title .t-a').textContent") == '兔子' and
        d.eval("document.querySelector('.title .t-b').textContent") == '史莱姆')
    chk('无未捕获异常', d.eval('JSON.stringify(window.__errs)') == '[]', d.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)
    shutil.rmtree(PROF, ignore_errors=True)

print('\n通过 %d / 失败 %d' % (ok, fail))
sys.exit(0 if fail == 0 else 1)
