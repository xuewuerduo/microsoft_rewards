#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Edge 浏览连续打卡「分钟数」实测工具（面板口径）

为什么需要它
------------
DAPI 里读不到这条活动的分钟进度：`progress/max` 中途恒为 0（只在当天完成那一刻
跳一下），真正的「分钟: x/30」只在面板 `rewards.bing.com/dashboard` 上渲染。
所以验证「一次上报到底记几分钟」，必须同时看两处：DAPI 的 `complete`
和面板的分钟数。

2026-12-10 用它测出来的口径：
    `amount` 是「计费窗口个数」，一个窗口 = 活动属性 `report_per_minutes`（=5 分钟）。
    只发一次 amount=5 → 面板 0/30 → 25/30（= amount × report_per_minutes），
    DAPI progress 仍 0、complete 仍 False；再报一次到 30/30，complete 转 True，积分 +5。
    所以脚本的正常节奏是 amount=1（+5 分钟）× 6 次，而不是一次报 5。

用法
----
    python3 tools/edge_minutes_test.py                       # 只读：起点快照 + 面板分钟
    python3 tools/edge_minutes_test.py --report --count 1    # 报一次（默认 amount=1 → +5 分钟）
    python3 tools/edge_minutes_test.py --report --count 6 --interval 300
                                                             # 每 5 分钟一次，共 6 次（脚本节奏）

约定
----
* 独立端口 9231、profile 副本放 /tmp/edge_5min_profile，和 zy.py 的 9222/9223 不冲突；
* 只在 --report 时真发上报；其余全是只读；
* 收尾会 pkill 掉自己起的这个浏览器实例。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edge_local_test as et  # 复用 CDP / OAuth / DAPI 实现

PORT = 9231
PROFILE = "/tmp/edge_5min_profile"
SRC = os.path.expanduser("~/.config/chromium")


def copy_profile():
    if os.path.isdir(PROFILE):
        print("· 复用已有副本 %s（删掉可强制重拷）" % PROFILE)
        return PROFILE
    print("· 复制 profile → %s（跳过 Singleton*/缓存）" % PROFILE)
    subprocess.run(["rsync", "-a",
                    "--exclude", "Singleton*", "--exclude", "Cache", "--exclude", "Code Cache",
                    "--exclude", "GPUCache", "--exclude", "ShaderCache", "--exclude", "GrShaderCache",
                    "--exclude", "Crash Reports", "--exclude", "component_crx_cache",
                    SRC.rstrip("/") + "/", PROFILE + "/"], check=True)
    return PROFILE


def show(tag, resp):
    snap = et.snapshot(resp)
    if not snap:
        print("  %s：没找到活动" % tag)
        return None, None
    print("  [%s] progress=%s max=%s complete=%s per_minutes=%s last=%s"
          % (tag, snap.get("progress"), snap.get("max"), snap.get("complete"),
             snap.get("per_minutes"), snap.get("lastcompletedate")))
    eu = snap.get("edge_usage")
    if eu:
        print("      edge_usage=%s" % str(eu)[:200])
    p = et.find_promo(resp)
    return snap, (p.get("attributes") or {})


def panel_minutes(port, ua, major):
    """抓面板页，找「分钟: x/30」。找不到就安静返回 None。"""
    for u in ["https://cn.bing.com/rewards/dashboard", "https://rewards.bing.com/dashboard"]:
        try:
            s = et.new_tab(port, ua, None, major)
            s.goto(u, 9)
            txt = s.body() or ""
        except Exception as e:
            print("  面板 %s 打不开：%s" % (u, e))
            continue
        m = re.search(r"(分钟|minutes?)\s*[:：]?\s*(\d+)\s*/\s*(\d+)", txt, re.I)
        if m:
            print("  面板 %s → %s: %s/%s" % (u, m.group(1), m.group(2), m.group(3)))
            return (int(m.group(2)), int(m.group(3)))
        hit = next((ln for ln in txt.splitlines() if "Edge" in ln or "浏览" in ln), None)
        print("  面板 %s 没抠到分钟数%s" % (u, ("| 相关行: " + hit.strip()[:80]) if hit else ""))
    return None


