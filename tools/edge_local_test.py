#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Edge 浏览器「连续打卡」（edge_browsing_streak）本地验证工具

为什么有这个东西
----------------
服务端这条活动的属性（2026-12-09 实测）：

    edge_browsing_streak_flight
        offerid            = DailyCheckIn_Edge
        report_offer_type  = 29          ← 不是 714
        report_per_minutes = 5
        daily_minutes_max  = 75
        edge_reporting_type = consecutiveDaily
        edge_trigger_histogram = Microsoft.Rewards.UsageThreshold
        progress = 0   max = 120

zy.py 侧的脚本一直在上报，服务端也一直回 code=0，但 progress 不涨。
这个工具就是为了把「上报到底缺什么」这件事在本机一条一条试出来：
它照 zy.py 的做法用 sc_deploy 的 CDP 起浏览器（用你已登录的 profile 副本），
照微软积分脚本的做法拿 access_token、带 Edge 身份头打 DAPI，
然后**回读 progress** 判断有没有真的记账。

用法
----
    python3 tools/edge_local_test.py                 # 只体检：读三通道 + 打印活动属性
    python3 tools/edge_local_test.py --variants      # 体检 + 逐组试上报 + 每组回读
    python3 tools/edge_local_test.py --profile ~/.config/chromium --port 9222

注意
----
* 不会动你正在用的浏览器：默认把 profile 复制到 /tmp 再起（跳过 Singleton* 与缓存）。
* 只在 --variants 的时候真的发上报请求；每组之间隔几秒，不会连发轰炸。
* 上报成功与否只认「回读到的 progress / complete」，不认 HTTP 200 —— 这正是
  这个活动坑人的地方：受理 ≠ 记账。
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SC_DEPLOY = os.path.join(HERE, "sc_deploy.py")

DAPI = "https://prod.rewardsplatform.microsoft.com"
# 与微软积分脚本（microsoft-rewards.user.js）保持一致
CLIENT_ID = "0000000040170455"
REDIRECT_URI = "https://login.live.com/oauth20_desktop.srf"
SCOPE = "service::prod.rewardsplatform.microsoft.com::MBI_SSL"
AUTH_URL = ("https://login.live.com/oauth20_authorize.srf?client_id=%s&response_type=code"
            "&scope=%s&redirect_uri=%s" % (CLIENT_ID, urllib.parse.quote(SCOPE), REDIRECT_URI))

PROMO_NAME = "edge_browsing_streak_flight"
PROMO_PREFIX = r"^edge_browsing_streak"


def load_sc_deploy():
    spec = importlib.util.spec_from_file_location("sc_deploy", SC_DEPLOY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sc = load_sc_deploy()


# ─────────────────────────── CDP 小工具 ───────────────────────────
class Sess:
    def __init__(self, ws_url):
        self.sock = sc._ws_connect(ws_url)
        self.mid = 0
        self.events = []

    def call(self, method, params=None, timeout=40):
        self.mid += 1
        mid = self.mid
        sc._ws_send(self.sock, json.dumps(
            {"id": mid, "method": method, "params": params or {}}).encode())
        self.sock.settimeout(timeout)
        while True:
            msg = sc._ws_recv_message(self.sock)
            if msg is None:
                raise ConnectionError("CDP 连接关闭")
            ev = json.loads(msg)
            if ev.get("id") == mid:
                if ev.get("error"):
                    raise RuntimeError("CDP %s: %s" % (method, ev["error"]))
                return ev.get("result", {})
            if ev.get("method"):
                self.events.append(ev)

    def drain(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            left = end - time.time()
            if left <= 0:
                break
            self.sock.settimeout(left)
            try:
                msg = sc._ws_recv_message(self.sock)
            except Exception:
                break
            if msg is None:
                break
            self.events.append(json.loads(msg))

    def ev(self, expr, timeout=60):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True,
                                           "awaitPromise": True}, timeout)
        if r.get("exceptionDetails"):
            return {"__error": str(r["exceptionDetails"].get("text"))[:200]}
        return (r.get("result") or {}).get("value")

    def goto(self, url, wait=8):
        self.call("Page.navigate", {"url": url})
        self.drain(wait)
        return self.ev("location.href") or ""

    def body(self):
        return self.ev("document.body ? document.body.innerText : ''") or ""


def chromium_version():
    out = subprocess.check_output(["chromium", "--version"]).decode()
    return re.search(r"(\d+)\.\d+\.\d+\.\d+", out).group(1)


