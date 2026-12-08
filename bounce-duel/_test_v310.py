# -*- coding: utf-8 -*-
"""v3.4.10 自检：层级 / 预演号加密 / 苹果红灯不可取消"""
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html').replace(os.sep, '/')
PORT = 9550
ok = fail = 0


def chk(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  OK   %s %s' % (name, extra))
    else:
        fail += 1
        print('  FAIL %s %s' % (name, extra))


p = R.start_chrome(os.path.join(BASE, '_v310_prof'), 1500, 950, PORT)
try:
    d = R.CDP(R.page_ws(PORT))
    d.send('Page.enable')
    d.send('Runtime.enable')
    d.send('Emulation.setDeviceMetricsOverride',
           {'width': 1500, 'height': 950, 'deviceScaleFactor': 1, 'mobile': False})
    d.send('Page.addScriptToEvaluateOnNewDocument',
           {'source': 'window.__errs=[];window.onerror=function(m){__errs.push(String(m))};'})
    d.send('Page.navigate', {'url': 'file:///' + HTML})
    for _ in range(60):
        time.sleep(0.2)
        if d.eval('!!window.__sim'):
            break
    time.sleep(0.6)

    # ---------------- 1) 层级 ----------------
    print('\n[1] 层级')
    z = json.loads(d.eval("""(function(){
      return JSON.stringify({
        pw:     +getComputedStyle(document.getElementById('pwMask')).zIndex,
        design: +getComputedStyle(document.getElementById('designer')).zIndex,
        bili:   +getComputedStyle(document.getElementById('biliMask')).zIndex,
        dock:   +getComputedStyle(document.getElementById('btnDesigner').closest('.dock') || document.body).zIndex
      });
    })()"""))
    print('   ', z)
    chk('密码框在最顶（300）', z['pw'] == 300, str(z['pw']))
    chk('策划面板高于增益弹窗', z['design'] > z['bili'], '%s > %s' % (z['design'], z['bili']))
    chk('策划面板高于底部按钮', z['design'] > 70, str(z['design']))

    # 打开口令框 → 输密码 → 面板打开，此时弹增益窗应该排队
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.35)
    d.eval("document.getElementById('pwInput').value='first';document.getElementById('pwOk').click()")
    time.sleep(0.4)
    chk('输完口令面板已打开', d.eval("document.getElementById('designer').classList.contains('show')"))
    hit = d.eval("""(function(){
      var r = document.getElementById('designer').getBoundingClientRect();
      var e = document.elementFromPoint(r.left + r.width/2, r.top + 30);
      return e ? (e.closest('#designer') ? 'designer' : (e.id || e.className)) : 'null';
    })()""")
    chk('面板顶部命中的是面板自己', hit == 'designer', str(hit))

    # 全屏遮罩必须挡住底部按钮（box-shadow 挡不住点击）
    under = d.eval("""(function(){
      var b = document.getElementById('btnSfx');
      var r = b.getBoundingClientRect();
      var e = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
      return e ? (e.id || e.className || e.tagName) : 'null';
    })()""")
    chk('面板打开时底部按钮点不到（被遮罩挡住）', under != 'btnSfx', str(under))
    chk('遮罩层已显示', d.eval("document.getElementById('dMask').classList.contains('show')"))

    # 面板开着时请求弹增益窗 → 应排队（不显示）
    pend = d.eval("""(function(){
      var before = document.getElementById('biliMask').classList.contains('show');
      __sim.settle('rabbit');
      var after = document.getElementById('biliMask').classList.contains('show');
      return JSON.stringify({before: before, after: after});
    })()""")
    pj = json.loads(pend)
    print('   面板开着时 settle:', pend)
    chk('面板开着时不弹出增益窗', pj['after'] is False, str(pj))

    # 关面板 → 排队的弹窗应该出现
    d.eval("document.getElementById('dClose').click()")
    time.sleep(0.5)
    chk('关掉面板后增益弹窗补弹',
        d.eval("document.getElementById('biliMask').classList.contains('show')"),
        str(d.eval("document.getElementById('biliMask').classList.contains('show')")))
    d.eval("document.getElementById('biliClose').click()")
    time.sleep(0.3)

    # ---------------- 2) 预演号加密 ----------------
    print('\n[2] 预演号加密')
    rows = json.loads(d.eval("""(function(){
      var out = [];
      for (var i = 0; i < 60; i++) {
        __pred.seed(7000 + i * 37);
        __sim.advance(3, true);
        var n0 = __pred.recalc();          // 第一次算
        var n1 = __pred.recalc();          // 再算一次（模拟 4 秒重算）
        out.push([__pred.now() === null ? '?' : '', n0, n1]);
      }
      return JSON.stringify(out);
    })()"""))
    # 上面那版没拿到 winner，重来
    rows = json.loads(d.eval("""(function(){
      var out = [];
      for (var i = 0; i < 80; i++) {
        __pred.seed(7000 + i * 37);
        __sim.advance(3, true);
        var w = __pred.now();               // 先算胜负
        __pred.recalc();
        var n0 = +__pred.num();             // 触发一次 paintPred 生成数字
        __pred.recalc();
        var n1 = +__pred.num();
        out.push({ w: w, a: n0, b: n1 });
      }
      return JSON.stringify(out);
    })()"""))

    def kind(v):
        if v % 2 == 0 and v % 3 != 0 and v % 5 != 0:
            return 'rabbit'
        if v % 3 == 0 and v % 2 != 0 and v % 5 != 0:
            return 'slime'
        if v % 5 == 0 and v % 2 != 0 and v % 3 != 0:
            return 'apple'
        return 'none'

    bad_len = [r for r in rows if not (100000 <= (r['a'] or 0) <= 999999)]
    bad_kind = [r for r in rows if kind(r['a']) != r['w']]
    same = [r for r in rows if r['a'] == r['b']]
    print('    样本 %d：长度异常 %d / 类别不符 %d / 连续两次相同 %d'
          % (len(rows), len(bad_len), len(bad_kind), len(same)))
    print('    例：', [(r['w'], r['a']) for r in rows[:4]])
    chk('都是六位数', not bad_len, str(bad_len[:2]))
    chk('数字类别与赢家一致（2/3/5 的倍数互斥）', not bad_kind, str(bad_kind[:2]))
    chk('每次重算都换一个号', not same, '重复 %d 个' % len(same))

    # 三类都要出现，且互不重合
    kinds = set(kind(r['a']) for r in rows)
    chk('三类编码都出现过', kinds == {'rabbit', 'slime', 'apple'}, str(kinds))

    # ---------------- 3) 苹果红灯不可取消 ----------------
    print('\n[3] 苹果红灯')
    d.eval('__sim.pause(); __sim.setAuto(true)')
    res = json.loads(d.eval("""(function(){
      var out = [];
      for (var i = 0; i < 6; i++) {
        __pred.seed(4200 + i * 91);
        __sim.advance(6, true);
        // 强制进入 idle 再触发
        __sim.forceApple();
        var t0 = __pred.total();
        out.push(+t0.toFixed(2));
        // 立刻把两边奶满，看会不会取消
        __sim.setHp('rabbit', 1.0); __sim.setHp('slime', 1.0);
        __sim.advance(2, true);
      }
      return JSON.stringify(out);
    })()"""))
    print('    每次的倒计时总长:', res)
    # v3.4.11：4 盏固定 2.0s + 第 5 盏 1~3s 随机
    chk('总长 = 4×2.0 + 随机(1~3) = 9.0 ~ 11.0',
        all(8.95 <= t <= 11.05 for t in res), str(res))
    chk('第 5 盏时长确实随机（不是固定值）', len(set(round(t, 1) for t in res)) > 1, str(res))

    live = json.loads(d.eval("""(function(){
      __pred.seed(5555);
      __sim.advance(6, true);
      __sim.forceApple();
      var p0 = __sim.state().apple.phase;
      __sim.setHp('rabbit', 1.0); __sim.setHp('slime', 1.0);   // 奶满
      __sim.advance(1.5, true);
      var p1 = __sim.state().apple.phase;
      __sim.setHp('rabbit', 1.0); __sim.setHp('slime', 1.0);
      __sim.advance(1.5, true);
      var p2 = __sim.state().apple.phase;
      return JSON.stringify({p0: p0, p1: p1, p2: p2, lit: __sim.state().apple.lit,
                             left: __sim.state().apple.left});
    })()"""))
    print('    奶满后状态:', live)
    chk('触发后奶满也不回 idle', live['p1'] != 'idle' and live['p2'] != 'idle', str(live))
    chk('灯在继续亮', live['lit'] >= 1, str(live['lit']))

    print('\n[4] 运行期报错')
    chk('无未捕获异常', d.eval('JSON.stringify(window.__errs)') == '[]', d.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)

print('\n通过 %d / 失败 %d' % (ok, fail))
sys.exit(0 if fail == 0 else 1)
