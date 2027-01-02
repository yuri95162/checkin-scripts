#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""福利吧论坛（万能的福利吧）预注册签到

环境变量：FULIBA_COOKIE
  浏览器登录 https://www.wnflb2023.com/ 后抓包复制的完整 Cookie；
  多个账号每行一行 Cookie。
可选变量：
  FULIBA_HOST      站点地址，默认 https://www.wnflb2023.com
  FULIBA_TIMEOUT   请求超时秒数，默认 25

说明：fuliba_prereg 插件要求连续签到 15（或 30）天转正，漏签会重置。
流程：GET 签到页取 formhash → 页面显示“今日已签到”则直接成功，否则
POST plugin.php?id=fuliba_prereg:checkin&ac=do（formhash），站点返回
302 Location 中 done=1 为今日签到成功，done=-2 为今日已签到（幂等成功）。
"""
import os
import re
import sys
import time

import requests

try:
    from notify import send as _notify_send
except Exception:
    _notify_send = None


def load_notify():
    """按 脚本目录 → 仓库根目录 → 青龙目录 查找 notify.py。"""
    if _notify_send is not None:
        return _notify_send
    script_path = os.path.abspath(__file__)
    candidates = [
        os.path.dirname(script_path),
        os.path.dirname(os.path.dirname(script_path)),
        "/ql/data/scripts",
        "/ql/scripts",
    ]
    for path in candidates:
        if not os.path.isdir(path):
            continue
        if path not in sys.path:
            sys.path.insert(0, path)
        try:
            from notify import send as notify_func
            return notify_func
        except Exception:
            continue
    return None


send_notify = load_notify()

HOST = (os.getenv("FULIBA_HOST") or "https://www.wnflb2023.com").rstrip("/")
TIMEOUT = int(os.getenv("FULIBA_TIMEOUT") or "25")
CHECKIN_URL = f"{HOST}/plugin.php?id=fuliba_prereg:checkin&mobile=2"
POST_URL = f"{HOST}/plugin.php?id=fuliba_prereg:checkin&ac=do"
UA = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
)


def extract_formhash(html):
    for tag in re.findall(r"<input\b[^>]*>", html, re.I):
        if re.search(r'name=["\']formhash["\']', tag, re.I):
            m = re.search(r'value=["\']([^"\']+)["\']', tag, re.I)
            if m:
                return m.group(1)
    m = re.search(r'name=["\']formhash["\'][^>]*value=["\']([^"\']+)["\']', html, re.I)
    return m.group(1) if m else ""


def parse_progress(html):
    m = re.search(r"已连续签到.*?class=[\"']n[\"'][^>]*>\s*(\d+)\s*</span>\s*<small>\s*/\s*(\d+)\s*天", html, re.S)
    if not m:
        m = re.search(r"已连续签到[^0-9]{0,40}(\d+)[^0-9]{0,20}/(\s*)(\d+)\s*天", html)
        if m:
            return int(m.group(1)), int(m.group(3))
        return None, None
    return int(m.group(1)), int(m.group(2))


def parse_remaining(html):
    m = re.search(r"距离转正还差[^0-9]{0,30}(\d+)", html)
    return int(m.group(1)) if m else None


def check_account(cookie, idx):
    cookie = cookie.strip()
    if not cookie:
        return False, "空 Cookie"
    headers = {"User-Agent": UA, "Cookie": cookie, "Accept-Language": "zh-CN,zh;q=0.9"}
    session = requests.Session()
    session.headers.update(headers)
    r = None
    for attempt in range(2):
        try:
            r = session.get(CHECKIN_URL, timeout=TIMEOUT, allow_redirects=True)
            break
        except requests.RequestException as exc:
            if attempt == 0:
                time.sleep(2)
                continue
            return False, f"请求签到页失败: {type(exc).__name__}"
    r.encoding = r.apparent_encoding or "utf-8"
    html = r.text
    if r.status_code != 200:
        return False, f"签到页 HTTP {r.status_code}"
    if re.search(r'name=["\']password2["\']', html, re.I) or "ac=register" in html:
        return False, "Cookie 无效或尚未预注册（签到页显示注册表单）"

    streak, total = parse_progress(html)
    remain = parse_remaining(html)
    progress = ""
    if streak is not None and total:
        progress = f"（连续 {streak}/{total} 天" + (f"，距转正还差 {remain} 天" if remain is not None else "") + "）"

    if "今日已签到" in html or "flp-done" in html:
        return True, "今日已签到" + progress

    formhash = extract_formhash(html)
    if not formhash:
        return False, "页面未找到 formhash（Cookie 可能失效或站点改版）"

    for attempt in range(2):
        try:
            r2 = session.post(
                POST_URL,
                data={"formhash": formhash},
                headers={"Referer": r.url},
                timeout=TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException as exc:
            if attempt == 0:
                time.sleep(2)
                continue
            return False, f"提交签到失败: {type(exc).__name__}"
        location = r2.headers.get("Location", "")
        m = re.search(r"[?&]done=(-?\d+)", location)
        if m:
            code = int(m.group(1))
            if code == 1:
                return True, "签到成功" + progress
            if code == -2:
                return True, "今日已签到" + progress
            return False, f"签到未成功（done={code}）"
        body = r2.text or ""
        if "请通过签到页上的按钮提交" in body or "formhash" in body:
            # 页面刷新后重取一次 formhash
            r3 = session.get(CHECKIN_URL, timeout=TIMEOUT)
            r3.encoding = r3.apparent_encoding or "utf-8"
            formhash = extract_formhash(r3.text)
            if formhash:
                continue
        return False, f"未识别到签到结果（HTTP {r2.status_code}）"
    return False, "提交签到失败（formhash 失效）"


def main():
    raw = os.getenv("FULIBA_COOKIE", "")
    cookies = [line.strip() for line in re.split(r"[\r\n]+", raw) if line.strip()]
    if not cookies:
        print("未配置 FULIBA_COOKIE 环境变量")
        return 1
    failed = 0
    summary = []
    print(f"共获取到 {len(cookies)} 个账号")
    for idx, cookie in enumerate(cookies, 1):
        ok, detail = check_account(cookie, idx)
        line = f"[账号{idx}] {'✅' if ok else '❌'} {detail}"
        print(line)
        summary.append(line)
        if not ok:
            failed += 1
        if idx < len(cookies):
            time.sleep(2)
    result = f"完成：成功 {len(cookies) - failed}，失败 {failed}"
    print(result)
    summary.append(result)
    if send_notify:
        try:
            send_notify("福利吧预注册签到", "\n".join(summary))
        except Exception as exc:
            print(f"通知发送失败: {exc}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