def copy_profile(src):
    """复制一份可用 profile：跳过锁文件与各种缓存，避免动到用户正在用的目录。"""
    dst = "/tmp/edge_local_profile"
    if os.path.isdir(dst):
        return dst
    args = ["rsync", "-a",
            "--exclude", "Singleton*", "--exclude", "Cache", "--exclude", "Code Cache",
            "--exclude", "GPUCache", "--exclude", "ShaderCache", "--exclude", "GrShaderCache",
            "--exclude", "Crash Reports", "--exclude", "component_crx_cache",
            src.rstrip("/") + "/", dst + "/"]
    print("· 复制 profile → %s（跳过锁与缓存）" % dst)
    subprocess.run(args, check=True)
    return dst


def launch(profile, port):
    try:
        v = sc.http_json("http://127.0.0.1:%d/json/version" % port, 2)
        print("· 复用已在跑的调试实例:", v.get("Browser"))
        return
    except Exception:
        pass
    cmd = ["chromium", "--remote-debugging-port=%d" % port, "--remote-allow-origins=*",
           "--user-data-dir=%s" % profile, "--no-first-run", "--no-default-browser-check",
           "--headless=new", "--disable-dev-shm-usage", "--no-sandbox"]
    print("· 启动 chromium（无头，profile=%s, port=%d）" % (profile, port))
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                     start_new_session=True)
    for _ in range(60):
        time.sleep(0.5)
        try:
            v = sc.http_json("http://127.0.0.1:%d/json/version" % port, 2)
            print("  →", v.get("Browser"))
            return
        except Exception:
            continue
    raise SystemExit("[x] 调试端口 %d 没起来" % port)


def new_tab(port, ua=None, headers=None, major="158"):
    t = sc.open_page(port, "about:blank")
    s = Sess(t["webSocketDebuggerUrl"])
    s.call("Page.enable")
    s.call("Network.enable")
    if ua:
        s.call("Network.setUserAgentOverride", {
            "userAgent": ua, "platform": "Win32",
            "acceptLanguage": "zh-CN,zh;q=0.9,en;q=0.8",
            "userAgentMetadata": {
                "brands": ([{"brand": "Microsoft Edge", "version": major},
                            {"brand": "Chromium", "version": major}]
                           if "Edg/" in ua else [{"brand": "Chromium", "version": major}]),
                "platform": "Windows", "platformVersion": "15.0.0",
                "architecture": "x86", "model": "", "mobile": False,
                "fullVersion": "%s.0.0.0" % major,
            }})
    if headers:
        s.call("Network.setExtraHTTPHeaders", {"headers": headers})
    return s


