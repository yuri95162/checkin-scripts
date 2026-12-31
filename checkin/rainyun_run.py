#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 Xvfb 虚拟显示下运行 rainyun.py（有头模式，Cap PoW 需要）。

找不到 Xvfb 时不再直接崩溃，而是提示后以无头模式回退运行 rainyun.py。
"""
import os
import shutil
import subprocess
import sys
import time
import runpy

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

# 面板等精简 Python 环境可能把 cv2/numpy 装在系统站点包；存在时才追加，避免硬编码路径
_extra_site = "/usr/lib/python3.12/site-packages"
if os.path.isdir(_extra_site) and _extra_site not in sys.path:
    sys.path.append(_extra_site)

xvfb = None
if not os.environ.get("DISPLAY"):
    xvfb_bin = shutil.which("Xvfb")
    if xvfb_bin:
        display = ":99"
        os.environ["DISPLAY"] = display
        xvfb = subprocess.Popen(
            [xvfb_bin, display, "-screen", "0", "1280x1024x24", "-nolisten", "tcp"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(2)
    else:
        print("⚠️ 未找到 Xvfb，将以无头模式运行 rainyun.py（Cap PoW 可能失败）")
try:
    runpy.run_path(os.path.join(BASE, "rainyun.py"), run_name="__main__")
finally:
    if xvfb:
        xvfb.terminate()
        try:
            xvfb.wait(timeout=5)
        except Exception:
            xvfb.kill()