def main():
    ap = argparse.ArgumentParser(description="Edge 连签分钟数实测（面板口径）")
    ap.add_argument("--report", action="store_true", help="真的发上报")
    ap.add_argument("--count", type=int, default=1, help="上报次数")
    ap.add_argument("--interval", type=int, default=300, help="两次上报间隔秒数")
    ap.add_argument("--amount", type=int, default=1,
                    help="每次上报的 amount（= 计费窗口个数，1 → 记 report_per_minutes 分钟）")
    args = ap.parse_args()

    major = et.chromium_version()
    edge_ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/%s.0.0.0 Safari/537.36 Edg/%s.0.0.0" % (major, major))
    print("chromium %s | port=%d | profile=%s" % (major, PORT, PROFILE))

    et.launch(copy_profile(), PORT)

    print("\n[1] 取 access_token")
    token = et.get_token(PORT)
    if not token:
        raise SystemExit("[x] 拿不到 token")
    print("  ✓ token 就绪（长度 %d）" % len(token))

    print("\n[2] 读 edge 通道（今天的起点）")
    s_edge, resp = et.read_profile(PORT, token, "edge", "cn", edge_ua, major)
    if not resp:
        raise SystemExit("[x] 读不到 edge 通道")
    print("  积分=%s 活动数=%s" % (resp.get("balance"), len(resp.get("promotions") or [])))
    snap0, attr = show("起点", resp)
    if not snap0:
        raise SystemExit("[x] 这个账号现在没有 edge_browsing_streak 活动")
    print("\n  活动全部属性：")
    for k, v in sorted(attr.items()):
        print("    %-24s %s" % (k, json.dumps(v, ensure_ascii=False)[:160]))

    pm0 = panel_minutes(PORT, edge_ua, major)
    print("  面板起点：" + (("%s/%s 分钟" % pm0) if pm0 else "读不到"))

    if not args.report:
        print("\n（只读模式；加 --report 才会真的发上报）")
        return

    offer = str(snap0.get("offerid") or "DailyCheckIn_Edge")
    typ = str(snap0.get("type") or "29")
    payload = {"amount": args.amount, "attributes": {"offerid": offer},
               "request_user_info": True, "type": typ}
    print("\n[3] 上报 %d 次，每次 amount=%d（payload 固定，专门验「一次记多少分钟」）"
          % (args.count, args.amount))

    prev = snap0
    for i in range(1, args.count + 1):
        print("\n  ── 第 %d/%d 次   %s" % (i, args.count, time.strftime("%H:%M:%S")))
        print("     payload:", json.dumps(payload, ensure_ascii=False))
        r = et.report(PORT, s_edge, payload, "cn")
        print("     →", json.dumps(r, ensure_ascii=False)[:240])
        time.sleep(6)
        _, resp2 = et.read_profile(PORT, token, "edge", "cn", edge_ua, major)
        snap2, _ = show("回读", resp2)
        if snap2:
            print("      变化: progress %s→%s | complete %s→%s"
                  % (prev.get("progress"), snap2.get("progress"),
                     prev.get("complete"), snap2.get("complete")))
            pm = panel_minutes(PORT, edge_ua, major)
            print("      面板：" + (("%s/%s 分钟" % pm) if pm else "读不到"))
            prev = snap2
            if str(snap2.get("complete")).lower() == "true":
                print("      ✅ 服务端已确认完成，后续不用再报")
                break
        if i < args.count:
            print("     等 %d 秒（下一个 5 分钟窗口）…" % args.interval)
            time.sleep(args.interval)

    print("\n[4] 收尾：停掉测试浏览器")
    subprocess.run(["pkill", "-f", "user-data-dir=%s" % PROFILE])


if __name__ == "__main__":
    main()
