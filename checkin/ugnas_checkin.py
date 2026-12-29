#!/usr/bin/env python3
"""绿联云社区每日签到。"""
import os
import re
import requests

PAGE = "https://club.ugnas.com/plugin.php?id=ugreen_checkin"


def checkin(cookie):
    with requests.Session() as s:
        s.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36",
            "Cookie": cookie,
            "Referer": PAGE,
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        page = s.get(PAGE, timeout=25)
        page.raise_for_status()
        if "login" in page.url or not re.search(
            r"ugreen-checkin-submit|ugreen_checkin", page.text
        ):
            return False, "未找到签到页，请检查 Cookie 是否失效"
        match = re.search(r"formhash=([a-f0-9]{8})", page.text, re.I)
        if not match:
            match = re.search(
                r"""name=["']formhash["'][^>]*?value=["']([a-f0-9]+)["']""",
                page.text, re.I,
            )
        if not match:
            return False, "未找到 formhash，请检查登录状态"
        resp = s.post(
            PAGE + "&action=sign",
            data={"checkinsubmit": "yes", "formhash": match[1]},
            headers={"X-Requested-With": "XMLHttpRequest"},
            timeout=25,
        )
        resp.raise_for_status()
        data = resp.json()
    if not isinstance(data, dict):
        return False, "接口响应格式异常"
    msg = str(data.get("message") or "")
    if data.get("already_signed") or re.search("已(?:经)?签到", msg):
        return True, "今日已签到"
    if data.get("success") in (True, 1, "1", "true"):
        days = str(data.get("streak_days") or "")
        return True, "签到成功" + (f"（连续 {days} 天）" if days.isdigit() else "")
    return False, "签到失败，请检查 Cookie 和社区签到页"


def main():
    raw = os.getenv("UGNAS_COOKIE", "")
    cookies = [c.strip() for c in re.split(r"\n+|&&", raw) if c.strip()]
    if not cookies:
        print("[绿联云] 未配置 UGNAS_COOKIE")
        return 1
    failed = False
    for i, cookie in enumerate(cookies, 1):
        try:
            ok, msg = checkin(cookie)
        except (requests.RequestException, ValueError, UnicodeError) as exc:
            ok, msg = False, f"请求或响应异常（{type(exc).__name__}）"
        print(f"[绿联云] 账号{i} {'✅' if ok else '❌'} {msg}")
        failed |= not ok
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
