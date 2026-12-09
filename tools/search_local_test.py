#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PC 搜索「记账」本地验证工具

为什么有这个东西
----------------
微软积分脚本的 PC 搜索不是「打开页面就算」，而是三步：

    1. GET  https://cn.bing.com/search?q=<词>&form=QBLH&pc=CNNDDB&adppc=EDGEESS&mkt=zh-CN
       —— 从返回的 HTML 里抠出本轮 IG（形如 IG:"0A1B2C..."）
    2. POST https://cn.bing.com/rewardsapp/ncheader?...&IG=<ig>&ajaxreq=1
       body: wb=1;i=1;v=1
    3. POST https://cn.bing.com/rewardsapp/reportActivity?...&IG=<ig>&ajaxreq=1
       body: url=<编码后的搜索地址>&V=web
       —— 回包里有 IsAuthenticated / RewardsIncrement

「上报被受理」和「真的记账」是两件事：三步都 200、IsAuthenticated:true、
RewardsIncrement:1，计数器照样可能不动（cookie 被顶掉、host 落错、IG 复用都会这样）。
所以这个工具只认一个判据：**回读 PC 配额有没有涨**。

    PC 配额来源：https://cn.bing.com/rewards/panelflyout/getuserinfo
                 （Bing 首页浮窗的数据源，字段 PCSearch[].pointProgress /
                   pointProgressMax，和脚本 getPcQuota 的第一优先级通道一致）

用法
----
    python3 tools/search_local_test.py                  # 只看配额，不发搜索
    python3 tools/search_local_test.py --count 1        # 真搜 1 次，看配额涨不涨
    python3 tools/search_local_test.py --count 2 --wait 15
    python3 tools/search_local_test.py --port 9224 --profile ~/.config/chromium

