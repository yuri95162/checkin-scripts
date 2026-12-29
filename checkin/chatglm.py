#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""智谱清言每日签到：每日登录积分 + 每日任务（基于 zhaofan128/auto-checkin 协议）"""
import base64
import hashlib
import json
import os
import sys
import time
import uuid
from pathlib import Path

import requests

NAME = "智谱清言"
API_BASE = "https://chatglm.cn"
DAILY_LOGIN_URL = API_BASE + "/chatglm/member-api/member/daily_login_score"
USER_INFO_URL = API_BASE + "/chatglm/user-api/user/info"
REFRESH_URL = API_BASE + "/chatglm/user-api/user/refresh"
TASK_CENTER_URL = API_BASE + "/chatglm/agent-api/task/center"
TASK_CLICK_URL = API_BASE + "/chatglm/agent-api/task/click"
TASK_COMPLETE_URL = API_BASE + "/chatglm/agent-api/task/complete"
SIGN_SECRET = os.getenv("CHECKIN_CHATGLM_SIGN_SECRET", "").strip()
MOBILE_UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
APP_VERSION = "3.8.6"
CACHE_FILE = Path(os.getenv("CHECKIN_STATE_DIR") or Path(__file__).resolve().parent) / ".chatglm_token.json"
SESSION = requests.Session()


class AuthExpired(Exception):
    pass


def _jwt_payload(token):
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        data = json.loads(base64.urlsafe_b64decode(part))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _sign():
    raw = str(int(time.time() * 1000))
    digits = [int(c) for c in raw]
    check = (sum(digits) - digits[-2]) % 10
    timestamp = raw[:-2] + str(check) + raw[-1]
    nonce = uuid.uuid4().hex
    sign = hashlib.md5(f"{timestamp}-{nonce}-{SIGN_SECRET}".encode()).hexdigest()
    return timestamp, nonce, sign


def _number(value):
    if value is None:
        return None
    try:
        n = float(str(value))
    except (TypeError, ValueError):
        return None
    return int(n) if n.is_integer() else n


def _headers(token, refresh=False, device_token=""):
    timestamp, nonce, sign = _sign()
    device_id = str(_jwt_payload(token).get("device_id") or "")
    if not device_id and device_token:
        device_id = str(_jwt_payload(device_token).get("device_id") or "")
    headers = {
        "Content-Type": "application/json;charset=utf-8",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "User-Agent": MOBILE_UA,
        "App-Name": "chatglm_h5" if refresh else "chatglm",
        "X-Device-Id": device_id or uuid.uuid4().hex,
        "X-Request-Id": uuid.uuid4().hex,
        "X-App-Platform": "h5" if refresh else "android",
        "X-App-Version": "0.0.1" if refresh else APP_VERSION,
        "X-Timestamp": timestamp,
        "X-Nonce": nonce,
        "X-Sign": sign,
        "Authorization": "Bearer " + token,
        "Origin": API_BASE,
        "Referer": API_BASE + "/",
    }
    if refresh:
        headers.update({
            "Platform": "h5", "Version": "0.0.1", "fr": "",
            "X-App-fr": "", "X-Exp-Groups": "", "X-Device-Model": "",
            "X-Device-Brand": "", "X-app-site": "",
        })
    return headers


def _read_env_creds():
    raw = (os.environ.get("CHATGLM_TOKEN") or os.environ.get("CHECKIN_CHATGLM_TOKEN") or "").strip()
    refresh = (os.environ.get("CHATGLM_REFRESH_TOKEN") or os.environ.get("CHECKIN_CHATGLM_REFRESH_TOKEN") or "").strip()
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            raw = str(data.get("token") or data.get("access_token") or "")
            refresh = str(data.get("refresh_token") or refresh)
        except Exception:
            pass
    return raw, refresh


def load_creds():
    env_token, env_refresh = _read_env_creds()
    env_hash = hashlib.sha256(env_token.encode()).hexdigest() if env_token else ""
    cached = {}
    if CACHE_FILE.exists():
        try:
            cached = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            cached = {}
    # 环境变量里的 token 被手动更新时，丢弃旧缓存
    if cached and env_hash and cached.get("env_hash") != env_hash:
        cached = {}
    token = cached.get("token") or env_token
    refresh = cached.get("refresh_token") or env_refresh
    return token, refresh, env_hash


def write_private(path, data):
    import tempfile
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode="w", encoding="utf-8") as out:
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.replace(out.name, path)
        finally:
            out.close()
            if os.path.exists(out.name):
                os.unlink(out.name)


def save_cache(token, refresh, env_hash):
    try:
        write_private(CACHE_FILE, json.dumps({
            "token": token, "refresh_token": refresh, "env_hash": env_hash,
            "updated_at": int(time.time()),
        }, ensure_ascii=False))
    except Exception as exc:
        print(f"[{NAME}] 缓存写入失败: {exc}")


def request_json(method, url, token, body=None, refresh=False, device_token=""):
    headers = _headers(token, refresh=refresh, device_token=device_token)
    try:
        resp = SESSION.request(method, url, headers=headers, json=body, timeout=20)
    except requests.RequestException as exc:
        raise RuntimeError(f"请求失败: {exc}") from exc
    try:
        data = resp.json()
    except Exception:
        data = {}
    return resp.status_code, data


