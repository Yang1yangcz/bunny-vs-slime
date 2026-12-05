# -*- coding: utf-8 -*-
"""
从 Cafuné 的伴奏 / 人声两轨切出冰岛 BGM 的四块，按 73 BPM 小节对齐。

  python _build_ice_music.py

产物（都在 audio/ 下）：
  ice-one.mp3  「冰冰冰」三连里切出来的单次冰（大招一下 / 每次命中叮一下）
  ice-1.mp3  第一块  12 小节  纯伴奏（没人声）
  ice-2.mp3  第二块   2 小节  伴奏 + 人声 0.10（极轻，像远处和声）→ 循环块
  ice-3.mp3  第三块  12 小节  伴奏 + 人声 0.34（略强但压在伴奏下）
  ice-4.mp3  第四块  12 小节  伴奏 + 人声 0.34 → 循环块

改段落就把 BARS 改成别的 (起, 止) 小节号再跑一遍，JS 侧不用动（每块文件自带长度）。
"""
import os
import subprocess
import wave

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
INST = os.path.join(os.path.expanduser('~'), 'Music', '1_Tek It - Cafuné_(Instrumental).wav')
# 原始「冰·冰·冰」三连：优先用仓库里那份，其次找 Downloads
ICE3 = os.path.join(BASE, 'audio', 'ice-hit.mp3')
if not os.path.exists(ICE3):
    ICE3 = os.path.join(os.path.expanduser('~'), 'Downloads', '冰冰冰.mp3')
VOX = os.path.join(os.path.expanduser('~'), 'Music', '1_Tek It - Cafuné_(Vocals).wav')

BPM = 73.17                      # 实测 73.17（用户给的 73），整首歌都是这个速度
BAR = 60.0 / BPM * 4             # 一小节 3.28s

# (块号, 起始小节, 结束小节, 人声增益, 人声淡入秒数)
BLOCKS = [
    (1, 0, 12, 0.00, 0.0),
    (2, 12, 14, 0.10, 1.2),
    (3, 14, 26, 0.34, 1.6),
    (4, 26, 38, 0.34, 0.0),
]

SR = 44100


def load(path):
    w = wave.open(path, 'rb')
    assert w.getframerate() == SR, '采样率不是 44100'
    n, ch = w.getnframes(), w.getnchannels()
    x = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, ch).astype(np.float32) / 32768.0
    return x  # 保持双声道


def write_wav(path, x):
    y = np.clip(x, -1.0, 1.0)
    pcm = (y * 32767.0).astype(np.int16)
    w = wave.open(path, 'wb')
    w.setnchannels(x.shape[1])
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()


def build_ice_one():
    """三连里只留最后一下（350ms 起，自带尾音），做命中/大招的单次音效。"""
    if not os.path.exists(ICE3):
        print('跳过 ice-one.mp3：找不到 %s' % ICE3)
        return
    out = os.path.join(BASE, 'audio', 'ice-one.mp3')
    subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-i', ICE3, '-ss', '0.344', '-t', '0.474',
         '-af', 'afade=t=in:st=0:d=0.005,afade=t=out:st=0.434:d=0.04',
         '-ac', '1', '-ar', '44100', '-codec:a', 'libmp3lame', '-b:a', '128k', out],
        check=True,
    )
    print('ice-one.mp3  %.2fs  %6.0f KB' % (0.474, os.path.getsize(out) / 1024))


def main():
    build_ice_one()
    inst = load(INST)
    vox = load(VOX)
    assert len(inst) == len(vox), '两轨长度不一致'
    total = len(inst) / SR
    print('伴奏 %.2fs / 人声 %.2fs   BPM %.2f 一小节 %.3fs' % (total, len(vox) / SR, BPM, BAR))

    tmpdir = os.path.join(BASE, '_ice_tmp')
    os.makedirs(tmpdir, exist_ok=True)

    for idx, a, b, vgain, vfade in BLOCKS:
        s0, s1 = int(round(a * BAR * SR)), int(round(b * BAR * SR))
        seg_i = inst[s0:s1].copy()
        seg_v = vox[s0:s1].copy()
        n = len(seg_i)

        # 人声包一层淡入，避免「啪」地冒出来
        if vgain > 0:
            env = np.full(n, vgain, dtype=np.float32)
            if vfade > 0:
                k = min(n, int(vfade * SR))
                env[:k] *= np.linspace(0.0, 1.0, k, dtype=np.float32)
            seg_i += seg_v * env[:, None]

        # 8ms 边缘淡入淡出，切口不爆音
        e = min(n, int(0.008 * SR))
        ramp = np.linspace(0.0, 1.0, e, dtype=np.float32)[:, None]
        seg_i[:e] *= ramp
        seg_i[-e:] *= ramp[::-1]

        # 峰值归一到 -1 dBFS（混人声后可能过 0）
        peak = float(np.max(np.abs(seg_i))) or 1.0
        seg_i *= min(1.0, 0.891 / peak)

        wav = os.path.join(tmpdir, 'ice-%d.wav' % idx)
        mp3 = os.path.join(BASE, 'audio', 'ice-%d.mp3' % idx)
        write_wav(wav, seg_i)
        subprocess.run(
            ['ffmpeg', '-v', 'error', '-y', '-i', wav, '-codec:a', 'libmp3lame',
             '-b:a', '112k', '-ar', '44100', mp3],
            check=True,
        )
        print('ice-%d.mp3  %5.2fs  %5.2fs→%5.2fs  vox %.2f  %6.0f KB'
              % (idx, n / SR, s0 / SR, s1 / SR, vgain, os.path.getsize(mp3) / 1024))

    # 清理中间 wav
    for f in os.listdir(tmpdir):
        os.remove(os.path.join(tmpdir, f))
    os.rmdir(tmpdir)


if __name__ == '__main__':
    main()