# ─────────────────────────── 认证 ───────────────────────────
def get_token(port):
    """静默走一遍 OAuth 授权码，换 access_token（和脚本同一个 client_id/scope）。

    ⚠️ 这一步必须用 profile 原生 UA：把 UA 改成 Windows/Edge 会被登录风控当成新设备，
       强制跳「创建通行密钥」拦截页，流程就走不下去了。
    """
    s = new_tab(port)
    s.call("Page.navigate", {"url": AUTH_URL})
    s.drain(15)
    code = None
    for e in s.events:
        if e.get("method") == "Page.frameNavigated" and not e["params"]["frame"].get("parentId"):
            m = re.search(r"[?&]code=([^&]+)", e["params"]["frame"]["url"])
            if m:
                code = urllib.parse.unquote(m.group(1))
    if not code:
        print("  [!] 没拿到授权码，当前页:", (s.ev("location.href") or "")[:120])
        print("      正文:", (s.body() or "")[:120].replace("\n", " "))
        return None
    body = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code", "code": code}).encode()
    req = urllib.request.Request("https://login.live.com/oauth20_token.srf", data=body,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        print("  [!] 换 token 失败:", e.code, e.read()[:160])
        return None
    tok = j.get("access_token") or ""
    print("  · access_token 长度 %d，refresh_token=%s，有效期 %ss" %
          (len(tok), bool(j.get("refresh_token")), j.get("expires_in")))
    return tok


def edge_headers(token, region="cn"):
    return {
        "authorization": "Bearer " + token,
        "x-rewards-appid": "EdgeDesktop",
        "x-rewards-partnerid": "EdgeHub",
        "x-rewards-country": region,
        "x-rewards-language": "zh-CN" if region == "cn" else "en-US",
        "accept": "*/*",
    }


# ─────────────────────────── DAPI ───────────────────────────
def read_profile(port, token, channel="edge", region="cn", ua=None, major="158"):
    """导航到 DAPI 地址读 profile —— 导航不受 CORS 限制，cookie 与自定义头都能带。"""
    h = edge_headers(token, region)
    s = new_tab(port, ua, h, major)
    s.goto("%s/dapi/me?channel=%s&options=Profile,Promotions" % (DAPI, channel), 9)
    txt = s.body()
    try:
        d = json.loads(txt)
    except Exception:
        print("  [%s] 返回非 JSON：%s" % (channel, txt[:120].replace("\n", " ")))
        return s, None
    if d.get("code") != 0:
        print("  [%s] code=%s：%s" % (channel, d.get("code"), txt[:120].replace("\n", " ")))
        return s, None
    return s, d.get("response") or {}


def find_promo(resp, name=PROMO_NAME):
    promos = (resp or {}).get("promotions") or []
    for p in promos:
        if str(p.get("name") or "") == name:
            return p
    for p in promos:
        if re.match(PROMO_PREFIX, str(p.get("name") or ""), re.I):
            return p
    return None


def snapshot(resp):
    p = find_promo(resp)
    if not p:
        return None
    a = p.get("attributes") or {}
    return {
        "name": p.get("name"),
        "offerid": a.get("offerid"),
        "type": a.get("report_offer_type"),
        "progress": a.get("progress"),
        "max": a.get("max"),
        "complete": a.get("complete"),
        "per_minutes": a.get("report_per_minutes"),
        "daily_minutes_max": a.get("daily_minutes_max"),
        "lastcompletedate": a.get("lastcompletedate"),
        "edge_usage": next((str(q.get("attributes", {}).get("Rewards_EdgeUsage_info"))
                            for q in (resp.get("promotions") or [])
                            if q.get("name") == "Rewards_EdgeUsage_progress_info"), None),
    }


def report(port, s, payload, region="cn"):
    """在 DAPI 同源页面里 POST 一次 activities（同源，不用管 CORS）。"""
    body = json.dumps(payload)
    expr = """
    (async () => {
      const r = await fetch('%s/dapi/me/activities', {
        method:'POST', credentials:'include',
        headers:{'accept':'*/*','content-type':'application/json; charset=UTF-8',
                 'x-rewards-appid':'EdgeDesktop','x-rewards-partnerid':'EdgeHub',
                 'x-rewards-country':'%s','x-rewards-language':'%s'},
        body: %s});
      const t = await r.text();
      let j = null; try { j = JSON.parse(t); } catch(e) {}
      const act = j && j.response && j.response.activity;
      return {status: r.status, code: j && j.code,
              balance: j && j.response && j.response.balance,
              activity: act ? {type: act.type, q: act.q, p: act.p, offerid: (act.a||{}).offerid} : null,
              msg: j && (j.error || j.message) || (j ? '' : t.slice(0,120))};
    })()
    """ % (DAPI, region, "zh-CN" if region == "cn" else "en-US", json.dumps(body))
    return s.ev(expr) or {}


def variants_for(snap):
    """候选 payload —— 逐个试，看哪一组能让 progress 动。"""
    offer = str(snap.get("offerid") or "DailyCheckIn_Edge")
    typ = str(snap.get("type") or "29")
    out = [
        ("A 原样：amount=1, type=%s" % typ,
         {"amount": 1, "attributes": {"offerid": offer}, "request_user_info": True, "type": typ}),
        ("B 按分钟：amount=%s(=report_per_minutes)" % snap.get("per_minutes"),
         {"amount": int(snap.get("per_minutes") or 5), "attributes": {"offerid": offer},
          "request_user_info": True, "type": typ}),
        ("C 带 minutes 字段：amount=5",
         {"amount": 5, "attributes": {"offerid": offer, "minutes": "5"},
          "request_user_info": True, "type": typ}),
        ("D 打到 714 通道：type=714",
         {"amount": 1, "attributes": {"offerid": offer}, "request_user_info": True, "type": "714"}),
        ("E 满额：amount=daily_minutes_max(%s)" % snap.get("daily_minutes_max"),
         {"amount": int(snap.get("daily_minutes_max") or 75), "attributes": {"offerid": offer},
          "request_user_info": True, "type": typ}),
    ]
    return out


def main():
    ap = argparse.ArgumentParser(description="Edge 浏览连签上报验证")
    ap.add_argument("--profile", default=os.path.expanduser("~/.config/chromium"),
                    help="已登录微软账号的 chromium profile 目录")
    ap.add_argument("--port", type=int, default=9222, help="CDP 调试端口，默认 9222")
    ap.add_argument("--region", default="cn", help="x-rewards-country，默认 cn")
    ap.add_argument("--variants", action="store_true", help="逐组试上报并回读")
    ap.add_argument("--dump", action="store_true", help="打印目标活动的 attributes 全量与所有 edge 相关 promo")
    ap.add_argument("--page", action="store_true",
                    help="不取 token，直接打开 rewards.bing.com/earn?section=streaks 抓页面里的「分钟」")
    args = ap.parse_args()

    major = chromium_version()
    edge_ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/%s.0.0.0 Safari/537.36 Edg/%s.0.0.0" % (major, major))
    print("chromium %s | 伪 Edge UA: Edg/%s" % (major, major))

    profile = copy_profile(args.profile)
    launch(profile, args.port)

    if args.page:
        print("\n[page] 打开 rewards.bing.com/earn?section=streaks（用 profile 自带 cookie，不取 token）")
        s = new_tab(args.port, edge_ua, None, major)
        s.goto("https://rewards.bing.com/earn?section=streaks", 12)
        txt = s.body()
        html = s.ev("document.documentElement.outerHTML") or ""
        print("  innerText %d 字符 / outerHTML %d 字符" % (len(txt), len(html)))
        seen = set()
        for tag, src in (("TEXT", txt), ("HTML", html)):
            for m in re.finditer(r".{0,90}(?:minut|分钟).{0,90}", src or "", re.I):
                frag = " ".join(m.group(0).split())
                if frag in seen:
                    continue
                seen.add(frag)
                print("  [%s] %s" % (tag, frag))
        if not seen:
            print("  （页面里没有 minute / 分钟 字样 —— 说明分钟数不在 HTML，得走接口）")
        print("\n  —— 页面正文前 800 字 ——")
        print("  " + (txt or "")[:800].replace("\n", "\n  "))
        return

    print("\n[1] 取 access_token（静默 OAuth）")
    token = get_token(args.port)
    if not token:
        raise SystemExit("[x] 拿不到 token，后面全 401")
    print("  ✓ token 就绪")

    print("\n[2] 读 Edge 通道（edge / web 对照）")
    s_edge, resp_edge = read_profile(args.port, token, "edge", args.region, edge_ua, major)
    snap = snapshot(resp_edge) if resp_edge else None
    print("  edge: 积分=%s 活动数=%s" %
          ((resp_edge or {}).get("balance"), len((resp_edge or {}).get("promotions") or [])))
    s_web, resp_web = read_profile(args.port, token, "web", args.region, edge_ua, major)
    print("  web : 积分=%s 活动数=%s" %
          ((resp_web or {}).get("balance"), len((resp_web or {}).get("promotions") or [])))

    if not snap:
        print("\n[x] Edge 通道里没有 %s —— 这个账号当前没有「Edge 浏览连签」活动。" % PROMO_NAME)
        return
    print("\n[3] 目标活动快照")
    for k, v in snap.items():
        print("    %-18s %s" % (k, v))

    if not args.variants:
        if args.dump:
            p = find_promo(resp_edge) or {}
            print("\n[3b] 目标活动 attributes 全量")
            print(json.dumps(p.get("attributes") or {}, ensure_ascii=False, indent=2))
            print("\n[3c] 所有 edge 相关 promo 的 name / attributes")
            for q in ((resp_edge or {}).get("promotions") or []):
                if "edge" not in str(q.get("name") or "").lower():
                    continue
                print("  · %s" % q.get("name"))
                print("    %s" % json.dumps(q.get("attributes") or {}, ensure_ascii=False)[:600])
        print("\n（加 --variants 才会真的发上报；上面这份快照就是服务端认定的当前状态）")
        return

    print("\n[4] 逐组试上报（每组回读 progress，认它才算成功）")
    base_progress = str(snap.get("progress"))
    for title, payload in variants_for(snap):
        print("\n  ── %s" % title)
        print("     payload:", json.dumps(payload, ensure_ascii=False))
        r = report(args.port, s_edge, payload, args.region)
        print("     →", json.dumps(r, ensure_ascii=False)[:260])
        time.sleep(3)
        _, after = read_profile(args.port, token, "edge", args.region, edge_ua, major)
        snap2 = snapshot(after) if after else None
        if not snap2:
            print("     回读失败")
            continue
        print("     progress %s → %s | complete=%s | edge_usage=%s" %
              (base_progress, snap2.get("progress"), snap2.get("complete"), snap2.get("edge_usage")))
        if str(snap2.get("progress")) != base_progress or str(snap2.get("complete")) == "True":
            print("     ✅ 这一组动了！用这个 payload")
            break
        base_progress = str(snap2.get("progress"))
    else:
        print("\n[x] 五组都没让 progress 动 —— 说明服务端不认 activities 上报，"
              "进度来自 Edge 客户端遥测（edge_trigger_histogram=Microsoft.Rewards.UsageThreshold）。")


if __name__ == "__main__":
    main()
