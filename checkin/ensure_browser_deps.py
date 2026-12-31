#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""雨云签到运行依赖自检/自愈：Xvfb + Chromium + ChromeDriver。

背景：面板以 Docker 部署，固件/镜像更新会重建容器，容器可写层里 apk 装的包
（xvfb / chromium / chromium-chromedriver）会全部丢失；这三个包只有雨云签到用，
为此不单独做镜像，改为在面板启动时（以及需要时手动）跑本脚本补装。
脚本只依赖标准库，可重复执行：依赖齐全时直接退出，不产生副作用。
"""
import shutil
import subprocess
import sys

BINS = [
    ("Xvfb", "xvfb"),
    ("chromium", "chromium"),
    ("chromedriver", "chromium-chromedriver"),
]


def version(cmd):
    try:
        argv = [cmd, "-help"] if cmd == "Xvfb" else [cmd, "--version"]
        out = subprocess.run(argv, capture_output=True, text=True, timeout=15)
        text = (out.stdout or out.stderr).strip()
        if not text:
            return "unknown"
        first = text.splitlines()[0]
        return "X.Org Xvfb" if cmd == "Xvfb" else first
    except Exception as e:
        return f"版本未知({e})"


def main():
    missing = sorted({pkg for bin_name, pkg in BINS if not shutil.which(bin_name)})
    if not missing:
        print("依赖齐全：" + " / ".join(f"{b} ({version(b)})" for b, _ in BINS))
        return 0

    print("缺少依赖，开始安装：" + " ".join(missing))
    r = subprocess.run(["apk", "add", "--no-cache", *missing])
    if r.returncode != 0:
        print(f"apk add 失败，退出码 {r.returncode}", file=sys.stderr)
        return 1

    still = [b for b, _ in BINS if not shutil.which(b)]
    if still:
        print("安装后仍缺少可执行文件：" + ", ".join(still), file=sys.stderr)
        return 1
    print("安装完成：" + " / ".join(f"{b} ({version(b)})" for b, _ in BINS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