def do_refresh(refresh_token, device_token):
    status, payload = request_json("POST", REFRESH_URL, refresh_token, body={}, refresh=True, device_token=device_token)
    data = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    token = str(data.get("access_token") or "")
    new_refresh = str(data.get("refresh_token") or refresh_token)
    if status != 200 or not token:
        raise RuntimeError(f"续期失败 HTTP {status} {payload.get('message') or ''}".strip())
    return token, new_refresh


def call_with_refresh(method, url, token, refresh_token, env_hash, body=None, device_token=""):
    status, payload = request_json(method, url, token, body=body)
    code = payload.get("status") if isinstance(payload, dict) else None
    if status == 401 or code in (401, 40104):
        if not refresh_token:
            raise AuthExpired("token 已失效，且没有 refresh token")
        print(f"[{NAME}] token 已失效，尝试刷新...")
        token, refresh_token = do_refresh(refresh_token, device_token)
        save_cache(token, refresh_token, env_hash)
        status, payload = request_json(method, url, token, body=body)
        code = payload.get("status") if isinstance(payload, dict) else None
        if status == 401 or code in (401, 40104):
            raise AuthExpired("刷新后仍然鉴权失败")
    return status, payload, token, refresh_token


def current_points(token):
    try:
        status, payload = request_json("GET", USER_INFO_URL, token)
        if status != 200:
            return None
        member = payload.get("result", {}).get("member_info", {}) if isinstance(payload, dict) else {}
        return _number(member.get("left_score"))
    except Exception:
        return None


def main():
    if not SIGN_SECRET:
        print("请配置 CHECKIN_CHATGLM_SIGN_SECRET", file=sys.stderr)
        return 2
    token, refresh_token, env_hash = load_creds()
    if not token and not refresh_token:
        print(f"[{NAME}] 未配置 CHATGLM_TOKEN，跳过。请先配置 token/refresh_token。")
        return 1
    device_token = token
    if refresh_token and (not token or (isinstance(_jwt_payload(token).get("exp"), (int, float)) and _jwt_payload(token).get("exp") - time.time() < 300)):
        print(f"[{NAME}] 刷新 token...")
        token, refresh_token = do_refresh(refresh_token, device_token)
        save_cache(token, refresh_token, env_hash)
        device_token = token

    # 每日登录
    try:
        status, payload, token, refresh_token = call_with_refresh(
            "POST", DAILY_LOGIN_URL, token, refresh_token, env_hash, body={}, device_token=device_token)
    except AuthExpired as exc:
        print(f"[{NAME}] ❌ {exc}")
        return 1
    data = payload if isinstance(payload, dict) else {}
    code = data.get("status")
    msg = str(data.get("message") or "")
    parts = []
    login_gained = None
    if code == 0:
        login_gained = _number((data.get("result") or {}).get("score"))
        parts.append(f"每日登录 +{login_gained}" if login_gained else "每日登录成功")
    elif code == 10001:
        parts.append("每日登录已领取")
    elif code == 500 and "活动已结束" in msg:
        parts.append("每日登录活动已结束")
    else:
        parts.append(f"每日登录失败: {msg or code}")

    # 每日任务
    task_gained = 0
    task_titles = []
    task_errors = []
    balance = None
    try:
        tstatus, tpayload = request_json("GET", TASK_CENTER_URL, token)
        if tstatus == 200 and isinstance(tpayload, dict) and tpayload.get("status") == 0:
            result = tpayload.get("result") or {}
            balance = _number((result.get("user_info") or {}).get("points_balance"))
            for category in result.get("categories") or []:
                if category.get("code") != "daily":
                    continue
                for task in category.get("tasks") or []:
                    if task.get("status") == 3:
                        continue
                    task_id = str(task.get("task_id") or "")
                    title = str(task.get("title") or task_id)
                    if not task_id:
                        continue
                    try:
                        request_json("POST", TASK_CLICK_URL, token, body={"task_id": task_id})
                    except Exception:
                        pass
                    try:
                        cstatus, cpayload = request_json("POST", TASK_COMPLETE_URL, token, body={"task_id": task_id})
                    except Exception as exc:
                        task_errors.append(f"{title}:{str(exc)[:40]}")
                        continue
                    if cstatus == 200 and isinstance(cpayload, dict) and cpayload.get("status") == 0:
                        cresult = cpayload.get("result") or {}
                        reward = cresult.get("reward") or {}
                        task_gained += _number(reward.get("points_awarded")) or 0
                        task_titles.append(title)
                        new_balance = _number((cresult.get("user_info") or {}).get("points_balance"))
                        if new_balance is not None:
                            balance = new_balance
                    else:
                        task_errors.append(f"{title}:{(cpayload or {}).get('message') or cstatus}")
        elif tstatus == 200 and isinstance(tpayload, dict) and tpayload.get("status") in (401, 40104):
            print(f"[{NAME}] ⚠️ 任务中心鉴权失败")
    except Exception as exc:
        task_errors.append(str(exc)[:80])

    if task_titles:
        parts.append(f"每日任务 +{task_gained}（{'、'.join(task_titles)}）")
    elif task_errors:
        parts.append("每日任务异常: " + "；".join(task_errors))

    if balance is None:
        balance = current_points(token)
    if balance is not None:
        parts.append(f"当前积分 {balance}")

    print(f"[{NAME}] " + "；".join(parts))
    if "每日登录失败" in parts[0] and not task_titles:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