注意
----
* 复用 edge_local_test.py 的 CDP 封装与 profile 复制逻辑（不会动你正在用的浏览器）。
* 默认只搜 1 次：这会真的消耗你当天 60 次配额中的 1 次，并真的加分。
* 判据只有「配额涨了」；HTTP 200 / IsAuthenticated:true 都不算成功。
"""
import argparse
import importlib.util
import json
import os
import random
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
EDGE_TEST = os.path.join(HERE, "edge_local_test.py")


def load_edge_test():
    spec = importlib.util.spec_from_file_location("edge_local_test", EDGE_TEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


et = load_edge_test()
sc = et.sc

HOST = "cn.bing.com"
EDGE_SEARCH_QS = "&pc=CNNDDB&adppc=EDGEESS"
PANEL_PATH = ("/rewards/panelflyout/getuserinfo?channel=BingFlyout"
              "&partnerId=BingRewards&_=")
IG_PATTERNS = [
    re.compile(r'IG:"([0-9A-F]{16,40})"', re.I),
    re.compile(r'"IG"\s*:\s*"([0-9A-F]{16,40})"', re.I),
    re.compile(r"[?&]IG=([0-9A-F]{16,40})", re.I),
]


def copy_profile(src):
    """复制一份可用的 profile（跳过锁与缓存），目录和 Edge 测试分开，互不抢锁。"""
    dst = "/tmp/search_local_profile"
    if os.path.isdir(dst):
        return dst
    args = ["rsync", "-a",
            "--exclude", "Singleton*", "--exclude", "Cache", "--exclude", "Code Cache",
            "--exclude", "GPUCache", "--exclude", "ShaderCache", "--exclude", "GrShaderCache",
            "--exclude", "Crash Reports", "--exclude", "component_crx_cache",
            src.rstrip("/") + "/", dst + "/"]
    print("· 复制 profile → %s（跳过锁与缓存）" % dst)
    __import__("subprocess").run(args, check=True)
    return dst


# ─────────────────────────── 读取 PC 配额 ───────────────────────────
QUOTA_JS = """
(async () => {
  const r = await fetch('https://%s%s' + Date.now(), {
    credentials: 'include',
    headers: {'accept': 'application/json, text/plain, */*',
              'x-requested-with': 'XMLHttpRequest'}});
  const t = await r.text();
  let d = null; try { d = JSON.parse(t); } catch (e) {}
  if (!d) return {status: r.status, raw: t.slice(0, 200)};
  const us = (d.flyoutResult && d.flyoutResult.userStatus)
          || (d.dashboard && d.dashboard.userStatus) || d.userStatus || {};
  const c = us.counters || d.counters || {};
  const raw = c.PCSearch || c.pcSearch || null;
  let progress = 0, max = 0;
  if (Array.isArray(raw)) for (const it of raw) {
    progress += Number(it.pointProgress || 0);
    max += Number(it.pointProgressMax || it.pointMax || 0);
  }
  return {status: r.status,
          progress: progress, max: max,
          balance: Number(us.availablePoints
                    ?? (d.userInfo && d.userInfo.balance) ?? 0) || 0,
          signedIn: !!(us.availablePoints || us.level || (d.userInfo && d.userInfo.balance)),
          hasCounter: Array.isArray(raw) && raw.length > 0};
})()
""" % (HOST, PANEL_PATH)


def read_quota(s):
    q = s.ev(QUOTA_JS, 30) or {}
    if not q or q.get("__error") or q.get("raw"):
        return None
    return q


# ─────────────────────────── 一次真搜索 ───────────────────────────
def one_search(s, query):
    """导航到搜索页 → 抠 IG → ncheader + reportActivity，返回每步回包摘要。"""
    mkt = "&mkt=zh-CN"
    params = "q=%s&form=QBLH%s%s" % (urllib.parse.quote(query), EDGE_SEARCH_QS, mkt)
    url = "https://%s/search?%s" % (HOST, params)

    href = s.goto(url, 6)
    html = s.ev("document.documentElement.outerHTML") or ""
    ig = ""
    for rex in IG_PATTERNS:
        m = rex.search(html)
        if m:
            ig = m.group(1).upper()
            break
    title = (s.ev("document.title") or "")[:60]
    print("    · 落地: %s" % (href or "")[:110])
    print("    · 标题: %s | HTML %d 字节 | IG=%s" % (title, len(html), ig or "（没抠到）"))

    post_js = """
    (async () => {
      const ig = %s, params = %s;
      const h = {'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
                 'x-requested-with': 'XMLHttpRequest'};
      const out = {};
      let r1 = await fetch('https://%s/rewardsapp/ncheader?ver=88888888&IID=SERP.5047&IG=' + ig + '&ajaxreq=1',
        {method:'POST', credentials:'include', headers:h, body:'wb=1%%3bi%%3d1%%3bv%%3d1'});
      out.ncheader = r1.status;
      let t2 = '';
      let r2 = await fetch('https://%s/rewardsapp/reportActivity?IG=' + ig + '&IID=SERP.5047&' + params + '&ajaxreq=1',
        {method:'POST', credentials:'include', headers:h,
         body:'url=' + encodeURIComponent('https://%s/search?' + params) + '&V=web'});
      t2 = await r2.text();
      out.report = r2.status;
      out.len = t2.length;
      const a = t2.match(/"IsAuthenticated":(true|false)/);
      const b = t2.match(/"RewardsIncrement":(\\d+)/);
      out.authed = a ? a[1] : '';
      out.increment = b ? b[1] : '';
      out.head = t2.slice(0, 160).replace(/\\s+/g, ' ');
      return out;
    })()
    """ % (json.dumps(ig), json.dumps(params), HOST, HOST, HOST)
    return s.ev(post_js, 40) or {}


def main():
    ap = argparse.ArgumentParser(description="PC 搜索记账本地验证")
    ap.add_argument("--profile", default=os.path.expanduser("~/.config/chromium"))
    ap.add_argument("--port", type=int, default=9224, help="CDP 端口，默认 9224（避开 9222/9223）")
    ap.add_argument("--count", type=int, default=0, help="真搜几次，默认 0 = 只看配额")
    ap.add_argument("--wait", type=int, default=12, help="每次搜完等几秒再回读配额")
    args = ap.parse_args()

    print("chromium %s" % et.chromium_version())
    profile = copy_profile(args.profile)
    et.launch(profile, args.port)

    s = et.new_tab(args.port)          # 原生 UA：这是真实浏览器，不改身份
    s.goto("https://%s/" % HOST, 6)
    print("\n[1] 登录/配额基线")
    q0 = read_quota(s)
    if not q0:
        print("  [x] 面板接口没回 JSON，无法读配额（可能未登录）")
        return
    print("  登录态=%s | PC %s/%s | 积分 %s" %
          (q0.get("signedIn"), q0.get("progress"), q0.get("max"), q0.get("balance")))
    if not q0.get("signedIn"):
        print("  [x] 这个 profile 没登录，先手动登录再跑")
        return
    if not q0.get("hasCounter"):
        print("  [x] 面板没给 PCSearch 计数器 —— 脚本也会判「读不到配额」而拒绝搜索")
        return

    if args.count <= 0:
        print("\n（加 --count 1 才会真的搜一次；这会消耗当天 1 次配额并真的加分）")
        return

    words = ["DeepSeek V3 模型", "微软积分 兑换", "Bing 搜索技巧", "Python 异步编程",
             "天空为什么是蓝色", "最佳降噪耳机"]
    random.shuffle(words)
    prog = int(q0.get("progress") or 0)
    ok = 0
    print("\n[2] 真搜 %d 次（每次回读配额，只认计数器涨了）" % args.count)
    for i in range(args.count):
        query = words[i % len(words)]
        print("\n  ── 第 %d 次：%s" % (i + 1, query))
        r = one_search(s, query)
        if r.get("__error"):
            print("    [!] CDP 执行出错:", r["__error"])
            continue
        print("    · ncheader=%s reportActivity=%s IsAuthenticated=%s RewardsIncrement=%s"
              % (r.get("ncheader"), r.get("report"), r.get("authed"), r.get("increment")))
        if r.get("head"):
            print("    · 回包:", r["head"][:120])
        print("    · 等 %d 秒再回读配额..." % args.wait)
        time.sleep(args.wait)
        q1 = read_quota(s)
        if not q1:
            print("    · 回读失败")
            continue
        after = int(q1.get("progress") or 0)
        delta = after - prog
        print("    · 配额 %s/%s → %s/%s（%+d）| 积分 %s → %s"
              % (prog, q0.get("max"), after, q1.get("max"), delta,
                 q0.get("balance"), q1.get("balance")))
        if delta > 0:
            ok += 1
            print("    ✅ 记账成功")
        else:
            print("    ❌ 计数器没动 —— 这次没记账")
        prog = max(prog, after)
        q0 = q1

    print("\n[3] 结论：%d/%d 次真的记账" % (ok, args.count))
    print("    PC 搜索最终 %s/%s" % (prog, (q0 or {}).get("max")))


if __name__ == "__main__":
    main()
