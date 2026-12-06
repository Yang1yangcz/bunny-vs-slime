# -*- coding: utf-8 -*-
"""
从 Cafuné 的伴奏 / 人声两轨切出冰岛 BGM 的四块，按 73 BPM 小节对齐。

  python _build_ice_music.py

产物（都在 audio/ 下）：
  ice-one.mp3  「冰冰冰」三连里切出来的单次冰（大招一下 / 每次命中叮一下）
  ice-1.mp3  第 1 段  0.00–6.56   纯伴奏
  ice-2.mp3  第 2 段  6.56–13.08  人声 0.12  → 第一阶段的循环块
  ice-3.mp3  第 3 段 13.08–19.60  人声 0.22
  ice-4.mp3  第 4 段 19.60–26.12  人声 0.28  → 第二阶段的循环块
  ice-5.mp3  第 5 段 26.12–90.12  人声 0.30  → 第三阶段（原曲只剩这一段，截 64s）

切点直接取 Premiere 工程「音乐 - 副本.prproj」里那五刀，不要自己按小节重算。
JS 侧不用动（每个文件自带长度）。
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

# (段号, 起始秒, 结束秒, 人声增益, 人声淡入秒数) —— 切点来自 Premiere 工程
BLOCKS = [
    (1, 0.00, 6.56, 0.00, 0.0),
    (2, 6.56, 13.08, 0.12, 0.5),
    (3, 13.08, 19.60, 0.22, 0.5),
    (4, 19.60, 26.12, 0.28, 0.5),
    (5, 26.12, 90.12, 0.30, 0.8),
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
        s0, s1 = int(round(a * SR)), int(round(b * SR))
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
