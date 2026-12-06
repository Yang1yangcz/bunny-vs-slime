# -*- coding: utf-8 -*-
"""把 live.template.html 的占位符替换成 base64 图片，产出可直接双击运行的单文件 HTML。"""
import base64
import io
import os

BASE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(BASE, 'live.template.html')
OUT = os.path.join(BASE, 'duel-live.html')

ASSETS = {
    '__IMG_A__': ('art/a.png', 'png'),
    '__IMG_B__': ('art/b.png', 'png'),
    '__IMG_HAMMER__': ('props/hammer.png', 'png'),
    '__IMG_ICE__': ('assets/src/iceland.jpg', 'jpeg'),
    '__IMG_DUCK__': ('art/duck.png', 'png'),      # v3.0 摇摆鸭
    '__IMG_QR__': ('assets/src/qr.png', 'png'),   # v3.0 弹窗二维码（指向仓库）
    '__IMG_APPLE__': ('art/apple.webp', 'webp'),  # v3.2 苹果
    '__IMG_F1__': ('art/f1.webp', 'webp'),        # v3.2 F1 赛车
}

# v3.3 F1 BGM（音频单独一张表，mime 是 audio/mpeg）
AUDIO = {
    '__AUD_A__': 'audio/f1-a.mp3',   # 第一段：律动循环
    '__AUD_B__': 'audio/f1-b.mp3',   # 第二段：脉冲推进
    '__AUD_R__': 'audio/f1-r.mp3',   # 发车 riser
    '__AUD_C__': 'audio/f1-c.mp3',   # 冲线主段
    # v3.4 冰岛 BGM（Cafuné · 73 BPM 四块，由 _build_ice_music.py 生成）
    '__AUD_HIT__': 'audio/ice-one.mp3',  # 冰冰冰·单次（从三连里切出来的最后一下）
    '__AUD_I1__': 'audio/ice-1.mp3',     # 第 1 段  纯伴奏
    '__AUD_I2__': 'audio/ice-2.mp3',     # 第 2 段 +人声 0.12（循环）
    '__AUD_I3__': 'audio/ice-3.mp3',     # 第 3 段 +人声 0.22
    '__AUD_I4__': 'audio/ice-4.mp3',     # 第 4 段 +人声 0.28（循环）
    '__AUD_I5__': 'audio/ice-5.mp3',     # 第 5 段 +人声 0.30（长段 64s）
}

src = io.open(TPL, encoding='utf-8').read()

for key, item in ASSETS.items():
    rel, mime = item
    path = os.path.join(BASE, rel)
    raw = open(path, 'rb').read()
    uri = 'data:image/%s;base64,%s' % (mime, base64.b64encode(raw).decode('ascii'))
    if key not in src:
        raise SystemExit('模板里找不到占位符 ' + key)
    src = src.replace(key, uri)
    print('%-14s %6.1f KB  %s' % (os.path.basename(rel), len(raw) / 1024, mime))

for key, rel in AUDIO.items():
    path = os.path.join(BASE, rel)
    raw = open(path, 'rb').read()
    uri = 'data:audio/mpeg;base64,' + base64.b64encode(raw).decode('ascii')
    if key not in src:
        raise SystemExit('模板里找不到占位符 ' + key)
    src = src.replace(key, uri)
    print('%-14s %6.1f KB  audio/mpeg' % (os.path.basename(rel), len(raw) / 1024))

io.open(OUT, 'w', encoding='utf-8', newline='\n').write(src)
print('-> %s  (%.0f KB)' % (OUT, os.path.getsize(OUT) / 1024))
