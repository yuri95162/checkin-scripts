#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

API_BASE = os.getenv("DAIDAI_API_BASE", "").strip().rstrip("/")
TOKEN = os.getenv("DAIDAI_TOKEN", "").strip()
SUMMARY_SCRIPT = "daily_summary.py"
TZ = datetime.timezone(datetime.timedelta(hours=8))


def api(method, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(API_BASE + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")
        raise RuntimeError(f"{method} {path} 失败: {err.code} {detail}")
    return json.loads(body) if body else None


def parse_time(value):
    if not value:
        return None
    try:
        text = str(value).replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=TZ)
        return dt.astimezone(TZ)
    except Exception:
        return None


def main():
    if not API_BASE or not TOKEN:
        print("请从呆呆面板运行，需要 DAIDAI_API_BASE 和 DAIDAI_TOKEN", file=sys.stderr)
        return 2
    result = api("GET", "/tasks?page=1&page_size=200") or {}
    tasks = result.get("data") if isinstance(result, dict) else result
    if not isinstance(tasks, list):
        tasks = []

    now = datetime.datetime.now(TZ)
    today = now.date()
    rows = []
    ok = fail = notrun = 0

    for task in tasks:
        if not task.get("enabled", True):
            continue
        command = str(task.get("command") or "")
        if SUMMARY_SCRIPT in command:
            continue
        name = str(task.get("name") or f"任务 {task.get('id')}")
        last = parse_time(task.get("last_run_at"))
        status_text = str(task.get("last_run_status_text") or "")
        status_value = task.get("last_run_status")

        if not last or last.date() != today:
            notrun += 1
            rows.append(f"⚪ {name}：今日未运行")
            continue

        is_ok = ("成功" in status_text) or (status_value in (0, "0", "success", "Success"))
        is_fail = ("失败" in status_text) or (status_value in (1, "1", "failed", "Failed"))
        when = last.strftime("%H:%M")
        if is_fail:
            fail += 1
            detail = status_text or "失败"
            rows.append(f"❌ {name}（{when}）：{detail}")
        elif is_ok:
            ok += 1
            rows.append(f"✅ {name}（{when}）")
        else:
            notrun += 1
            rows.append(f"⚪ {name}（{when}）：{status_text or '状态未知'}")

    total = ok + fail + notrun
    title = f"每日签到汇总 {today.isoformat()}"
    content = f"今日任务 {total} 个：成功 {ok}，失败 {fail}，未运行 {notrun}\n\n" + "\n".join(rows)
    api("POST", "/notifications/send", {"title": title, "content": content})
    print(content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
