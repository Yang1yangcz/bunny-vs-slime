# -*- coding: utf-8 -*-
"""密码框中文输入法自检：组合期间不误提交 / 上屏后回车能通过"""
import os
import sys
import time
import json

SKILL = r'C:\Users\yang1yang\.workbuddy\skills\bounce-duel-video'
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import record as R

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, 'duel-live.html').replace(os.sep, '/')
PORT = 9531
ok = fail = 0


def chk(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  OK   %s %s' % (name, extra))
    else:
        fail += 1
        print('  FAIL %s %s' % (name, extra))


p = R.start_chrome(os.path.join(BASE, '_pw_prof2'), 1400, 900, PORT)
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

    def val():
        return d.eval("document.getElementById('pwInput').value")

    def opened():
        return d.eval("document.getElementById('designer').classList.contains('show')")

    def bad():
        return d.eval("document.getElementById('pwBox').classList.contains('bad')")

    # v3.4.11：首局口令是 first，这里先伪造「上局兔子赢」让口令变成「少爷」，
    # 才能测中文输入法（输 English 测不出 IME）
    d.eval("localStorage.setItem('bunny_vs_slime_wins_v1', "
           "JSON.stringify({rabbit:5,slime:3,last:'rabbit'}))")
    d.send('Page.reload')
    for _ in range(80):
        time.sleep(0.25)
        if d.eval('!!window.__sim'):
            break
    time.sleep(0.5)

    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.3)

    print('\n[1] 组合期间按回车（输入法选词）')
    d.send('Input.imeSetComposition', {'text': 'zhe', 'selectionStart': 3, 'selectionEnd': 3})
    time.sleep(0.15)
    d.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter',
                                      'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13,
                                      'isComposing': True})
    time.sleep(0.2)
    chk('不被当成提交', not opened())
    chk('不清空输入框', val() == 'zhe', repr(val()))
    chk('不闪红框', not bad())

    print('\n[2] 上屏 → 继续输入（还没打过一局，默认口令是「少爷」）')
    d.send('Input.insertText', {'text': '少'})
    time.sleep(0.12)
    chk('第一字上屏', val() == '少', repr(val()))
    d.send('Input.imeSetComposition', {'text': 'ye', 'selectionStart': 2, 'selectionEnd': 2})
    time.sleep(0.12)
    d.send('Input.insertText', {'text': '爷'})
    time.sleep(0.15)
    chk('两字拼完', val() == '少爷', repr(val()))

    print('\n[3] 组合结束后回车提交')
    d.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter',
                                      'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
    time.sleep(0.4)
    chk('面板打开', opened())
    chk('输入框没有红框', not bad())

    print('\n[4] 另外两个口令')
    # 切到史莱姆赢：直接验证面板口令映射（通过重复走流程太慢，这里只测错口令会被清空）
    d.eval("document.getElementById('designer').classList.remove('show')")
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.3)
    d.send('Input.insertText', {'text': '折原酱'})
    time.sleep(0.1)
    d.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter',
                                      'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
    time.sleep(0.3)
    chk('错口令被清空并标红', (not opened()) and val() == '' and bad(),
        'open=%s val=%r bad=%s' % (opened(), val(), bad()))

    print('\n[5] 显示开关（type 恒为 text，只切 .masked）')
    d.eval("document.getElementById('pwMask').classList.add('show')")
    time.sleep(0.2)
    d.eval("document.getElementById('pwInput').value='折原酱'")

    probe = """(function(){
      var i = document.getElementById('pwInput');
      var cs = getComputedStyle(i);
      var e = document.getElementById('pwEye');
      return JSON.stringify({
        type: i.type,
        masked: i.classList.contains('masked'),
        sec: cs.webkitTextSecurity || cs.textSecurity || '',
        btn: e ? e.textContent : '',
        supported: !!(window.CSS && CSS.supports && CSS.supports('-webkit-text-security', 'disc'))
      });
    })()"""

    st0 = json.loads(d.eval(probe))
    chk('输入框 type=text（IME 才不会被锁英文）', st0['type'] == 'text', st0['type'])
    chk('默认遮住（text-security: disc）', st0['masked'] and st0['sec'] == 'disc', str(st0))
    chk('浏览器支持 text-security', st0['supported'], str(st0['supported']))

    d.eval("document.getElementById('pwEye').click()")
    time.sleep(0.15)
    st1 = json.loads(d.eval(probe))
    chk('点一下变明文', (not st1['masked']) and st1['sec'] != 'disc', str(st1))
    chk('按钮文字变「隐藏」', st1['btn'] == '隐藏', st1['btn'])

    d.eval("document.getElementById('pwEye').click()")
    time.sleep(0.15)
    st2 = json.loads(d.eval(probe))
    chk('再点回圆点', st2['masked'] and st2['sec'] == 'disc', str(st2))

    d.eval("document.getElementById('pwEye').click()")
    time.sleep(0.1)
    d.eval("document.getElementById('pwNo').click()")
    time.sleep(0.2)
    d.eval("document.getElementById('btnDesigner').click()")
    time.sleep(0.35)
    st3 = json.loads(d.eval(probe))
    chk('重新打开回到遮住', st3['masked'] and st3['sec'] == 'disc', str(st3))

    print('\n[6] 运行期报错')
    chk('无未捕获异常', d.eval('JSON.stringify(window.__errs)') == '[]', d.eval('JSON.stringify(window.__errs)'))
finally:
    p.terminate()
    time.sleep(0.3)

print('\n通过 %d / 失败 %d' % (ok, fail))
sys.exit(0 if fail == 0 else 1)
