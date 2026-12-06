# -*- coding: utf-8 -*-
"""v3.4.9 冰岛 BGM 门控自检

进入：双方血量 <50% 且兔子比史莱姆高 >=10 个百分点
退出：任一方 >=56% 或领先 <5 个百分点（迟滞）
阶段：<30s 第 1 段 / 30~60s 第 2 段 / >=60s 第 3 段
"""
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html').replace(os.sep, '/')
PORT = 9541
ok = fail = 0


def chk(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  OK   %s %s' % (name, extra))
    else:
        fail += 1
        print('  FAIL %s %s' % (name, extra))


p = R.start_chrome(os.path.join(BASE, '_music_prof'), 1400, 900, PORT)
try:
    d = R.CDP(R.page_ws(PORT))
    d.send('Page.enable')
    d.send('Runtime.enable')
    d.send('Page.addScriptToEvaluateOnNewDocument',
           {'source': 'window.__errs=[];window.onerror=function(m){__errs.push(String(m))};'})
    d.send('Page.navigate', {'url': 'file:///' + HTML})
    for _ in range(60):
        time.sleep(0.2)
        if d.eval('!!window.__sim'):
            break
    time.sleep(0.4)
    d.eval("document.getElementById('btnSfx').click();document.getElementById('btnSfx').click();")
    time.sleep(0.8)
    d.eval('__ice.ensure()')
    for _ in range(40):
        time.sleep(0.25)
        if d.eval('__ice.loaded'):
            break
    chk('BGM 块解码完成', d.eval('__ice.loaded'),
        d.eval('Object.keys(__ice.buf).sort().join(",")'))
    d.eval('__sim.pause(); __sim.setAuto(true)')

    print('\n[1] 精确门控')
    r = json.loads(d.eval("""(function(){
      var out = [];
      __pred.seed(101);
      __sim.advance(4, true);                       // clock ≈ 4s，阶段一
      // 40% vs 35%：都 <50%，但只领先 5 个百分点 → 不该起
      __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.35);
      __ice.update();
      out.push(['差5个点', __ice.stage]);
      // 40% vs 28%：领先 12 个点 → 起播（阶段一）
      __sim.setHp('slime', 0.28);
      __ice.update();
      out.push(['差12个点', __ice.stage, __ice.curKey]);
      // 兔子回到 50%：仍 <56%，领先 22 个点 → 保持
      __sim.setHp('rabbit', 0.50);
      __ice.update();
      out.push(['兔子50%', __ice.stage]);
      // 兔子 60%：越过退出线 → 停
      __sim.setHp('rabbit', 0.60);
      __ice.update();
      out.push(['兔子60%', __ice.stage]);
      // 史莱姆回 60% 也不行
      __sim.setHp('rabbit', 0.30); __sim.setHp('slime', 0.60);
      __ice.update();
      out.push(['史莱姆60%', __ice.stage]);
      // 领先被追平 → 停
      __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.28);
      __ice.update();
      var back = __ice.stage;
      __sim.setHp('slime', 0.39);                   // 只领先 1 个点
      __ice.update();
      out.push(['领先进门', back]);
      out.push(['领先被追平', __ice.stage]);
      return JSON.stringify(out);
    })()"""))
    for row in r:
        print('   ', row)
    chk('都<50%但只领先5个点 → 不起', r[0][1] == 0, str(r[0]))
    chk('都<50%且领先12个点 → 起（阶段一）', r[1][1] == 1 and r[1][2] == 'i1', str(r[1]))
    chk('兔子50%仍在门内 → 保持', r[2][1] == 1, str(r[2]))
    chk('兔子60%越过退出线 → 停', r[3][1] == 0, str(r[3]))
    chk('史莱姆60% → 停', r[4][1] == 0, str(r[4]))
    chk('领先被追平 → 停', r[6][1] == 0, str(r[6]))

    print('\n[2] 阶段按游戏时长')
    r2 = json.loads(d.eval("""(function(){
      var out = [];
      function at(target) {
        __pred.seed(202);
        var t = 0;
        while (t < target) {                 // 一边推进一边回血，别让对局提前结束
          __sim.advance(1, true);
          __sim.setHp('rabbit', 0.90); __sim.setHp('slime', 0.90);
          t = __sim.state().clock;
        }
        // 构造成「该起播」的局面
        __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.28);
        __ice.stage = 0;                     // 归零，模拟第一次进门
        __ice.update();
        out.push([+t.toFixed(1), __ice.stage, __ice.curKey]);
      }
      at(12); at(35); at(65);
      return JSON.stringify(out);
    })()"""))
    for row in r2:
        print('    clock=%ss → 阶段 %s（%s）' % tuple(row))
    chk('12s 起播 → 第 1 段', r2[0][1] == 1, str(r2[0]))
    chk('35s 起播 → 第 2 段', r2[1][1] == 2, str(r2[1]))
    chk('65s 起播 → 第 3 段', r2[2][1] == 3, str(r2[2]))

    print('\n[3] 播放中跨过时间线要往上跳')
    r3 = json.loads(d.eval("""(function(){
      __pred.seed(303);
      var t = 0;
      while (t < 24) {
        __sim.advance(1, true);
        __sim.setHp('rabbit', 0.90); __sim.setHp('slime', 0.90);
        t = __sim.state().clock;
      }
      __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.28);
      __ice.stage = 0; __ice.update();
      var s1 = __ice.stage;
      // 打到 31s，还是同一个局面 → 应该跳到第 2 段
      while (__sim.state().clock < 31) {
        __sim.advance(1, true);
        __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.28);
        __ice.update();
      }
      __ice.update();
      return JSON.stringify({start: s1, now: __ice.stage, clock: +__sim.state().clock.toFixed(1)});
    })()"""))
    print('   ', r3)
    chk('24s 起播第 1 段，到 31s 跳到第 2 段',
        r3['start'] == 1 and r3['now'] == 2, str(r3))

    print('\n[4] K.O. 与预演')
    r4 = json.loads(d.eval("""(function(){
      // 预演期间不许动 BGM
      __pred.seed(404);
      __sim.advance(6, true);
      __sim.setHp('rabbit', 0.40); __sim.setHp('slime', 0.28);
      __ice.update();
      var before = __ice.stage;
      var w = __pred.now();                 // 预演里会跑出 K.O.
      return JSON.stringify({before: before, after: __ice.stage, winner: w});
    })()"""))
    print('   ', r4)
    chk('预演不掐掉正在播的 BGM', r4['before'] == r4['after'], str(r4))

    print('\n[5] 运行期报错')
    chk('无未捕获异常', d.eval('JSON.stringify(window.__errs)') == '[]', d.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)

print('\n通过 %d / 失败 %d' % (ok, fail))
sys.exit(0 if fail == 0 else 1)
