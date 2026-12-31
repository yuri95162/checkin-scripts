#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海底捞小程序每日签到
环境变量：HDL = openId@uid（多账号用换行、& 或 # 分隔）
说明：仅使用 requests，无第三方 server 依赖；登录用 openId/uid 换取 token。
"""

import os
import re
import sys
import json
import time
import warnings

import requests

warnings.filterwarnings("ignore")


def load_notify():
    """按 脚本目录 → 仓库根目录 → 青龙目录 查找 notify.py。"""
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

BASE = "https://superapp-public.kiwa-tech.com"
UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 27_3_1 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
    "MicroMessenger/8.0.81(0x18005136) NetType/WIFI Language/zh_CN"
)


def split_accounts(raw):
    items = []
    for line in re.split(r"[\r\n&#]+", raw or ""):
        line = line.strip()
        if not line:
            continue
        parts = line.split("@")
        if len(parts) >= 2 and parts[0] and parts[1]:
            items.append((parts[0].strip(), parts[1].strip()))
    return items


class Haidilao:
    def __init__(self, open_id, uid, index):
        self.open_id = open_id
        self.uid = uid
        self.index = index
        self.token = ""
        self.session = requests.Session()
        self.session.verify = False
        self.headers = {
            "Host": "superapp-public.kiwa-tech.com",
            "User-Agent": UA,
            "_haidilao_app_token": "",
            "content-type": "application/json",
            "xweb_xhr": "1",
            "appid": "15",
            "appversion": "4.113.0",
            "accept": "*/*",
            "accept-language": "zh-CN,zh;q=0.9",
            "referer": "https://servicewechat.com/wx1ddeb67115f30d1a/362/page-frame.html",
        }

    def post(self, path, payload=None):
        url = BASE + path
        try:
            r = self.session.post(url, headers=self.headers, json=payload or {}, timeout=25)
            return r.json()
        except Exception as e:
            print(f"[账号{self.index}] 请求异常 {path}: {e}")
            return None

    def login(self):
        payload = {
            "type": 1,
            "country": "CN",
            "codeType": 1,
            "business": "登录",
            "terminal": "会员小程序",
            "openId": self.open_id,
            "uid": self.uid,
        }
        res = self.post("/api/gateway/login/center/login/wechatLogin", payload)
        if not res or not res.get("success"):
            print(f"[账号{self.index}] 登录失败: {res}")
            return False
        data = res.get("data") or {}
        self.token = data.get("token") or ""
        if not self.token:
            print(f"[账号{self.index}] 登录未返回 token: {res}")
            return False
        self.headers["_haidilao_app_token"] = self.token
        self.headers["referer"] = (
            f"{BASE}/app-sign-in/?SignInToken={self.token}&source=MiniApp"
        )
        mobile = str(data.get("mobile") or "")
        masked = mobile[:3] + "****" + mobile[7:] if len(mobile) >= 7 else mobile
        print(
            f"[账号{self.index}] 登录成功：{data.get('nickName') or ''} "
            f"手机 {masked} ID {data.get('id') or ''}"
        )
        return True

    def member_info(self):
        res = self.post("/activity/wxapp/applet/queryMemberCacheInfo", {"type": 1})
        if res and res.get("success"):
            d = res.get("data") or {}
            print(
                f"[账号{self.index}] 捞币：{d.get('coinNum')} "
                f"成长值：{d.get('growthValue')} 会员等级：{d.get('memberLevel')}"
            )
            return d
        print(f"[账号{self.index}] 查询会员信息失败: {res}")
        return None

    def signin(self):
        res = self.post("/activity/wxapp/signin/query", {})
        if not res or not res.get("success"):
            print(f"[账号{self.index}] 查询签到状态失败: {res}")
            return False
        d = res.get("data") or {}
        signin_or = d.get("signinOr", 0)
        details = d.get("signinQueryDetailList") or []
        signed_days = sum(1 for x in details if x.get("dailySigninStatus") == 2)
        today_status = None
        for x in details:
            if x.get("currentOr") == 1:
                today_status = x.get("dailySigninStatus")
                break
        print(
            f"[账号{self.index}] 签到活动：{d.get('activityName')} "
            f"今日状态：{today_status} 本期已签：{signed_days} 天"
        )
        if signin_or == 0 or today_status == 1:
            res2 = self.post("/activity/wxapp/signin/signin", {"signinSource": "MiniApp"})
            if res2 and res2.get("success"):
                print(f"[账号{self.index}] 签到成功")
            else:
                print(f"[账号{self.index}] 签到失败: {res2}")
                return False
        else:
            print(f"[账号{self.index}] 今日已签到")
        return True

    def fragment(self):
        res = self.post("/activity/wxapp/signin/queryFragment", {})
        if res and res.get("success"):
            d = res.get("data") or {}
            print(
                f"[账号{self.index}] 拼图碎片：{d.get('total')} "
                f"失效时间：{d.get('expireDate')}"
            )

    def run(self):
        if not self.login():
            return False
        self.member_info()
        ok = self.signin()
        self.fragment()
        return ok


def main():
    raw = os.environ.get("HDL", "").strip()
    accounts = split_accounts(raw)
    if not accounts:
        print("未配置 HDL 环境变量（格式：openId@uid）")
        return 1
    print(f"共获取到 {len(accounts)} 个账号")
    failed = 0
    summary = []
    for idx, (open_id, uid) in enumerate(accounts, 1):
        ok = False
        try:
            ok = Haidilao(open_id, uid, idx).run()
            if not ok:
                failed += 1
        except Exception as e:
            failed += 1
            print(f"[账号{idx}] 执行异常: {e}")
        summary.append(f"账号{idx}: {'✅ 签到成功/已签到' if ok else '❌ 签到失败'}")
        if idx < len(accounts):
            time.sleep(2)
    if send_notify:
        try:
            send_notify("海底捞每日签到", "\n".join(summary))
        except Exception as e:
            print(f"通知发送失败: {e}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
