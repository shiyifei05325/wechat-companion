# -*- coding: utf-8 -*-
"""
检测热点微基准（无需真实微信）：
用合成 1180x900 窗口量化“签名计算 / 气泡识别”两条热路径的耗时，
用于性能回归对比与优化验证。仅依赖 numpy + 项目自身模块。

用法：
    python scripts/bench_detect.py
"""
import time
import types

import numpy as np

from wechat_companion import wx_detect as detect

LAYOUT = types.SimpleNamespace(
    w=1180,
    h=900,
    nav_w=79,
    list_r=285,
    input_top=782,
    message_area=(292, 60, 1120, 762),
)

WATCH = detect.watch_rect(LAYOUT)


def _blank():
    img = np.zeros((900, 1180, 4), dtype=np.uint8)
    img[:, :] = (237, 237, 237, 255)
    return img


def _rect(img, x0, y0, x1, y1, color):
    img[y0:y1, x0:x1] = color


def synthetic(seed=0):
    """构造带气泡与头像杂色的 1180x900 BGRA 窗口画面。"""
    rng = np.random.default_rng(seed)
    img = _blank()
    _rect(img, 320, 380, 560, 430, (255, 255, 255, 255))       # 对方白气泡
    _rect(img, 800, 480, 1050, 540, (105, 236, 149, 255))      # 自己绿气泡
    _rect(img, 330, 600, 640, 700, (238, 238, 240, 255))       # 对方灰气泡（新配色）
    _rect(img, 800, 640, 1060, 720, (159, 242, 157, 255))      # 自己浅绿气泡（新配色）
    noise = rng.integers(0, 256, (60, 60, 3), dtype=np.uint8)
    img[100:160, 30:90, :3] = noise                            # 头像杂色
    img[660:720, 1090:1150, :3] = noise
    return img


def _timeit(fn, n, label):
    fn()  # 预热
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    ms = (time.perf_counter() - t0) / n * 1000
    print(f"{label:<46} {ms:8.2f} ms/次   （{n} 次平均）")


def main():
    img = synthetic()
    region = img[WATCH[1]:WATCH[3], WATCH[0]:WATCH[2]]
    bg = detect._chat_background(img, LAYOUT)

    print("=" * 72)
    print("检测热点微基准（合成 1180x900 窗口）")
    print("=" * 72)
    # 每轮轮询都会走：区域截图 -> 区域签名 -> 基线比对
    _timeit(lambda: detect.region_signature(region), 300, "region_signature（watch 区域）")
    _timeit(lambda: detect.area_signature(img, WATCH), 200, "area_signature（整窗）")
    # 检测到变化后的气泡识别路径
    _timeit(lambda: detect.green_mask(img), 100, "green_mask（整窗）")
    _timeit(lambda: detect.other_bubble_mask(img, bg), 100, "other_bubble_mask（整窗）")
    _timeit(lambda: detect.find_all_bubbles(img, LAYOUT), 100, "find_all_bubbles（整窗 4 气泡）")


if __name__ == "__main__":
    main()
