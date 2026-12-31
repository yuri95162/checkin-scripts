#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
永辉生活每日任务（积分签到 / 成长值 / 组队 / 果园 / 试用 / 助力券）
环境变量：YHSH = 抓包得到的完整 URL（含 memberId/shopId/access_token/sign 等参数）
多账号用换行分隔。仅使用 requests，无第三方 server 依赖。
"""

import os
import re
import sys
import time
import warnings
from urllib.parse import parse_qs, unquote, urlparse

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

UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 27_3_1 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
    "MicroMessenger/8.0.81(0x18005136) NetType/4G Language/zh_CN "
    "miniProgram/wxc9cf7c95499ee604"
)
BASE_HEADERS = {
    "User-Agent": UA,
    "X-YH-Context": "origin=h5&morse=1",
    "Accept": "*/*",
    "Origin": "https://m.yonghuivip.com",
    "Referer": "https://m.yonghuivip.com/",
    "Accept-Language": "zh-CN,zh-Hans;q=0.9",
}


class Yonghui:
    def __init__(self, url, index):
        self.url = url.strip()
        self.index = index
        self.session = requests.Session()
        self.session.verify = False
        if "?" not in self.url:
            raise ValueError("YHSH 需要完整抓包 URL")
        self.query = self.url.split("?", 1)[1]
        parsed = parse_qs(urlparse(self.url).query)
        self.member_id = (parsed.get("memberId") or parsed.get("memberid") or [""])[0]
        self.shop_id = (parsed.get("shopId") or parsed.get("shopid") or [""])[0]
        self.token = (parsed.get("access_token") or [""])[0]
        if not self.member_id or not self.token:
            raise ValueError("URL 缺少 memberId 或 access_token")
        self.level_name = ""
        self.team_code = ""
        self.parent_id = ""

    def request(self, method, path, body=None, host="api.yonghuivip.com", accept="application/json"):
        sep = "&" if "?" in path else "?"
        url = f"https://{host}{path}{sep}{self.query}"
        headers = dict(BASE_HEADERS)
        headers["Host"] = host
        headers["Accept"] = accept
        try:
            if method == "GET":
                r = self.session.get(url, headers=headers, timeout=25)
            else:
                r = self.session.post(url, headers=headers, json=body or {}, timeout=25)
            return r.json()
        except Exception as e:
            print(f"[账号{self.index}] 请求异常 {path}: {e}")
            return None

    # ---------------- 积分 ----------------
    def credit(self):
        res = self.request("GET", "/web/coupon/credit/details/")
        if not res or res.get("code") != 0:
            print(f"[账号{self.index}] 查询积分失败: {res}")
            return None
        data = res.get("data") or {}
        print(
            f"[账号{self.index}] 当前积分：{data.get('credit')} "
            f"累计签到：{data.get('count')} 天"
        )
        return data

    def sign(self):
        body = {"memberId": self.member_id, "shopid": self.shop_id, "missionid": "39"}
        res = self.request("POST", "/web/coupon/signreward/sign", body)
        if res and res.get("code") == 0:
            reward = (res.get("data") or {}).get("dividepointvalue") or 0
            print(f"[账号{self.index}] 积分签到成功，奖励：{reward}")
            return True
        msg = str((res or {}).get("message") or "")
        if "任务已完成" in msg or "已签到" in msg:
            print(f"[账号{self.index}] 今日积分已签到")
            return True
        print(f"[账号{self.index}] 积分签到失败: {res}")
        return False

    def credit_task(self):
        res = self.request(
            "POST", "/web/coupon/credit/task/queryTaskInfo", {"shopId": self.shop_id}
        )
        if not res or res.get("code") != 0:
            print(f"[账号{self.index}] 查询积分任务失败: {res}")
            return
        data = res.get("data")
        if not data:
            return
        task_id = data.get("taskId")
        status = data.get("taskStatus")
        title = data.get("taskTitle", "积分任务")
        if task_id and status == 0:
            print(f"[账号{self.index}] 执行积分任务：{title}")
            r = self.request(
                "POST",
                "/web/coupon/credit/task/completeTask",
                {"taskId": task_id, "shopId": self.shop_id},
            )
            if r and r.get("code") == 0:
                d = r.get("data") or {}
                print(f"[账号{self.index}] 积分任务完成，获得 {d.get('sendNum')} 积分")
            else:
                print(f"[账号{self.index}] 积分任务结果: {r}")

    # ---------------- 组队 ----------------
    def team(self):
        res = self.request(
            "POST",
            "/web/coupon/credit/dividePoint/teamDetail",
            {"createTeamFlag": True, "shopId": self.shop_id},
        )
        if res and res.get("code") == 0:
            data = res.get("data") or {}
            if data.get("teamCode"):
                self.team_code = data["teamCode"]
                print(
                    f"[账号{self.index}] 战队ID：{self.team_code} "
                    f"状态：{data.get('subTitle', '')}"
                )
                return
        # 没有队伍则创建
        res = self.request(
            "POST", "/web/coupon/credit/dividePoint/createTeam", {"shopId": self.shop_id}
        )
        if res and res.get("code") == 0:
            data = res.get("data") or {}
            self.team_code = data.get("teamCode", "")
            print(
                f"[账号{self.index}] 创建战队成功，ID：{self.team_code} "
                f"状态：{data.get('subTitle', '')}"
            )
        else:
            print(f"[账号{self.index}] 组队失败: {res}")

    # ---------------- 成长值 ----------------
    def growth(self):
        res = self.request(
            "POST",
            "/web/member/level/benefit/queryMemberGrowthValueProcess",
            {"businessCode": "membershipSystem"},
        )
        if res and res.get("code") == 0:
            levels = (res.get("data") or {}).get("levelNeedGrowthValues") or []
            for li in levels:
                if li.get("isCurrentLevel"):
                    self.level_name = li.get("levelName", "")
                    cur = li.get("currentTotalGrowthValue", "0")
                    nxt = li.get("nextLevelMinGrowthValue", "0")
                    try:
                        need = int(nxt) - int(cur)
                    except Exception:
                        need = 0
                    print(
                        f"[账号{self.index}] 会员等级：{self.level_name} "
                        f"成长值：{cur} 升级还需：{need}"
                    )
                    break
        else:
            print(f"[账号{self.index}] 查询成长值失败: {res}")

        # 成长值任务（每日签到等）
        res = self.request(
            "POST",
            "/web/member/task/listTasks",
            {
                "businessCode": "membershipSystem",
                "shopId": self.shop_id,
                "isOpenPublishNotice": True,
            },
        )
        if not res or res.get("code") != 0:
            print(f"[账号{self.index}] 查询成长任务失败: {res}")
            return
        data = res.get("data") or {}
        task_code = data.get("taskCode", "")
        for sub in data.get("subTasks") or []:
            title = sub.get("taskTitle", "成长任务")
            task_id = sub.get("taskId")
            r = self.request(
                "POST",
                "/web/member/task/doTask",
                {"taskId": task_id, "shopId": self.shop_id, "taskCode": task_code},
            )
            if r and r.get("code") == 0:
                print(f"[账号{self.index}] {title} 完成，成长值 +{r.get('data')}")
            elif "任务已完成" in str((r or {}).get("message", "")):
                print(f"[账号{self.index}] {title} 今日已完成")
            else:
                print(f"[账号{self.index}] {title} 失败: {r}")

    # ---------------- 试用 ----------------
    def trial(self):
        if not self.level_name or self.level_name == "普通会员":
            print(f"[账号{self.index}] 会员等级不足，跳过试用申请")
            return
        res = self.request(
            "GET",
            "/web/marketing/free/trial/issue/prize/landing/page",
            accept="*/*",
        )
        if not res or res.get("code") != 0:
            print(f"[账号{self.index}] 查询试用失败: {res}")
            return
        data = res.get("data") or {}
        if "已结束" in str(data.get("tip", "")):
            print(f"[账号{self.index}] 试用活动：{data.get('tip')}")
            return
        goods = ((data.get("currTab") or {}).get("landingPagePrizeVOList")) or []
        for item in goods:
            if item.get("buttonStateName") == "已报名":
                continue
            title = item.get("skuTitle", "试用商品")
            prize_id = item.get("prizeId")
            r = self.request(
                "POST",
                "/web/marketing/free/trial/sign/up/fire",
                {"prizeId": prize_id},
            )
            if r and r.get("code") == 0:
                print(f"[账号{self.index}] 试用申请成功：{title}")
            else:
                print(f"[账号{self.index}] 试用申请失败：{title} {r}")

    # ---------------- 助力券 ----------------
    def boost_coupon(self):
        res = self.request(
            "POST",
            "/web/marketing/boostcoupon/listBoostCouponByPage",
            {"current": 1, "size": 20},
        )
        if not res or res.get("code") != 0:
            print(f"[账号{self.index}] 查询助力券失败: {res}")
            return
        records = (res.get("data") or {}).get("records") or []
        for li in records:
            game = li.get("prizeGameDTO") or {}
            coupon = li.get("boostCouponVO") or {}
            if game.get("boosterType") != 1:
                continue
            if coupon.get("canApply") == -1:
                continue
            prize_id = game.get("prizeId")
            amount = coupon.get("amount")
            name = coupon.get("name")
            r = self.request(
                "GET",
                f"/web/marketing/boostcoupon/getGameCode?prizeId={prize_id}&gameCode=",
                accept="*/*",
            )
            if r and r.get("code") == 0 and r.get("data"):
                print(
                    f"[账号{self.index}] 发起助力券：{amount}元{name} "
                    f"gameCode={r.get('data')}"
                )
            elif "上限" in str((r or {}).get("message", "")):
                print(f"[账号{self.index}] 今日发起助力券已达上限")
                return

    # ---------------- 果园 ----------------
    def farm(self):
        res = self.request(
            "GET",
            "/api/web/flow/farm/info",
            host="activity.yonghuivip.com",
            accept="*/*",
        )
        if not res or res.get("code") != 0:
            msg = (res or {}).get("message") if isinstance(res, dict) else res
            print(f"[账号{self.index}] 果园不可用/未参与：{msg}")
            return
        data = res.get("data") or {}
        self.parent_id = data.get("parentId", "")
        water = data.get("memberAmount", 0)
        print(
            f"[账号{self.index}] 果园水滴：{water} "
            f"进度：{data.get('ladderText', '')}"
        )
        # 果园签到
        r = self.request(
            "POST",
            "/api/web/flow/farm/doTask",
            {
                "taskType": "sign",
                "activityCode": "HXNC-QG",
                "shopId": "",
                "channel": "",
            },
            host="activity.yonghuivip.com",
        )
        if r and r.get("code") == 0:
            print(f"[账号{self.index}] 果园签到：{(r.get('data') or {}).get('signText', '成功')}")
        # 领取邀请奖励
        r = self.request(
            "GET",
            "/api/web/flow/farm/invitation/bubble?activityCode=HXNC-QG",
            host="activity.yonghuivip.com",
            accept="*/*",
        )
        if r and r.get("code") == 0:
            bubbles = (r.get("data") or {}).get("inviteWaterBubble") or []
            for task in bubbles:
                rr = self.request(
                    "POST",
                    "/api/web/flow/farm/receiveWater",
                    {
                        "taskId": task.get("taskId"),
                        "id": task.get("rewardId"),
                        "activityCode": "HXNC-QG",
                    },
                    host="activity.yonghuivip.com",
                )
                if rr and rr.get("code") == 0:
                    print(
                        f"[账号{self.index}] 收取邀请水滴："
                        f"{(rr.get('data') or {}).get('receiveAmount')}"
                    )
        # 果园任务
        if self.parent_id:
            r = self.request(
                "GET",
                f"/api/web/flow/farm/task/list?activityCode=HXNC-QG&parentId={self.parent_id}",
                host="activity.yonghuivip.com",
                accept="*/*",
            )
            if r and r.get("code") == 0:
                for item in r.get("data") or []:
                    if item.get("finished") == 1:
                        continue
                    if item.get("subType") == "activityPage":
                        self._do_farm_browse(item)
                    if item.get("rewardId"):
                        rr = self.request(
                            "POST",
                            "/api/web/flow/farm/receiveWater",
                            {
                                "taskId": item.get("taskId"),
                                "id": item.get("rewardId"),
                                "activityCode": "HXNC-QG",
                            },
                            host="activity.yonghuivip.com",
                        )
                        if rr and rr.get("code") == 0:
                            print(
                                f"[账号{self.index}] 收取任务水滴："
                                f"{(rr.get('data') or {}).get('receiveAmount')}"
                            )
        # 浇水
        if water and int(water) >= 10:
            body = {
                "activityCode": "HXNC-QG",
                "shopId": "",
                "channel": "",
                "inviteTicket": "",
                "inviteShopId": "",
            }
            for i in range(int(water) // 10):
                r = self.request(
                    "POST",
                    "/api/web/flow/farm/watering",
                    body,
                    host="activity.yonghuivip.com",
                )
                if r and r.get("code") == 0:
                    print(f"[账号{self.index}] 第{i + 1}次浇水成功")
                elif "成熟" in str((r or {}).get("message", "")):
                    print(f"[账号{self.index}] 果树已成熟")
                    break
                else:
                    print(f"[账号{self.index}] 浇水失败: {r}")
                    break

    def _do_farm_browse(self, item):
        action_url = unquote(item.get("actionUrl", ""))
        action_url = action_url.replace("pid=null", f"pid={self.parent_id}")
        parsed = urlparse(action_url)
        qs = parse_qs(parsed.query)
        aid = (qs.get("aid") or [""])[0]
        taskid = (qs.get("taskid") or [""])[0]
        index = action_url.find("&aid=")
        to_url = f"?aid={action_url[index + 5:]}" if index != -1 else ""
        body = {
            "platform": "android",
            "v": "9.6.0.14",
            "channel": "2",
            "distinctId": "",
            "proportion": 2.75,
            "screen": "1080.75*2340.25",
            "pagesize": 6,
            "networkType": "wifi",
            "aid": aid,
            "versionpro": "2",
            "appType": "h5",
            "model": "Mi9 Pro 5G",
            "os": "android",
            "osVersion": "android30",
            "channelSub": "",
            "brand": "Xiaomi",
            "productLine": "YhStore",
            "salesChannel": "",
            "deviceid": "",
            "sellerid": "7",
            "shopid": self.shop_id,
            "uid": "",
            "access_token": "",
            "showmultiseller": "",
            "shopName": "",
            "isOldEdition": False,
            "userid": "",
            "pageid": aid,
            "pid": self.parent_id,
            "taskid": taskid,
            "sceneValue": "4",
            "memberId": "",
        }
        self.request(
            "POST",
            f"/web/coupon/dailyreward/browse{to_url}",
            body,
            accept="application/json, text/plain, */*",
        )

    def run(self):
        self.credit()
        self.sign()
        self.credit_task()
        self.team()
        self.growth()
        self.trial()
        self.boost_coupon()
        self.farm()
        self.credit()


def main():
    raw = os.environ.get("YHSH", "").strip()
    urls = [x.strip() for x in re.split(r"[\r\n]+", raw) if x.strip()]
    if not urls:
        print("未配置 YHSH 环境变量（完整抓包 URL）")
        return 1
    print(f"共获取到 {len(urls)} 个账号")
    failed = 0
    summary = []
    for idx, url in enumerate(urls, 1):
        ok = True
        try:
            Yonghui(url, idx).run()
        except Exception as e:
            failed += 1
            ok = False
            print(f"[账号{idx}] 执行异常: {e}")
        summary.append(f"账号{idx}: {'✅ 任务完成' if ok else '❌ 执行失败'}")
        if idx < len(urls):
            time.sleep(2)
    if send_notify:
        try:
            send_notify("永辉生活每日任务", "\n".join(summary))
        except Exception as e:
            print(f"通知发送失败: {e}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
