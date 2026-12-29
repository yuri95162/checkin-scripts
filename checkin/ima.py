#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ima 每日登录福利签到（基于 Jimxiejingrong/ima-qiandao 协议，凭据走环境变量）"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

NAME = "ima"
BASE_URL = "https://ima.qq.com"
REFRESH_URL = BASE_URL + "/cgi-bin/auth_login/refresh"
ACTIVITY_INFO_URL = BASE_URL + "/cgi-bin/daily_login_activity/get_activity_info"
CHECK_IN_URL = BASE_URL + "/cgi-bin/daily_login_activity/check_in"
FROM_BROWSER_IMA = "1"
EXTENSION_VERSION = "5.17.2"
CHECKIN_TYPE_DAILY = 1
CHECKIN_TYPE_WEEKLY_BONUS = 2
STATUS_CLAIMED = 2
STATUS_AVAILABLE = 3
CRED_FILE = Path(__file__).resolve().with_name("ima_credentials.json")


def _to_int32(value):
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value >= 0x80000000 else value


def bkn(token):
    result = 5381
    for ch in token:
        result += _to_int32(_to_int32(result) << 5) + ord(ch)
    return _to_int32(result) & 0x7FFFFFFF


def http_post_json(url, body, headers, timeout=20):
    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except ValueError:
            raise RuntimeError(f"HTTP {exc.code}: {raw[:200]}") from None


def load_credentials():
    cred = {}
    if CRED_FILE.exists():
        try:
            cred = json.loads(CRED_FILE.read_text(encoding="utf-8"))
        except Exception:
            cred = {}
    cred["ima_uid"] = os.environ.get("IMA_UID") or cred.get("ima_uid") or ""
    cred["ima_guid"] = os.environ.get("IMA_GUID") or cred.get("ima_guid") or ""
    cred["refresh_token"] = os.environ.get("IMA_REFRESH_TOKEN") or cred.get("refresh_token") or ""
    cred["uid_type"] = str(os.environ.get("IMA_UID_TYPE") or cred.get("uid_type") or "2")
    return cred


def build_cookie(cred, token):
    return "; ".join([
        "IMA-UID=%s" % cred["ima_uid"],
        "IMA-TOKEN=%s" % token,
        "IMA-REFRESH-TOKEN=%s" % cred["refresh_token"],
        "UID-TYPE=%s" % cred["uid_type"],
        "IMA-GUID=%s" % cred["ima_guid"],
        "PLATFORM=H5",
    ])


def auth_headers(cookie, token=None):
    headers = {
        "Content-Type": "application/json",
        "from_browser_ima": FROM_BROWSER_IMA,
        "extension_version": EXTENSION_VERSION,
        "x-ima-cookie": cookie,
    }
    if token:
        headers["x-ima-bkn"] = str(bkn(token))
    return headers


def refresh_access_token(cred):
    device_cookie = "IMA-GUID=%s; PLATFORM=H5" % cred["ima_guid"]
    body = {"userId": cred["ima_uid"], "refreshToken": cred["refresh_token"], "tokenType": -1}
    data = http_post_json(REFRESH_URL, body, auth_headers(device_cookie))
    token = data.get("token")
    if data.get("code") != 0 or not token:
        raise RuntimeError(f"刷新登录失败: code={data.get('code')} msg={data.get('msg')}")
    return token


def find_item(info, top):
    for item in info.get("infos") or []:
        if item.get("top") == top:
            return item
    return None


def main():
    cred = load_credentials()
    missing = [k for k in ("ima_uid", "ima_guid", "refresh_token") if not cred.get(k)]
    if missing:
        print(f"[{NAME}] 未配置 IMA_* 凭据（缺少 {', '.join(missing)}），跳过。")
        return 1
    try:
        token = refresh_access_token(cred)
        cookie = build_cookie(cred, token)
        info = http_post_json(ACTIVITY_INFO_URL, {}, auth_headers(cookie, token))
        if info.get("code") != 0:
            raise RuntimeError(f"查询活动失败: code={info.get('code')} msg={info.get('msg')}")
        today = find_item(info, "今日")
        if today is None:
            raise RuntimeError("未找到今日条目，活动可能已改版")
        parts = []
        if today.get("status") == STATUS_AVAILABLE:
            resp = http_post_json(CHECK_IN_URL, {"type": CHECKIN_TYPE_DAILY}, auth_headers(cookie, token))
            if resp.get("code") == 0:
                reward = resp.get("rewardReceived") or today.get("reward") or "奖励"
                parts.append(f"签到成功 +{reward}")
            else:
                parts.append(f"签到返回 code={resp.get('code')} msg={resp.get('msg')}")
        elif today.get("status") == STATUS_CLAIMED:
            parts.append("今天已签到")
        else:
            parts.append(f"今天不可签到 (status={today.get('status')})")
        bonus = find_item(info, "满签奖励")
        if bonus is not None and bonus.get("status") == STATUS_AVAILABLE:
            resp = http_post_json(CHECK_IN_URL, {"type": CHECKIN_TYPE_WEEKLY_BONUS}, auth_headers(cookie, token))
            if resp.get("code") == 0:
                parts.append("满签奖励已领取")
        if info.get("checkin_days") is not None:
            parts.append(f"连签 {info.get('checkin_days')} 天")
        if info.get("total_reward_points") is not None:
            parts.append(f"累计 {info.get('total_reward_points')} 算力")
        print(f"[{NAME}] " + "；".join(parts))
        return 0
    except Exception as exc:
        print(f"[{NAME}] ❌ {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
