# -*- coding: utf-8 -*-
"""v3.4.6 自检：层级 / 预演副作用隔离 / 音效收敛

跑法：python _test_v46.py
"""
import base64
import json
import os
import sys
import time

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html')
PROF = os.path.join(BASE, '_t46_prof')
os.makedirs(os.path.join(BASE, 'shots'), exist_ok=True)

PORT = 9520
ok = fail = 0


def chk(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  OK   %s %s' % (name, extra))
    else:
        fail += 1
        print('  FAIL %s %s' % (name, extra))


def main():
    p = R.start_chrome(PROF, 1500, 950, PORT)
    try:
        d = R.CDP(R.page_ws(PORT))
        d.send('Page.enable')
        d.send('Runtime.enable')
        d.send('Emulation.setDeviceMetricsOverride',
               {'width': 1500, 'height': 950, 'deviceScaleFactor': 1, 'mobile': False})
        d.send('Page.addScriptToEvaluateOnNewDocument',
               {'source': 'window.__errs=[];window.onerror=function(m){__errs.push(String(m))};'})
        d.send('Page.navigate', {'url': 'file:///' + HTML.replace('\\', '/')})
        for _ in range(80):
            time.sleep(0.2)
            if d.eval('!!window.__sim'):
                break
        time.sleep(0.6)
        d.eval("document.getElementById('btnSfx').click();document.getElementById('btnSfx').click();")
        time.sleep(0.5)

        # ---------- 1) 层级（v3.4.10 起：口令框 300 > 策划面板 260 > 增益弹窗 220） ----------
        print('\n[1] 层级')
        d.eval("document.getElementById('btnDesigner').click()")
        time.sleep(0.4)
        pw_z = d.eval("getComputedStyle(document.getElementById('pwMask')).zIndex")
        chk('密码框层级最高', int(pw_z) == 300, 'z=%s' % pw_z)
        chk('密码框可点', d.eval("""(function(){var r=document.getElementById('pwBox').getBoundingClientRect();
            var e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
            return e && (e.id==='pwBox'||e.closest('#pwBox')!==null);})()"""))

        d.eval("document.getElementById('pwInput').value='first';document.getElementById('pwOk').click()")
        time.sleep(0.4)
        chk('策划面板打开', d.eval("document.getElementById('designer').classList.contains('show')"))
        chk('策划面板 260', int(d.eval("getComputedStyle(document.getElementById('designer')).zIndex")) == 260)

        # v3.4.10：面板盖在增益弹窗之上，所以面板开着时弹窗应该排队不显示
        d.eval("document.getElementById('biliMask').classList.add('show')")
        time.sleep(0.35)
        chk('增益弹窗 220 < 策划面板 260',
            int(d.eval("getComputedStyle(document.getElementById('biliMask')).zIndex")) == 220)
        chk('策划面板盖住增益弹窗（命中面板自己）', d.eval("""(function(){
            var r=document.getElementById('designer').getBoundingClientRect();
            var e=document.elementFromPoint(r.left+r.width/2, r.top+30);
            return e && e.closest('#designer')!==null;})()"""))
        d.eval("document.getElementById('biliMask').classList.remove('show')")
        time.sleep(0.25)
        chk('关掉增益弹窗后策划面板还在', d.eval("document.getElementById('designer').classList.contains('show')"))

        # ---------- 2) 预演不会关掉策划面板（真实等 9s，跨 2 个周期） ----------
        print('\n[2] 预演副作用（真实时间等 9s）')
        d.eval('__sim.pause(); __sim.setAuto(true)')
        d.eval("document.getElementById('designer').classList.add('show')")
        time.sleep(9.2)
        chk('9s 后策划面板仍在', d.eval("document.getElementById('designer').classList.contains('show')"))
        d.eval("document.getElementById('designer').classList.remove('show')")

        # ---------- 3) 预演不污染 lastWinner / 横幅 ----------
        print('\n[3] 预演状态隔离')
        out = d.eval("""(function(){
          for (var i=0;i<4;i++){
            var seed=520+i*131;
            __pred.seed(seed); __sim.advance(25,true);
            var b0=__pred.lw(), r=__pred.now(), b1=__pred.lw();
            if (b0!==b1) return 'POLLUTED seed '+seed+': '+b0+' -> '+b1;
          }
          return 'CLEAN';
        })()""")
        chk('lastWinner 不被预演改写', out == 'CLEAN', out)

        bres = d.eval("""(function(){
          __pred.setBanner('摇摆鸭加入兔子', 3.0);
          var b0=__pred.banner();
          __pred.now();
          var b1=__pred.banner();
          return JSON.stringify({b0:b0,b1:b1});
        })()""")
        bb = json.loads(bres)
        chk('横幅不被预演收掉', bb['b1']['t'] > 0 and bb['b1']['show'], bres)

        # ---------- 4) 预演不建音频节点 ----------
        print('\n[4] 预演音频节点')
        n = d.eval("""(function(){
          var co=AudioContext.prototype.createOscillator, cb=AudioContext.prototype.createBufferSource;
          var n=0,no=0;
          AudioContext.prototype.createOscillator=function(){no++;return co.apply(this,arguments)};
          AudioContext.prototype.createBufferSource=function(){n++;return cb.apply(this,arguments)};
          var t0=performance.now(); var w=__pred.now(); var ms=performance.now()-t0;
          AudioContext.prototype.createOscillator=co; AudioContext.prototype.createBufferSource=cb;
          return JSON.stringify({osc:no, buf:n, ms:+ms.toFixed(1), w:w});
        })()""")
        nn = json.loads(n)
        chk('预演 0 个 oscillator', nn['osc'] == 0, str(nn))
        chk('预演 0 个 bufferSource', nn['buf'] == 0, str(nn))
        chk('单次预演 < 60ms', nn['ms'] < 60, '%sms' % nn['ms'])

        # ---------- 5) 一局真实音效数量 ----------
        print('\n[5] 音效收敛（60s 对局）')
        cnt = d.eval("""(function(){
          var co=AudioContext.prototype.createOscillator, cb=AudioContext.prototype.createBufferSource;
          var n=0,no=0,dk=0;
          AudioContext.prototype.createOscillator=function(){
            no++; if (((new Error()).stack||'').indexOf('sfxDuck')>=0) dk++;
            return co.apply(this,arguments)};
          AudioContext.prototype.createBufferSource=function(){n++;return cb.apply(this,arguments)};
          var osc=0,buf=0;
          [1234,777,2024].forEach(function(s){
            __pred.seed(s); __sim.advance(60,true);
          });
          AudioContext.prototype.createOscillator=co; AudioContext.prototype.createBufferSource=cb;
          return JSON.stringify({osc:no, buf:n, duck:dk});
        })()""")
        cc = json.loads(cnt)
        # 旧版 60s 一局：osc 511 / buf 124。目标是整体收敛三成以上
        chk('oscillator 总量收敛（旧 511 × 3 局）', cc['osc'] < 511 * 3 * 0.78,
            'osc=%d 鸭子=%d' % (cc['osc'], cc['duck']))
        chk('bufferSource 总量收敛（旧 124 × 3 局）', cc['buf'] < 124 * 3, 'buf=%d' % cc['buf'])

        # ---------- 6) 预演不扰动正式局 ----------
        print('\n[6] 预演扰动')
        pert = d.eval("""(function(){
          function run(seed, insert){
            __pred.seed(seed);
            var out=null;
            for (var i=0;i<200;i++){
              __sim.advance(0.5,true);
              if (insert && i%20===10) __pred.now();
              var s=__sim.state();
              if (s.over){ out=s.over; break; }
            }
            return out;
          }
          var bad=[];
          [11,222,3333,44444].forEach(function(s){
            var a=run(s,false), b=run(s,true);
            if (a!==b) bad.push(s+': '+a+' vs '+b);
          });
          return bad.length ? bad.join(' | ') : 'SAME';
        })()""")
        chk('直跑 vs 插预演结果一致', pert == 'SAME', pert)

        # ---------- 7) 无 JS 报错 ----------
        print('\n[7] 运行期报错')
        chk('无未捕获异常', d.eval('JSON.stringify(window.__errs)') == '[]', d.eval('JSON.stringify(window.__errs)'))

        s = d.send('Page.captureScreenshot', {'format': 'png'})
        open(os.path.join(BASE, 'shots', 'v46_final.png'), 'wb').write(base64.b64decode(s['data']))
    finally:
        p.terminate()
        time.sleep(0.3)

    print('\n通过 %d / 失败 %d' % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
