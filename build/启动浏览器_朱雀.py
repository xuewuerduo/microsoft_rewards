#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
朱雀面板任务：启动 Chromium 浏览器，配合「脚本猫-微软积分商城签到脚本」自动完成微软积分签到
（朱雀镜像环境：labwc + wayvnc + websockify(noVNC) 按需桌面，默认无头浏览器省资源）

【配置方式】
面板环境变量（朱雀「环境变量」页面添加，任务执行时自动注入任务进程）:
  必填 BING_ACCOUNTS   JSON 数组，每个账号的 name 即用户目录名，路径为
                       ${ZHUQUE_CHROME_USER_DATA:-/data/profiles}/user-<name>；
                       email 用于登录比对
                        例: [{"name":"long","email":"xuewuerduo@hotmail.com"},
                             {"name":"marvin","email":"ldhscu@outlook.com"}]
可选 BING_RUN_SECONDS  保持运行秒数，供「脚本猫-微软积分商城签到脚本」完成任务
                          （默认 900=15分钟；0=常驻不自动关闭）
可选 ZHUQUE_CHROME_USER_DATA  浏览器用户目录根路径（默认 /data/profiles）
可选 CHROME_BIN               Chromium 可执行文件路径（默认自动探测）
 可选 HEADLESS_MODE            浏览器显示模式：
                                  auto   （默认）无头启动；检测到未登录时，若 DESKTOP_ENABLE=1
                                          则自动拉起 noVNC 桌面让你通过网页登录，登录后自动回无头
                                  always 永远无头（未登录仅发通知，不拉桌面）
                                  gui    始终带界面（桌面 + GUI 浏览器，测试/调试用）
 可选 DESKTOP_ENABLE           是否允许脚本拉起桌面（默认 1；0=禁用，等价 always）
 可选 LUMEN_URL                桌面查看地址提示（默认 http://<主机>:8080/vnc.html）
 可选 DESKTOP_LOGIN_WAIT       等待手动登录的最长秒数（默认 0=不设超时，
                                  GUI 桌面一直保持到登录成功为止）

   脚本猫日志采集开关 SC_LOG_CAPTURE / SC_LOG_POLL / SC_LOG_BASELINE
                          （默认开启、30 秒轮询、now=仅本次任务新日志；
                          改 all=连接后先倾倒历史日志）在脚本顶部常量中修改。

搜索/签到相关参数（关键词、搜索次数、搜索延迟、浏览时长、前台/后台模式等）
请在脚本的 /* ==UserConfig== */ 中配置，脚本猫页面上可直接修改。
Python 脚本负责：启动前获取热搜词 → 启动浏览器 → 登录检查 → 采集脚本猫日志
（读取脚本猫 IndexedDB「logger」日志表 GM_log + 后台 console，按账号前缀精简
输出到朱雀任务日志；error 级别日志额外发送通知提醒）
→ 保持运行供脚本猫执行 → 到期关闭。

【登录判断】
1) 先从该账号 profile 的浏览器数据（Default/Cookies）直接判断：存在微软 Rewards
   登录会话 cookie `_RwBf`（.bing.com）→ 已登录该账号。
2) 再打开 rewards.bing.com/dashboard 确认：
   未跳转到登录页且（cookie 会话或页面检出会员等级/账号信息） → 已登录，继续下一步任务
   跳转到登录页（会话已失效）或均无任何登录证据           → 未登录：
                      HEADLESS_MODE=auto 且 DESKTOP_ENABLE=1 → 自动拉起 noVNC 桌面，
                      以 GUI 模式启动该账号浏览器，让你经 noVNC 网页手动登录，
                      登录完成后自动关闭桌面回到无头模式继续任务
                      否则仅发送「未登录」通知，继续任务（不阻塞）

【执行流程】
按 BING_ACCOUNTS 逐个账号启动浏览器（各自独立用户目录；默认无头）
→ dashboard 登录判断（未登录按上述规则处理）
→ 全部处理完后保持运行，让「脚本猫-微软积分商城签到脚本」按 UserConfig 配置自动执行
  （签到 / 前台+后台搜索 / 点击任务）
→ 到期全部关闭，通知汇总登录状态

首次使用请在浏览器中手动完成（经 noVNC http://<主机>:8080/vnc.html 实时查看桌面）：
  1. 登录 Microsoft 账号（会话保存在各自用户目录）

脚本猫扩展经 --load-extension 自动加载（账号 profile 已引用脚本猫解压扩展时跳过，模板 _template
手动安装后新账号克隆自模板即自带）；「脚本猫-微软积分商城签到脚本」与开发者模式已预装
在账号模板 _template 中，新账号由模板克隆即自带，无需手动安装。
"""

import os
import re
import json
import sys
import time
import random
import shutil
import glob
import signal
import socket
import struct
import base64
import threading
import urllib.request
import subprocess
import shlex
import sqlite3
import logging
from pathlib import Path
from urllib.parse import urlparse

# ==============================
# 🔧 图形界面显示（朱雀镜像 = 原生 Wayland / sway + wayvnc + noVNC）
#    镜像已在 entrypoint 中设置 WAYLAND_DISPLAY / XDG_RUNTIME_DIR，
#    浏览器通过 --ozone-platform=wayland 原生渲染，无需 X11 DISPLAY。
# ==============================

# 朱雀通知兼容（朱雀在执行任务时注入 PYTHONPATH，自动生成 helpers/notify.py，
# 故 `from notify import send` 可直接使用；未注入时主动探测 helpers 路径，
# 实在找不到则降级为仅打印）
try:
    from notify import send
except ImportError:
    try:
        for _p in ("/app/data/helpers", "/data/helpers"):
            if _p not in sys.path and os.path.isdir(_p):
                sys.path.append(_p)
        from notify import send
    except ImportError:
        def send(title, content):
            print(f"[通知] {title}\n{content}")

# 通知通道异常（如外部 notify 命令缺失）绝不能拖垮签到任务 → 统一容错包装
_send_impl = send


def send(title, content):
    try:
        _send_impl(title, content)
    except Exception as e:
        print(f"[通知] {title}（通知通道异常: {e}）")

# 日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
logger = logging.getLogger()

# 脚本内部参数（一般无需修改；可用朱雀任务级环境变量覆盖）
CHROME_USER_DATA_BASE = os.getenv("ZHUQUE_CHROME_USER_DATA", "/data/profiles")
STATE_FILE = os.getenv("ZHUQUE_STATE_FILE", "/app/data/chrome-browser-state.json")
CLOSE_AFTER = True          # 到期后是否关闭浏览器
RANDOM_DELAY = 0            # 任务开始时随机延迟上限秒数（0=不延迟）
CDP_BASE_PORT = 9222        # CDP 调试起始端口（每个账号依次 +1；设 0 关闭 CDP，跳过登录检查）
CHROME_BIN = os.getenv("CHROME_BIN", "")  # Chromium 可执行文件路径（留空自动探测）

# 🖥️ 显示模式（默认无头浏览器省资源；检测未登录时按需拉起 noVNC 桌面让用户登录）
# HEADLESS_MODE: auto(默认) / always(永远无头) / gui(始终带界面)
HEADLESS_MODE = os.getenv("HEADLESS_MODE", "auto").lower()
DESKTOP_ENABLE = os.getenv("DESKTOP_ENABLE", "1") in ("1", "true", "yes", "on")
DESKTOP_SCRIPT = os.getenv("DESKTOP_SCRIPT", "/usr/local/bin/desktop.sh")  # 桌面启停脚本
LUMEN_URL = os.getenv("LUMEN_URL", "http://<主机>:8080/vnc.html")  # noVNC 桌面访问地址提示
DESKTOP_SETTLE = 8              # 拉起桌面后等待秒数（等 labwc + chromium 就绪）
GUI_READY_TIMEOUT = int(os.getenv("GUI_READY_TIMEOUT", "45"))  # 等待 GUI 浏览器 CDP 就绪的最长秒数（首次启动 profile 较慢）
_TERMINATED = False             # 收到 SIGTERM（面板停止任务）置 True，强制走 finally 清理浏览器
DESKTOP_LOGIN_WAIT = int(os.getenv("DESKTOP_LOGIN_WAIT", "0"))  # 等待用户手动登录的最长秒数；0=不设超时，一直等到登录成功
DESKTOP_LOGIN_POLL = 5          # 登录状态轮询间隔（秒）

# GUI 浏览器由桌面（labwc autostart）启动时用到的文件
GUI_CMD_FILE = "/tmp/gui-browser-cmd"   # 兼容单窗口旧写法（仍支持）
GUI_CMD_DIR = "/tmp/gui-browser-cmds"   # 多窗口：目录下每个 .sh 启动一个账号的 GUI 浏览器
GUI_LOG_FILE = "/tmp/gui-browser.log"   # GUI 浏览器启动日志
LUMEN_HOSTNAME_FILE = "/tmp/lumen-hostname"  # desktop.sh 读取后作为 lumen --hostname，网页标题显示待登录账号

# 🐱 脚本猫日志采集（读取脚本猫 IndexedDB「ScriptCat」库「logger」表 = 脚本猫「运行日志」同一数据源）
SC_LOG_CAPTURE = True       # 是否采集脚本猫日志（GM_log + 后台脚本 console）
SC_LOG_POLL = 30            # 轮询间隔（秒）；设置过小会导致刷新太快
# now(默认)=只输出本次任务期间的新日志；all=连接后先倾倒「脚本运行开始时刻」以来的日志
# （朱雀面板「环境变量」页添加 SC_LOG_BASELINE=now / all 可覆盖）
SC_LOG_BASELINE = os.getenv("SC_LOG_BASELINE", "now").lower()
_SCRIPT_START_TS = int(time.time() * 1000)   # 脚本运行开始时刻（baseline=all 时作为日志游标起点）
SC_EXT_ID = "ndcooeababalnlpkfedmmbbbgkljhpjf"  # 脚本猫扩展 ID（Chrome 商店安装版）。仅为额外线索，
#   识别主要靠探测 IndexedDB（不依赖扩展名/ID，扩展猫/改名版同样适用）

# 热搜词生成（启动浏览器前先获取，供「脚本猫-微软积分商城签到脚本」读取；失败不影响任务）
GENERATE_HOTBOARD = True    # 是否在启动前生成热搜词文件（如保留单独热搜任务可设 False）
HOTBOARD_OUTPUT = os.getenv("ZHUQUE_HOTBOARD_OUTPUT", "/opt/novnc/hotboard_all.json")  # 输出文件（noVNC 静态目录）
HOTBOARD_API = "https://uapis.cn/api/v1/misc/hotboard"
HOTBOARD_PLATFORMS = [
    "bilibili", "acfun", "weibo", "zhihu", "zhihu-daily", "douyin", "kuaishou",
    "douban-movie", "douban-group", "tieba", "hupu", "ngabbs",
    "v2ex", "52pojie", "coolapk", "baidu", "thepaper", "toutiao",
    "qq-news", "sina", "sina-news", "netease-news", "huxiu", "ifanr", "sspai",
    "ithome", "ithome-xijiayi", "juejin", "jianshu", "guokr", "36kr", "51cto",
    "csdn", "nodeseek", "hellogithub", "lol", "genshin", "honkai", "starrail",
    "weread", "weatheralarm", "earthquake", "history"
]
HOTBOARD_CLEAN_PATTERN = re.compile(r'[^\u4e00-\u9fa5a-zA-Z0-9]')


def get_env(name: str, default):
    """读取朱雀面板环境变量（面板变量已注入任务进程环境）"""
    return os.getenv(name, default)


def load_accounts():
    """读取面板环境变量 BING_ACCOUNTS，name 即用户目录名，email 用于登录比对"""
    raw = os.getenv("BING_ACCOUNTS")
    if not raw:
        raise ValueError("❌ 面板环境变量 BING_ACCOUNTS 未设置！")
    try:
        accounts = json.loads(raw)
        if not isinstance(accounts, list):
            raise ValueError("BING_ACCOUNTS 必须是 JSON 数组")
        for acc in accounts:
            if "name" not in acc or "email" not in acc:
                raise ValueError(f"账号缺少 name 或 email 字段: {acc}")
        return accounts
    except Exception as e:
        raise ValueError(f"BING_ACCOUNTS 格式错误: {e}")


def generate_hotboard():
    """启动前先获取热搜词写入文件（供「脚本猫-微软积分商城签到脚本」读取；失败不影响任务）"""
    if not GENERATE_HOTBOARD:
        return
    logger.info("🔥 正在获取热搜词...")
    try:
        import requests
    except ImportError:
        logger.warning("⚠️ 未安装 requests 库，跳过热搜词获取")
        return
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
    seen = set()
    entries = []
    for platform in HOTBOARD_PLATFORMS:
        try:
            resp = requests.get(f"{HOTBOARD_API}?type={platform}", headers=headers, timeout=10)
            resp.raise_for_status()
            hot_list = resp.json().get("list", [])
            if not isinstance(hot_list, list):
                continue
            for item in hot_list:
                raw = str(item.get("title", "")).strip()
                if not raw:
                    continue
                cleaned = HOTBOARD_CLEAN_PATTERN.sub('', raw)
                if 2 <= len(cleaned) <= 20 and cleaned not in seen:
                    seen.add(cleaned)
                    entries.append({"title": cleaned})
        except Exception as e:
            logger.warning(f"  ⚠️ 跳过 {platform}: {e}")
            continue
    random.shuffle(entries)
    output = {
        "msg": "请求成功",
        "code": 200,
        "data": entries,
        "timestamp": int(time.time() * 1000),
    }
    # noVNC 的 websockify 以 --web=/usr/share/novnc 提供静态文件，
    # 浏览器脚本只能经 http://<主机>:8080/hotboard_all.json 拉到（写 /opt/novnc 不对外可见），
    # 故双写：保留原配置路径 + 写到实际 web 根。
    served = "/usr/share/novnc/hotboard_all.json"
    paths = [HOTBOARD_OUTPUT]
    if served not in paths:
        paths.append(served)
    for p in paths:
        try:
            Path(p).parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(output, f, ensure_ascii=False, indent=2)
            logger.info(f"✅ 热搜词生成完成：{len(entries)} 条 → {p}")
        except Exception as e:
            logger.warning(f"⚠️ 写入热搜词文件失败 {p}: {e}")


# ==============================
# 📡 脚本猫日志监听（CDP 直连，按浏览器用户输出到朱雀任务日志）
# ==============================

def _ws_connect(url):
    """极简 WebSocket 握手（无第三方依赖），返回已连接的 socket"""
    parsed = urlparse(url)
    host, port = parsed.hostname, parsed.port or 80
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    sock = socket.create_connection((host, port), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "\r\n"
    )
    sock.sendall(req.encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError("ws 握手失败")
        resp += chunk
    if b"101" not in resp.split(b"\r\n", 1)[0]:
        raise ConnectionError("ws 握手被拒绝")
    return sock


def _ws_send(sock, payload, opcode=0x1):
    """发送一个（客户端必须掩码的）数据帧"""
    mask = os.urandom(4)
    length = len(payload)
    if length < 126:
        header = struct.pack("!BB", 0x80 | opcode, 0x80 | length)
    elif length < 65536:
        header = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, length)
    else:
        header = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, length)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    sock.sendall(header + mask + masked)


def _ws_recv_frame(sock):
    """读取一个帧，返回 (fin, opcode, payload)"""
    def _read(n):
        data = b""
        while len(data) < n:
            chunk = sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError("连接关闭")
            data += chunk
        return data

    b1, b2 = _read(2)
    fin = (b1 & 0x80) != 0
    opcode = b1 & 0x0F
    masked = (b2 & 0x80) != 0
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", _read(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", _read(8))[0]
    mask = _read(4) if masked else None
    payload = _read(length)
    if mask:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return fin, opcode, payload


def _ws_recv_message(sock):
    """接收一条完整文本消息；处理 ping/pong 与分片；连接关闭返回 None"""
    payload = b""
    fin = True
    while True:
        fin, opcode, chunk = _ws_recv_frame(sock)
        if opcode == 0x9:  # ping → pong
            _ws_send(sock, chunk, opcode=0xA)
            continue
        if opcode == 0x8:  # close
            return None
        payload += chunk
        if fin:
            if opcode == 0x1:
                return payload.decode("utf-8", "replace")
            return None


# 只输出脚本猫（用户脚本 GM_log）日志：不再监听/打印浏览器控制台、页面异常与浏览器层日志。


# ==============================
# 🐱 脚本猫日志采集（GM_log 存于脚本猫 IndexedDB「ScriptCat」库「logger」表）
# ==============================
_CDP_ID_LOCK = threading.Lock()
_CDP_ID = [0]


def _cdp_send(sock, method, params=None):
    """发送一条带 id 的 CDP 命令，返回命令 id（用于请求/响应匹配）"""
    with _CDP_ID_LOCK:
        _CDP_ID[0] += 1
        mid = _CDP_ID[0]
    _ws_send(sock, json.dumps({"id": mid, "method": method, "params": params or {}}).encode())
    return mid


# 在扩展后台执行，读取其 IndexedDB 日志表（__DB__=库名，__LT__=上次时间戳，均为运行期替换）
_SC_IDB_TEMPLATE = """(async () => {
  const LT = __LT__;
  const DB = __DB__;
  try {
    const db = await new Promise((res, rej) => {
      const r = indexedDB.open(DB);
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
      r.onblocked = () => rej(new Error("blocked"));
    });
    if (!db.objectStoreNames.contains("logger")) { db.close(); return []; }
    const tx = db.transaction("logger", "readonly");
    const idx = tx.objectStore("logger").index("createtime");
    const out = [];
    await new Promise((res, rej) => {
      const q = idx.openCursor(IDBKeyRange.lowerBound(LT), "next");
      q.onsuccess = () => {
        const c = q.result;
        if (!c) { res(); return; }
        const v = c.value;
        if (v && typeof v.createtime === "number" && v.createtime > LT) {
          out.push({
            l: v.level || "info",
            m: String(v.message || "").slice(0, 2000),
            n: (v.label && v.label.name) || "",
            c: (v.label && v.label.component) || "",
            t: v.createtime
          });
        }
        c.continue();
      };
      q.onerror = () => rej(q.error);
    });
    db.close();
    return out;
  } catch (e) {
    return [{ l: "error", m: "读取脚本猫日志失败: " + (e && e.message || e), n: "", c: "", t: 0 }];
  }
})()"""

# 探测表达式：枚举扩展自身的所有 IndexedDB，返回含「logger」日志表的库名（用于识别脚本猫/扩展猫）
_SC_PROBE_JS = """(async () => {
  try {
    const dbs = await indexedDB.databases();
    const out = [];
    for (const d of (dbs || [])) {
      const name = d.name;
      const r = await new Promise((res, rej) => {
        const req = indexedDB.open(name);
        req.onsuccess = () => res(req.result);
        req.onerror = () => rej(req.error);
        req.onblocked = () => rej(new Error("blocked"));
      });
      let hasLogger = false;
      try {
        for (const n of r.objectStoreNames) {
          if (n === "logger") { hasLogger = true; break; }
        }
      } catch (e) {}
      r.close();
      out.push({ name: name, logger: hasLogger });
    }
    return out;
  } catch (e) {
    return { err: String(e && e.message || e) };
  }
})()"""


def _sc_find_candidates(port):
    """返回所有候选 CDP 目标 ws：扩展 service worker / 扩展页面（不依赖扩展名与 ID）"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3) as r:
            targets = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return []
    candidates = []
    for t in targets:
        ws = t.get("webSocketDebuggerUrl")
        if not ws:
            continue
        url = (t.get("url") or "").lower()
        ttype = t.get("type")
        if ttype == "service_worker" and url.startswith("chrome-extension://"):
            candidates.append(ws)
        elif ttype == "page" and url.startswith("chrome-extension://"):
            candidates.append(ws)
        elif SC_EXT_ID and SC_EXT_ID in url:
            candidates.append(ws)
    seen, out = set(), []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def _sc_probe_dbname(ws):
    """连接候选目标并探测其 IndexedDB，返回拥有「logger」日志表的库名（识别脚本猫/扩展猫）；
    非脚本猫或失败返回 None"""
    try:
        sess = _CdpSession(ws)
        try:
            res = sess.evaluate(_SC_PROBE_JS, timeout=15)
        finally:
            sess.close()
        if isinstance(res, list):
            for d in res:
                if d.get("logger"):
                    return d.get("name")
    except Exception:
        pass
    return None


# ==============================================
# 📋 朱雀通知：解析「脚本猫-微软积分商城签到脚本」输出的 QLREPORT 结构化日志，按账号发送通知
# ==============================================
_QL_START_PREFIX = "[QLREPORT-START]"
_QL_END_PREFIX = "[QLREPORT-END]"
_QL_MSG_PREFIX = "[QLREPORT-MSG]"
_QL_START_SENT = {}      # (name, date) -> True，启动通知每日每账号仅发一次
_QL_SENT_LOCK = threading.Lock()


def _fmt_start_report(data):
    """格式化启动报告：今日任务数量"""
    lines = ["🛠️ 今日任务数量："]
    sc = data.get("search") or {}
    lines.append(f"  🔍 搜索：电脑 {sc.get('pc', 0)} 积分 + 手机 {sc.get('m', 0)} 积分")
    rd = data.get("read") or {}
    lines.append(f"  📖 阅读：约 {rd.get('articles', 0)} 篇（上限 {rd.get('max', 30)} 积分）")
    pm = data.get("promos") or {}
    lines.append(f"  🧩 活动：{pm.get('count', 0)} 个")
    sg = data.get("sign") or {}
    lines.append(f"  📅 签入：{sg.get('count', 1)} 次")
    return "\n".join(lines)


def _fmt_end_report(data):
    """格式化结束报告：任务进度 + 积分汇总"""
    lines = ["🏁 任务结束，进度汇总："]
    sc = data.get("search")
    if sc:
        lines.append(f"  🔍 搜索：{sc.get('pc', '-')}（电脑） / {sc.get('m', '-')}（手机）")
    rd = data.get("read")
    if rd:
        lines.append(f"  📖 阅读：{rd}")
    pm = data.get("promos")
    if pm:
        lines.append(f"  🧩 活动：{pm}")
    sg = data.get("sign")
    if sg:
        lines.append(f"  📅 签入：{sg}")
    if data.get("todayPoints") is not None:
        lines.append(f"✨ 今日获得积分：{data['todayPoints']}")
    if data.get("availablePoints") is not None:
        lines.append(f"💰 当前总积分：{data['availablePoints']}")
    return "\n".join(lines)


def _handle_ql_report(name, line):
    """处理一条 QLREPORT 日志：启动报告每日每账号发一次，结束报告直接发。
    返回是否需要在任务日志中打印（START 不打印，END/MSG 打印结果）。"""
    try:
        end = line.index("]")
        prefix = line[:end + 1]
        data = json.loads(line[end + 1:])
    except Exception:
        return False
    if prefix == _QL_START_PREFIX:
        today = time.strftime("%Y-%m-%d")
        with _QL_SENT_LOCK:
            key = (name, today)
            if key in _QL_START_SENT:
                return False
            _QL_START_SENT[key] = True
        send(f"【{name}】今日任务开始", _fmt_start_report(data))
        return False
    elif prefix == _QL_END_PREFIX:
        send(f"【{name}】任务结束", _fmt_end_report(data))
        _on_account_done(name, data)
        return True
    elif prefix == _QL_MSG_PREFIX:
        send(f"【{name}】{data.get('title', '')}", data.get('text', ''))
        return True
    return False


# ==============================================
# ✅ 账号任务完成跟踪：单账号完成即关浏览器，全部完成即通知并停止任务
# ==============================================
_ACCOUNT_BROWSERS = {}    # name -> {"pid":.., "port":..}
_ACCOUNT_END_DATA = {}    # name -> 结束报告数据
_ACCOUNT_DONE = {}        # name -> True
_ACCOUNT_LOCK = threading.Lock()
_ALL_DONE = threading.Event()


def _on_account_done(name, data):
    """账号任务全部完成：保存进度 → 关闭该浏览器 → 全部完成则汇总通知并停止"""
    with _ACCOUNT_LOCK:
        if _ACCOUNT_DONE.get(name):
            return
        _ACCOUNT_DONE[name] = True
        _ACCOUNT_END_DATA[name] = data
        info = _ACCOUNT_BROWSERS.get(name)
    if info and (info.get("port") or info.get("pid")):
        logger.info(f"✅ 账号 {name} 任务全部完成，关闭浏览器")
        close_browser(info.get("user_dir"), info.get("port"))
    if data is None:
        # 休眠场景（任务早已完成、本次只是复检）→ 关闭浏览器并通知，节省资源
        send("【账号完成】", f"✅ 账号 {name} 今日任务已完成，浏览器已关闭（休眠节省资源）。")
    with _ACCOUNT_LOCK:
        remaining = [n for n, _ in _ACCOUNT_BROWSERS.items() if not _ACCOUNT_DONE.get(n)]
        all_names = list(_ACCOUNT_BROWSERS.keys())
    if not remaining and all_names:
        parts = []
        for n in all_names:
            d = _ACCOUNT_END_DATA.get(n)
            parts.append(f"【{n}】\n" + (_fmt_end_report(d) if d else "已完成"))
        send("【任务完成】全部账号已完成", "✅ 全部账号任务已完成！\n\n" + "\n\n".join(parts))
        _ALL_DONE.set()


def _sc_reader(name, port):
    """轮询读取脚本猫/扩展猫 IndexedDB 日志（=扩展「运行日志」同一数据源），
    仅打印日志内容（精简），错误日志额外发送通知"""
    baseline = SC_LOG_BASELINE
    while True:
        dbname, ws = None, None
        for cand in _sc_find_candidates(port):
            dn = _sc_probe_dbname(cand)
            if dn:
                dbname, ws = dn, cand
                break
        if not ws:
            time.sleep(5)
            continue
        try:
            sock = _ws_connect(ws)
        except Exception:
            time.sleep(5)
            continue
        sock.settimeout(1)
        if baseline == "all":
            # 首次倾倒：从「脚本运行开始时刻」起拉日志，识别「今日已完成」的账号并关闭浏览器
            #（不拉脚本运行前的历史日志，避免跨天残留/手动复跑的历史日志误触发关闭）
            last_ts = _SCRIPT_START_TS
            baseline = "now"
        else:
            last_ts = int(time.time() * 1000)   # 只采集本次任务期间的新日志
        next_poll = time.time() + SC_LOG_POLL
        pending = {}   # 命令 id -> "poll"
        try:
            while True:
                try:
                    msg = _ws_recv_message(sock)
                except socket.timeout:
                    msg = None
                if msg is not None:
                    try:
                        ev = json.loads(msg)
                    except Exception:
                        ev = None
                    if ev is not None:
                        if ev.get("id") is not None:
                            kind = pending.pop(ev["id"], None)
                            if kind == "poll":
                                res = ((ev.get("result") or {}).get("result") or {})
                                if not res.get("exceptionDetails"):
                                    max_ts = last_ts
                                    errs = []
                                    for lg in (res.get("value") or []):
                                        t = int(lg.get("t") or 0)
                                        if t > max_ts:
                                            max_ts = t
                                        if t and t <= last_ts:
                                            continue
                                        lvl = lg.get("l") or "info"
                                        comp = lg.get("c") or ""
                                        sname = (lg.get("n") or "").strip()
                                        # 完全忽略脚本猫插件自身日志：只采集能识别出用户脚本（有脚本名）的日志
                                        if not sname:
                                            continue
                                        if comp and comp != "GM_log":
                                            tag = f"内部[{comp}]"
                                        else:
                                            tag = sname[:40]
                                        line = (lg.get("m") or "").replace("\n", " ↵ ")
                                        if line.startswith("[QLREPORT-"):
                                            # QLREPORT 结构化报告：不打印，仅走通知
                                            _handle_ql_report(name, line)
                                            continue
                                        # 休眠日志 = 该账号今日任务早已完成、本次只是复检 → 直接关闭浏览器节省资源
                                        if "今日所选任务已全部完成" in line and "休眠" in line:
                                            _on_account_done(name, None)
                                        ts = lg.get("t") or 0
                                        tt = time.strftime("%H:%M:%S", time.localtime(ts / 1000)) if ts else "--:--:--"
                                        print(f"[{tt}] [{name}] [{lvl}] {line}", flush=True)
                                        if lvl == "error":
                                            errs.append(f"{tag}: {line}")
                                    if max_ts > last_ts:
                                        last_ts = max_ts
                                    if errs:
                                        send("【脚本猫错误日志】",
                                             f"账号 {name}:\n" + "\n".join(errs[:10]))
                if time.time() >= next_poll:
                    pid = _cdp_send(sock, "Runtime.evaluate", {
                        "expression": _SC_IDB_TEMPLATE
                                      .replace("__DB__", json.dumps(dbname))
                                      .replace("__LT__", str(last_ts)),
                        "awaitPromise": True,
                        "returnByValue": True,
                    })
                    pending[pid] = "poll"
                    next_poll = time.time() + SC_LOG_POLL
        except Exception:
            pass
        finally:
            try:
                sock.close()
            except Exception:
                pass
        time.sleep(3)


def _sc_watch(name, port):
    """周期确保脚本猫日志读取线程存活（扩展 service worker 重启/挂起后自动重连）"""
    while True:
        if not any(th.name == f"sc-{name}" for th in threading.enumerate()):
            th = threading.Thread(target=_sc_reader, args=(name, port), name=f"sc-{name}", daemon=True)
            th.start()
        time.sleep(15)


def find_chrome():
    """查找 Chromium 可执行文件路径"""
    if CHROME_BIN and os.path.isfile(CHROME_BIN):
        return CHROME_BIN
    for name in ["ungoogled-chromium", "chromium", "chromium-browser",
                  "google-chrome", "google-chrome-stable", "chrome"]:
        p = shutil.which(name)
        if p:
            return p
    for p in ["/usr/bin/ungoogled-chromium", "/usr/bin/chromium",
              "/usr/bin/chromium-browser", "/opt/google/chrome/chrome"]:
        if os.path.isfile(p):
            return p
    raise FileNotFoundError("❌ 未找到 Chromium 可执行文件，请设置环境变量 CHROME_BIN")


def get_running_pid(user_dir: str):
    """返回使用该用户目录的浏览器主进程 PID，无则返回 None"""
    try:
        ret = subprocess.run(
            ["pgrep", "-f", f"user-data-dir={user_dir}"],
            capture_output=True, text=True
        )
        if ret.returncode == 0 and ret.stdout.strip():
            return int(ret.stdout.strip().split()[0])
    except Exception:
        pass
    return None


def kill_all_for_profile(user_dir: str):
    """强制结束所有使用该用户目录的浏览器进程（含子进程树）。
    用于切换到 GUI 模式前彻底清理残留 headless 实例，避免与 GUI 抢 profile。"""
    try:
        ret = subprocess.run(
            ["pgrep", "-f", f"user-data-dir={user_dir}"],
            capture_output=True, text=True
        )
        pids = [int(x) for x in ret.stdout.strip().split()] if ret.returncode == 0 and ret.stdout.strip() else []
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                continue
        for _ in range(10):
            alive = []
            for pid in pids:
                try:
                    os.kill(pid, 0)
                    alive.append(pid)
                except ProcessLookupError:
                    pass
            if not alive:
                break
            time.sleep(1)
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if pids:
            logger.info(f"  🧹 已清理 profile 残留浏览器进程: {pids}")
    except Exception:
        pass


def _force_chinese_ui(user_dir: str):
    """强制浏览器 UI 语言为中文：修改 profile 的 Default/Preferences 中
    intl.selected_languages 与 intl.app_locale（chromium UI 语言在首次创建
    profile 时由 selected_languages 决定，--lang 参数只影响网页 Accept-Language，
    不改变已初始化 profile 的 UI 语言）。"""
    try:
        prefs_path = os.path.join(user_dir, "Default", "Preferences")
        if not os.path.exists(prefs_path):
            return
        with open(prefs_path, "r", encoding="utf-8") as f:
            prefs = json.load(f)
        intl = prefs.setdefault("intl", {})
        if intl.get("selected_languages") != "zh-CN,zh,en-US,en":
            intl["selected_languages"] = "zh-CN,zh,en-US,en"
            intl["app_locale"] = "zh-CN"
            prefs["intl"] = intl
            with open(prefs_path, "w", encoding="utf-8") as f:
                json.dump(prefs, f, ensure_ascii=False)
            logger.info("  🌐 已强制设置浏览器 UI 语言为中文")
    except Exception:
        pass


def _prep_profile(user_dir: str, kill_existing: bool = True):
    """启动浏览器前清理 profile：杀掉同目录旧实例并删除残留锁文件。
    避免旧 chromium 进程/残留 Singleton 锁导致新实例无法启动或多实例抢占窗口。
    用户脚本由模板 _template 预装（ScriptCat 扩展经 --load-extension 加载；账号 profile
    已引用脚本猫解压扩展时自动跳过，避免重复加载——模板手动安装后新账号克隆自模板即自带），
    无需每次安装。"""
    if kill_existing:
        kill_all_for_profile(user_dir)
        time.sleep(1)
    _force_chinese_ui(user_dir)
    for f in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
        try:
            p = os.path.join(user_dir, f)
            if os.path.lexists(p):
                os.remove(p)
        except Exception:
            pass


# 浏览器扩展自动加载目录（放入含 manifest.json 的解压扩展目录即自动加载）
EXTENSION_DIRS = ("/app/extensions", "/data/extensions")


def _profile_has_scriptcat(user_dir: str) -> bool:
    """profile 的 Preferences 是否已引用脚本猫解压扩展（path 指向 scriptcat 目录）。
    模板 _template 手动安装脚本猫后，新账号克隆自模板即自带该引用，无需再 --load-extension。"""
    try:
        prefs = os.path.join(user_dir, "Default", "Preferences")
        if not os.path.exists(prefs):
            return False
        with open(prefs, "r", encoding="utf-8") as f:
            d = json.load(f)
        settings = d.get("extensions", {}).get("settings", {})
        return any(
            isinstance(v, dict) and str(v.get("path", "")).rstrip("/").endswith("scriptcat")
            for v in settings.values()
        )
    except Exception:
        return False


def _extension_load_arg(user_dir: str = None):
    """返回 --load-extension 参数（逗号分隔的已解包扩展目录）。
    通用机制：把含 manifest.json 的解压扩展目录放入 EXTENSION_DIRS 中任一目录即自动加载，
    例如 /app/extensions/scriptcat（已打包脚本猫 ScriptCat）。
    若 profile 已引用脚本猫解压扩展（模板手动安装/账号克隆自模板自带），则返回 None 跳过，
    避免与已加载扩展重复加载冲突。无可用扩展时返回 None。"""
    if user_dir and _profile_has_scriptcat(user_dir):
        return None
    dirs = []
    for base in EXTENSION_DIRS:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            ext_dir = os.path.join(base, name)
            if os.path.isdir(ext_dir) and os.path.exists(os.path.join(ext_dir, "manifest.json")):
                dirs.append(ext_dir)
    if not dirs:
        return None
    return "--load-extension=" + ",".join(dirs)


def launch_chrome(user_dir: str, port: int = 0, headless: bool = True):
    """后台启动 Chromium（不阻塞，浏览器常驻）。
    headless=True  → --headless=new 无头模式（默认，省资源，CDP 自动化）；
    headless=False → 带界面（需 Wayland 桌面已运行，用于手动登录）。"""
    chrome = find_chrome()
    cmd = [
        chrome,
        "--no-sandbox",
        f"--user-data-dir={user_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
        "--disable-dev-shm-usage",
        "--window-size=1920,1080",
        "--accept-lang=zh-CN,zh,en-US,en",
        "https://rewards.bing.com",
    ]
    if headless:
        cmd.insert(3, "--headless=new")
        cmd.insert(4, "--disable-gpu")
    else:
        # 带界面：原生 Wayland（labwc 桌面），可经 noVNC 网页实时查看
        cmd.insert(3, "--ozone-platform=wayland")
        cmd.insert(4, "--start-maximized")
    # 注意：不要加 --disable-extensions，否则「脚本猫-微软积分商城签到脚本」无法运行
    if port:
        cmd.insert(3, f"--remote-debugging-port={port}")
        cmd.insert(4, "--remote-allow-origins=*")

    _ext = _extension_load_arg(user_dir)
    if _ext:
        cmd.insert(-1, _ext)  # 插在 URL 之前

    logger.info(f"🖥️  正在启动 Chromium（用户目录: {user_dir}, 无头={headless}）...")
    _prep_profile(user_dir)
    # ungoogled-chromium 忽略 --lang 参数，需靠环境变量 LANGUAGE/LANG 让 UI 与网页为中文
    env = dict(os.environ)
    env.setdefault("LANG", "zh_CN.UTF-8")
    env.setdefault("LANGUAGE", "zh_CN:zh")
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=env, start_new_session=True)
    return proc


LOGIN_HOSTS = ("login.live.com", "login.microsoftonline.com", "signin.live.com")
LOGIN_CHECK_WAIT = 8        # 打开 rewards dashboard 后等待「跳转到登录页」的秒数（过几秒未跳转即视为已登录）


class _CdpSession:
    """阻塞式 CDP 会话（不依赖 selenium/chromedriver）：发命令 → 等待对应 id 响应"""

    def __init__(self, ws_url):
        self.sock = _ws_connect(ws_url)
        self._mid = 0

    def _recv_until(self, target_id, timeout):
        self.sock.settimeout(timeout)
        deadline = time.time() + timeout
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError("CDP 响应超时")
            try:
                msg = _ws_recv_message(self.sock)
            except socket.timeout:
                raise TimeoutError("CDP 响应超时")
            if msg is None:
                raise ConnectionError("CDP 连接关闭")
            try:
                ev = json.loads(msg)
            except Exception:
                continue
            if ev.get("id") == target_id:
                return ev

    def call(self, method, params=None, timeout=15):
        with threading.Lock():
            self._mid += 1
            mid = self._mid
        _ws_send(self.sock, json.dumps(
            {"id": mid, "method": method, "params": params or {}}).encode())
        resp = self._recv_until(mid, timeout)
        if resp.get("error"):
            raise RuntimeError(f"CDP {method} 错误: {resp['error']}")
        return resp.get("result", {})

    def evaluate(self, expr, timeout=20):
        """在页面主世界执行表达式并返回值（awaitPromise/returnByValue）"""
        res = self.call("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": True,
        }, timeout)
        inner = res.get("result") or {}
        if inner.get("exceptionDetails"):
            raise RuntimeError("页面脚本异常")
        return inner.get("value")

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def _find_page_target(port):
    """返回浏览器第一个可用的 page 类型 CDP target，无则返回 None"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as r:
            targets = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None
    for t in targets:
        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
            return t
    return None


# 页面状态表达式：在页面内提取 host/加载状态/邮箱/账号入口（避免回传整页 HTML）
# 邮箱从文本节点提取（TreeWalker，参照参考脚本），避免正则匹配到脚本/属性里的邮箱
_PAGE_STATE_JS = r"""(() => {
  const emails = [];
  const re = /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g;
  if (document.body) {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode()) !== null) {
      let m; const s = n.nodeValue;
      while ((m = re.exec(s)) !== null) emails.push(m[0]);
    }
  }
const ids = ["#me_name", "#me_email", "#id_l", "#mectrl_headerPicture", "[class*=me-]"];
  let profileText = "";
  for (const sel of ids) {
    const el = document.querySelector(sel);
    if (el) { const tx = (el.innerText || "").trim(); if (tx) { profileText = tx; break; } }
  }
  // 正向登录证据：已登录的 rewards dashboard 会显示会员等级徽章（金牌会员等）、
  // 账号头像/账号控件；未登录只有登录/加入引导，无这些元素。
  const bodyText = (document.body ? document.body.innerText : "").slice(0, 4000);
  const memberLevel = /金牌会员|银牌会员|铜牌会员|钻石会员|gold member|silver member|bronze member/i.test(bodyText);
  const hasAvatar = !!document.querySelector("#mectrl_headerPicture, img[class*=meavatar], img[src*=\"account.microsoft.com\"]");
  const signInCTA = !!document.querySelector("a[href*=\"login.live.com\"], a[href*=\"login.microsoftonline.com\"], #id_signin");
  return {
    host: location.hostname,
    ready: document.readyState,
    emails: emails.map(function (e) { return e.toLowerCase(); })
                .filter(function (v, i, a) { return a.indexOf(v) === i; })
                .slice(0, 20),
    profileText: profileText,
    hasIdL: !!document.querySelector("a#id_l, button#id_l, div#id_l, #me_name, #me_email"),
    memberLevel: memberLevel,
    hasAvatar: hasAvatar,
    signInCTA: signInCTA,
    loggedIn: !!(profileText || hasAvatar || memberLevel)
  };
})()"""


def _cookie_login_state(user_dir):
    """从 profile 浏览器数据（Default/Cookies 数据库）直接判断微软 Rewards 登录会话。

    _RwBf cookie（.bing.com 域）是微软 Rewards 的登录会话 cookie：存在 = 已登录该账号；
    不存在 = 未登录（会话不存在/已过期/从未登录）。
    无需启动浏览器或加载页面即可判断。

    返回 True/False；读取失败返回 None（调用方回退到页面判断）。"""
    cdb = os.path.join(user_dir, "Default", "Cookies")
    if not os.path.exists(cdb):
        return None
    tmp = cdb + ".logincheck"
    try:
        for ext in ("", "-wal", "-shm"):
            src = cdb + ext
            if os.path.exists(src):
                shutil.copy2(src, tmp + ext)
        con = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True, timeout=3)
        try:
            row = con.execute(
                "select count(*) from cookies where name in ('_RwBf','RwBf') "
                "and (host_key like '%bing.com' or host_key like '%microsoft.com')"
            ).fetchone()
            return bool(row and row[0])
        finally:
            con.close()
    except Exception:
        return None
    finally:
        for ext in ("", "-wal", "-shm"):
            try:
                os.remove(tmp + ext)
            except Exception:
                pass


def _read_page_state(sess):
    """读取页面状态 {host, ready, emails, profileText, hasIdL}，失败返回 None"""
    try:
        st = sess.evaluate(_PAGE_STATE_JS)
        if isinstance(st, dict):
            st.setdefault("host", "")
            st.setdefault("ready", "")
            st.setdefault("emails", [])
            st.setdefault("profileText", "")
            st.setdefault("hasIdL", False)
            st.setdefault("memberLevel", False)
            st.setdefault("hasAvatar", False)
            st.setdefault("signInCTA", False)
            st.setdefault("loggedIn", False)
            return st
    except Exception:
        pass
    return None


def _goto(sess, url):
    """导航到指定页面（失败忽略，靠轮询兜底）"""
    try:
        sess.call("Page.navigate", {"url": url}, timeout=15)
    except Exception:
        pass


def check_login(port: int, expected_email: str, navigate: bool = True,
                user_dir: str = None) -> dict:
    """登录判断（浏览器数据 + CDP 页面双信号）：
    1) 先从 profile 的浏览器数据（Default/Cookies）判断：存在微软 Rewards 登录会话
       cookie `_RwBf` → 已登录该账号（无需加载页面）；
    2) 再打开 rewards.bing.com/dashboard 确认——
        跳转到登录页（login.live.com / login.microsoftonline.com） → 未登录（会话已失效）
        停留 dashboard 且出现正向登录证据（会员等级徽章/账号头像/账号控件） → 已登录，
                       再从页面 DOM 提取邮箱/显示名，与 expected_email 比对。
        停留 dashboard 且 cookie 与会话均无任何登录证据 → 未登录。
    返回: {ok, matched, current_email, profile_text, reason}
      ok       = 已登录（cookie 会话存在，或 dashboard 检出登录态证据）
      matched  = 已登录且页面邮箱与 expected_email 一致（邮箱未找到时 None）
      current_email = 页面提取到的邮箱（可能多个，取第一个）

    navigate=True  → 先导航到 dashboard 再判断（一次性检查，如启动时/任务结束）
    navigate=False → 不导航，只读取当前页面状态判断（用于等待用户手动登录的
                     轮询，避免反复导航打断用户正在操作的登录页）"""
    result = {"ok": False, "matched": False, "current_email": None,
              "profile_text": "", "reason": "检查失败"}
    sess = None
    try:
        cookie_login = _cookie_login_state(user_dir) if user_dir else None
        target = _find_page_target(port)
        if not target:
            raise ConnectionError("未找到页面 target（浏览器可能未就绪）")
        sess = _CdpSession(target["webSocketDebuggerUrl"])
        if navigate:
            _goto(sess, "https://rewards.bing.com/dashboard")
        host = ""
        emails = []
        profile_text = ""
        logged_in = False
        deadline = time.time() + LOGIN_CHECK_WAIT
        while time.time() < deadline:
            time.sleep(2)
            st = _read_page_state(sess)
            if st:
                host = st["host"]
                if any(k in host for k in LOGIN_HOSTS):
                    break
                emails = st.get("emails") or []
                profile_text = st.get("profileText") or ""
                logged_in = bool(st.get("loggedIn"))
        if any(k in host for k in LOGIN_HOSTS):
            result["reason"] = "未登录（rewards.bing.com/dashboard 跳转到登录页）"
        elif cookie_login is True or logged_in:
            result["ok"] = True
            # 已登录：与预期账号邮箱比对
            result["current_email"] = emails[0] if emails else None
            result["profile_text"] = profile_text
            exp = (expected_email or "").strip().lower()
            if emails:
                if exp and exp in emails:
                    result["matched"] = True
                    result["reason"] = f"已登录，账号匹配（{emails[0]}）"
                else:
                    result["matched"] = False
                    result["reason"] = (f"⚠️ 已登录但账号不匹配！期望 {expected_email}，"
                                        f"页面显示 {emails[0]}，请确认登录的是否为对应账号")
            else:
                result["matched"] = None
                result["reason"] = ("已登录，但页面未显示邮箱，无法核对账号"
                                    "（若显示名含账号信息：" + (profile_text.splitlines()[0] if profile_text else "") + "）")
    except Exception as e:
        result["reason"] = f"登录检查异常: {e}"
        logger.warning(f"  登录检查失败: {e}")
    finally:
        if sess:
            sess.close()
    return result


def close_chrome(pid):
    """优雅关闭浏览器，超时后强制结束"""
    try:
        os.kill(pid, signal.SIGTERM)
        for _ in range(10):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                logger.info(f"  ✅ PID={pid} 浏览器已退出")
                return
            time.sleep(1)
        os.kill(pid, signal.SIGKILL)
        logger.info(f"  ✅ PID={pid} 已强制结束")
    except ProcessLookupError:
        logger.info(f"  ℹ️  PID={pid} 浏览器进程已不存在")
    except Exception as e:
        logger.warning(f"  ⚠️ 关闭 PID={pid} 失败: {e}")


def close_browser(user_dir: str, port: int = 0):
    """像用户点关闭按钮一样关闭浏览器（按 profile）：
    优先通过 CDP 的 Browser.close 让浏览器自己保存会话并退出整棵进程树；
    CDP 不可用时回退到 SIGTERM（优雅）→ 超时 SIGKILL。
    用于 GUI/无头切换前，确保同一 profile 不会被两个实例并发占用
    （并发占用会导致 Chromium 报「Profile error occurred」）。"""
    closed = False
    if port:
        try:
            target = _find_page_target(port)
            if target:
                sess = _CdpSession(target["webSocketDebuggerUrl"])
                try:
                    sess.call("Browser.close", {}, timeout=10)
                    closed = True
                except Exception:
                    pass
                finally:
                    sess.close()
        except Exception:
            pass
    if closed:
        # CDP 关闭成功：等待整棵进程树退出
        for _ in range(20):
            if not get_running_pid(user_dir):
                break
            time.sleep(0.5)
        # 若仍有残留（某些子进程不随 Browser.close 退出），再补杀
        kill_all_for_profile(user_dir)
        logger.info("  🛑 已通过 CDP Browser.close 让浏览器保存并退出")
    else:
        # CDP 不可用（浏览器未就绪）：SIGTERM 优雅关闭整棵进程树
        kill_all_for_profile(user_dir)
        logger.info("  🛑 CDP 不可用，改用信号优雅关闭浏览器")


# ==============================================
# 🖥️ 按需桌面（labwc + wayvnc + websockify noVNC）：默认无头，检测到未登录时临时拉起桌面让用户手动登录
# ==============================================

def _run_desktop(*args):
    """调用桌面启停脚本（desktop.sh），返回 (ok, output)"""
    try:
        ret = subprocess.run([DESKTOP_SCRIPT] + list(args),
                             capture_output=True, text=True, timeout=60)
        return ret.returncode == 0, ret.stdout.strip() or ret.stderr.strip()
    except Exception as e:
        return False, str(e)


def desktop_status() -> bool:
    """桌面（labwc）是否在运行"""
    ok, out = _run_desktop("status")
    return ok and "running" in out


def _build_gui_cmd(user_dir: str, port: int):
    """构造 GUI chromium 启动命令列表（带界面 Wayland，供 labwc 桌面显示）。
    不使用 --start-maximized：窗口以普通大小映射，由 labwc rc.xml 的 windowRule
    按标题【账号名】平铺到各自位置，多账号窗口同时在桌面显示。
    起始页为本地 HTML（title 即【账号名】，立即跳转 rewards），确保窗口映射时
    labwc 就能按标题匹配到平铺规则。"""
    chrome = find_chrome()
    _prep_profile(user_dir)
    # 账号名取自 user 目录后缀 user-<name>
    name = os.path.basename(user_dir).replace("user-", "")
    start_page = write_login_start_page(name)
    cmd = [
        chrome,
        "--no-sandbox",
        f"--user-data-dir={user_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
        "--disable-dev-shm-usage",
        "--ozone-platform=wayland",
        "--window-size=900,700",
        "--accept-lang=zh-CN,zh,en-US,en",
        f"--remote-debugging-port={port}",
        "--remote-allow-origins=*",
        start_page,
    ]
    _ext = _extension_load_arg(user_dir)
    if _ext:
        cmd.insert(-1, _ext)  # 插在起始页之前
    return cmd


def write_login_start_page(name: str) -> str:
    """生成账号登录起始页（本地 HTML）：title=【账号名】 登录，页面自动跳转 rewards。
    返回文件路径；用于让 labwc 窗口映射时即可按标题平铺。"""
    path = f"/tmp/login-{name}.html"
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>【{name}】 登录</title>
<style>body{{font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;background:#f3f6fc;}}
a{{font-size:22px;color:#0067b8;}}</style>
<script>location.replace("https://rewards.bing.com");</script>
</head>
<body><a href="https://rewards.bing.com">正在进入 Microsoft Rewards...</a></body>
</html>"""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception as e:
        logger.warning(f"⚠️ 生成起始页失败: {e}")
    return path


def _gui_wayland_display():
    """返回桌面 compositor 的实际 Wayland socket 名（GUI 浏览器窗口需连接它）。
    labwc 实测固定创建 wayland-0（忽略 WAYLAND_DISPLAY 环境变量），故优先
    探测 XDG_RUNTIME_DIR 下已存在的 wayland-*.sock，失败则回退 wayland-0。"""
    xdg = os.environ.get("XDG_RUNTIME_DIR", "/tmp/runtime-zhuque")
    try:
        for name in sorted(os.listdir(xdg)):
            if name.startswith("wayland-") and name.endswith(".sock") \
                    and os.path.exists(os.path.join(xdg, name)):
                return name[:-5]
    except Exception:
        pass
    return "wayland-0"


def write_gui_cmds(entries):
    """写入待登录账号的 GUI 浏览器启动命令文件到 /tmp/gui-browser-cmds/。
    entries: [(name, user_dir, port), ...]
    只覆盖本次 entries 对应的账号文件，保留目录中其它账号（支持多次调用累积窗口）。
    labwc autostart / desktop.sh launch_windows 会遍历执行目录下每个 .sh。"""
    try:
        os.makedirs(GUI_CMD_DIR, exist_ok=True)
    except Exception as e:
        logger.warning(f"⚠️ 初始化 GUI 命令目录失败: {e}")
        return False
    ok = True
    display = _gui_wayland_display()
    xdg = os.environ.get("XDG_RUNTIME_DIR", "/tmp/runtime-zhuque")
    for name, user_dir, port in entries:
        cmd = _build_gui_cmd(user_dir, port)
        # 转义为 shell 单行命令（labwc autostart / desktop.sh 用 sh 执行）。
        # 显式指定 WAYLAND_DISPLAY/XDG_RUNTIME_DIR：复用桌面时经 docker exec
        # 启动窗口命令会继承面板进程的 wayland-0（正确，与 labwc socket 一致）。
        # 此 chromium 忽略 --lang 参数，必须同时给 LANG/LANGUAGE 环境变量 UI 才是中文。
        line = f"LANG=zh_CN.UTF-8 LANGUAGE=zh_CN:zh WAYLAND_DISPLAY={display} XDG_RUNTIME_DIR={xdg} " + " ".join(shlex.quote(c) for c in cmd)
        path = os.path.join(GUI_CMD_DIR, f"{name}.sh")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(line + "\n")
            logger.info(f"  📝 已写入 GUI 窗口命令: {path}")
        except Exception as e:
            logger.warning(f"⚠️ 写入 {name} 的 GUI 命令失败: {e}")
            ok = False
    return ok


def start_multi_desktop_for_login(entries) -> bool:
    """拉起 noVNC 桌面（labwc+wayvnc+websockify）并让多个待登录账号的 GUI 浏览器窗口同时显示。
    entries: [(name, user_dir, port), ...]（全部为未登录账号）
    桌面已在运行 → 复用（不新开）；否则拉起。
    返回是否成功拉起（GUI 窗口就绪）。"""
    if not DESKTOP_ENABLE:
        logger.warning("⚠️ DESKTOP_ENABLE=0，跳过拉起桌面")
        return False
    if not entries:
        return False
    # 记录待登录账号列表（供桌面提示显示）
    try:
        names = "、".join(n for n, _, _ in entries)
        with open(LUMEN_HOSTNAME_FILE, "w", encoding="utf-8") as f:
            f.write(f"待登录: {names}\n")
    except Exception:
        pass
    if not write_gui_cmds(entries):
        return False
    if desktop_status():
        logger.info("🖥️  桌面已在运行，复用当前桌面并启动 GUI 窗口")
        ok, out = _run_desktop("start-windows")
        if not ok:
            logger.warning(f"⚠️ 补启窗口失败: {out}")
        logger.info(f"  {out}")
    else:
        logger.info(f"🖥️  正在拉起 noVNC 桌面（{len(entries)} 个账号待手动登录）...")
        ok, out = _run_desktop("start")
        if not ok:
            logger.warning(f"⚠️ 桌面启动失败: {out}")
            return False
        logger.info(f"  {out}")
    # 等所有账号 GUI 浏览器就绪（CDP 端口可连）。首次启动 profile 较慢，
    # 超时给足（默认 45 秒），避免误判未就绪而回退无头与 GUI 实例抢同一 profile。
    ready = 0
    for _, _, port in entries:
        deadline = time.time() + GUI_READY_TIMEOUT
        while time.time() < deadline:
            if _find_page_target(port):
                ready += 1
                break
            time.sleep(0.5)
    logger.info(f"🖥️  GUI 浏览器就绪 {ready}/{len(entries)} 个，请打开 {LUMEN_URL} 手动登录（窗口标题带账号名）")
    return True


def stop_desktop():
    """停止 noVNC 桌面（登录完成后调用，回到无头省资源）"""
    if not desktop_status():
        return
    logger.info("🖥️  登录完成，停止桌面...")
    _run_desktop("stop")


def wait_login_done(port: int, expected_email: str, timeout: int = None,
                    user_dir: str = None) -> dict:
    """等待用户通过 GUI 手动登录完成（轮询登录状态直到成功或超时）。
    登录成功 = 已登录 且 页面邮箱与 expected_email 一致（matched 不为 False；
    页面无邮箱时 matched=None 视为完成）。若已登录但邮箱不匹配（登错账号），
    继续等待并提示，不当作登录完成。

    注意：只在开始时导航一次到 dashboard（触发登录页），之后轮询时
    不导航，避免反复导航打断用户正在操作的登录页（会表现为页面不断刷新）。
    返回最终 check_login 结果。"""
    timeout = timeout if timeout is not None else DESKTOP_LOGIN_WAIT
    # 开始时导航一次，让页面进入登录流程（用户开始在登录页操作）
    try:
        target = _find_page_target(port)
        if target:
            sess = _CdpSession(target["webSocketDebuggerUrl"])
            _goto(sess, "https://rewards.bing.com/dashboard")
            sess.close()
    except Exception:
        pass
    if timeout <= 0:
        logger.info(f"⏳ 等待账号 {expected_email} 手动登录（不设超时），请打开 {LUMEN_URL} 完成登录...")
        while True:
            res = check_login(port, expected_email, navigate=False, user_dir=user_dir)
            if res.get("ok") and res.get("matched") is not False:
                logger.info(f"  ✅ {res['reason']}")
                return res
            if res.get("ok") and res.get("matched") is False:
                logger.warning(f"  🔄 {res['reason']} —— 请登出并登录正确账号，继续等待...")
            time.sleep(DESKTOP_LOGIN_POLL)
    logger.info(f"⏳ 等待账号 {expected_email} 手动登录（最长 {timeout} 秒），请打开 {LUMEN_URL} 完成登录...")
    deadline = time.time() + timeout
    last_reason = ""
    while time.time() < deadline:
        res = check_login(port, expected_email, navigate=False, user_dir=user_dir)
        if res.get("ok") and res.get("matched") is not False:
            logger.info(f"  ✅ {res['reason']}")
            return res
        if res.get("ok") and res.get("matched") is False:
            logger.warning(f"  🔄 {res['reason']} —— 请登出并登录正确账号，继续等待...")
        last_reason = res.get("reason", "")
        time.sleep(DESKTOP_LOGIN_POLL)
    logger.warning(f"⚠️ 等待手动登录超时（{last_reason}），继续无头模式执行")
    return {"ok": False, "reason": last_reason}


def _gui_title_watch(name: str, port: int):
    """守护线程：持续把 GUI 浏览器窗口标题标注为「【账号名】 + 网页标题」。
    登录页/页面标题变化时会自动重建前缀，方便桌面多窗口区分账号。"""
    logger.info(f"🏷️  启动账号 {name} 的窗口标题守护（端口 {port}）")
    prefix = f"【{name}】 "
    last_page_id = None
    while True:
        try:
            target = _find_page_target(port)
            if not target:
                time.sleep(2)
                continue
            page_id = target.get("id")
            if page_id != last_page_id:
                last_page_id = page_id
            sess = _CdpSession(target["webSocketDebuggerUrl"])
            try:
                # 读取当前标题并加前缀（避免重复前缀）
                title = sess.evaluate("document.title || location.hostname")
                if isinstance(title, str) and title and not title.startswith(prefix):
                    new_title = prefix + title
                    sess.call("Runtime.evaluate", {
                        "expression": f"document.title = {json.dumps(new_title)};"
                    }, timeout=8)
                    logger.info(f"🏷️  账号 {name} 窗口标题 → {new_title}")
            except Exception:
                pass
            finally:
                sess.close()
        except Exception:
            pass
        time.sleep(3)


def _is_task_running_elsewhere() -> bool:
    """单实例保护：检查是否有另一个「微软积分任务」实例已在运行。
    通过匹配当前脚本的绝对路径对应的 python 进程实现（面板注入的进程名
    因编码显示为 ????，故按命令行中的脚本路径 + 'python' 关键词匹配）。
    返回 True 表示存在其它实例（本实例应退出）。"""
    try:
        me = os.path.abspath(__file__)
        ret = subprocess.run(
            ["pgrep", "-f", me],
            capture_output=True, text=True, timeout=10
        )
        if ret.returncode == 0 and ret.stdout.strip():
            pids = [int(x) for x in ret.stdout.strip().split()]
            # 过滤掉自身进程
            mine = set()
            try:
                mine.add(os.getpid())
                mine.add(os.getppid())
            except Exception:
                pass
            others = [p for p in pids if p not in mine]
            if others:
                # 再确认其它实例是存活（非僵尸）的 python 进程（而非残留的
                # pgrep/shell 匹配）。僵尸进程已被 kill 但未回收，命令行仍在
                # /proc 里，若不排除会误判为重复实例导致任务永远无法启动。
                alive = []
                for p in others:
                    try:
                        stat = open(f"/proc/{p}/stat", "r").read()
                        # 格式: pid (comm) state ...，state 是第三个字段
                        state = stat.split(") ", 1)[1].split()[0] if ") " in stat else "?"
                        if state == "Z":
                            continue
                        with open(f"/proc/{p}/comm", "r") as f:
                            if "python" in (f.read().strip() or "").lower():
                                alive.append(p)
                    except Exception:
                        continue
                if alive:
                    logger.info(f"ℹ️  检测到任务实例已在运行: PIDs={alive}")
                    return True
    except Exception as e:
        logger.warning(f"⚠️ 单实例检查异常（忽略，继续执行）: {e}")
    return False


def main():
    run_seconds = int(get_env("BING_RUN_SECONDS", "900"))

    # 面板停止任务时向进程发送 SIGTERM；若不处理，python 直接退出导致 finally
    # 不执行、浏览器残留。转为 KeyboardInterrupt 走 finally 统一清理。
    global _TERMINATED
    _TERMINATED = False

    def _on_terminate(sig, frame):
        global _TERMINATED
        _TERMINATED = True
        logger.warning(f"⚠️ 收到终止信号 SIGTERM({sig})，正在关闭浏览器...")
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _on_terminate)

    logger.info("⚙️  任务配置:")
    logger.info(f"  BING_RUN_SECONDS = {run_seconds}（面板环境变量）")
    logger.info(f"  CLOSE_AFTER = {CLOSE_AFTER}")
    logger.info(f"  CDP_BASE_PORT = {CDP_BASE_PORT}")
    logger.info(f"  HEADLESS_MODE = {HEADLESS_MODE}  DESKTOP_ENABLE = {DESKTOP_ENABLE}")
    logger.info(f"  搜索参数请查看「脚本猫-微软积分商城签到脚本」的 UserConfig 页面配置")

    # 单实例保护：若已有同脚本的任务实例在运行，直接退出，避免两个任务
    # 并发启动同一批 profile → Chromium 报「Profile error occurred」/互相抢占。
    if _is_task_running_elsewhere():
        logger.warning("⚠️ 检测到已有「微软积分任务」在运行，本实例直接退出（避免多任务抢占浏览器 profile）")
        sys.exit(0)

    accounts = load_accounts()
    logger.info(f"👥 共 {len(accounts)} 个账号")
    for acc in accounts:
        logger.info(f"  - {acc['name']} ({acc['email']})  → 用户目录: {CHROME_USER_DATA_BASE}/user-{acc['name']}")

    # 启动浏览器前先获取热搜词写入文件（供「脚本猫-微软积分商城签到脚本」读取）
    generate_hotboard()

    # 可选随机延迟，避免多个任务同时触发
    if RANDOM_DELAY > 0:
        delay = random.randint(0, RANDOM_DELAY)
        logger.info(f"【随机延迟】等待 {delay} 秒后开始执行...")
        time.sleep(delay)

    # 逐个账号：启动浏览器 → 登录检查
    browsers = []  # (name, user_dir, pid, port, login_result)
    need_login = []  # (name, user_dir, port, email) 未登录、需桌面手动登录的账号
    for i, acc in enumerate(accounts):
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        port = CDP_BASE_PORT + i if CDP_BASE_PORT else 0
        Path(user_dir).mkdir(parents=True, exist_ok=True)

        pid = get_running_pid(user_dir)
        if pid:
            logger.info(f"ℹ️  账号 {name} 的浏览器已在运行（PID={pid}），本次沿用")
        else:
            if HEADLESS_MODE == "gui":
                # GUI 模式：先拉起桌面，再 GUI 启动浏览器（供测试/调试）
                logger.info(f"🖥️  HEADLESS_MODE=gui，使用带界面浏览器（需桌面）")
                if not desktop_status():
                    write_gui_cmds([(name, user_dir, port)])
                    ok, out = _run_desktop("start")
                    if not ok:
                        logger.warning(f"⚠️ 桌面启动失败: {out}")
                        proc = launch_chrome(user_dir, port, headless=True)
                        pid = proc.pid
                    else:
                        logger.info(f"  {out}")
                else:
                    logger.info("🖥️  桌面已在运行，复用当前桌面")
                    write_gui_cmds([(name, user_dir, port)])
                    _run_desktop("start-windows")
                if not pid:
                    # 等 GUI 浏览器就绪（首次启动 profile 较慢，给足超时避免误判）
                    deadline = time.time() + GUI_READY_TIMEOUT
                    while time.time() < deadline:
                        if _find_page_target(port):
                            break
                        time.sleep(0.5)
                    pid = get_running_pid(user_dir) or 0
                    if not pid:
                        logger.warning("⚠️ GUI 浏览器未检测到，改用无头启动兜底")
                        proc = launch_chrome(user_dir, port, headless=True)
                        pid = proc.pid
            else:
                # 默认：无头启动（省资源，CDP 自动化）
                proc = launch_chrome(user_dir, port, headless=True)
                pid = proc.pid
            if pid:
                # 等待该浏览器就绪（最多 30 秒）
                for _ in range(15):
                    if get_running_pid(user_dir):
                        break
                    time.sleep(2)
                logger.info(f"✅ 账号 {name} 浏览器启动成功！PID={pid}")

        # 登录判断：rewards.bing.com + email 比对
        result = {"ok": None, "matched": False, "reason": "CDP 未开启，跳过登录检查", "current_email": None}
        if port:
            logger.info(f"🔐 正在检查账号 {name} ({acc['email']}) 的登录状态...")
            result = check_login(port, acc["email"], user_dir=user_dir)
            if result["ok"]:
                logger.info(f"  ✅ {result['reason']}")
                if result.get("matched") is False:
                    # 已登录但账号不匹配：明显异常，通知用户
                    send("【账号不符】",
                         f"账号 {name} 期望 {acc['email']}\n"
                         f"{result['reason']}\n"
                         f"请登出并登录正确账号后重跑任务")
            else:
                logger.warning(f"  ⚠️ {result['reason']}")
                if HEADLESS_MODE == "auto" and DESKTOP_ENABLE:
                    # 未登录 → 记入 need_login，主循环结束后统一拉起多账号桌面
                    need_login.append((name, user_dir, port, acc["email"]))
                    logger.info(f"🖥️  账号 {name} 未登录，待桌面手动登录（将与其他未登录账号一并显示）")
                else:
                    send("【账号未登录】",
                         f"账号 {name} ({acc['email']})\n"
                         f"{result['reason']}\n"
                         f"已继续执行任务；如需登录请设置 HEADLESS_MODE=auto")
        else:
            logger.warning(f"  ℹ️  CDP 已关闭，跳过账号 {name} 的登录检查")

        # 挂载该账号浏览器的脚本猫日志采集（GM_log → 朱雀任务日志，按用户输出）
        if port and SC_LOG_CAPTURE:
            threading.Thread(target=_sc_watch, args=(name, port), name=f"sc-watch-{name}", daemon=True).start()
            logger.info(f"🐱 已挂载账号 {name} 的脚本猫日志采集（端口 {port}）")

        browsers.append((name, user_dir, pid, port, result))
        # 登记账号 → 浏览器（供任务完成后关闭对应浏览器）
        with _ACCOUNT_LOCK:
            _ACCOUNT_BROWSERS[name] = {"pid": pid, "port": port}

    # —— 多账号桌面：所有未登录账号一次拉起（复用已有桌面），并行等待手动登录 ——
    if need_login:
        if HEADLESS_MODE == "auto" and DESKTOP_ENABLE:
            # 关闭这些账号的无头浏览器（像点关闭按钮一样优雅退出整棵进程树），
            # 释放 CDP 端口与 profile 锁，准备切 GUI 复用同一 profile。
            # 必须确保该 profile 的所有实例全部退出，否则残留子进程与 GUI
            # 实例并发打开同一 profile → Chromium 报「Profile error occurred」。
            for n, d, p, _ in need_login:
                close_browser(d, p)
                time.sleep(2)
            # 记录 GUI 前的 pid 供后续替换
            gui_entries = [(n, d, p) for n, d, p, _ in need_login]
            names_login = "、".join(n for n, _, _, _ in need_login)
            logger.info(f"🖥️  共 {len(need_login)} 个账号未登录，拉起多账号桌面等待手动登录: {names_login}")
            gui_ok = start_multi_desktop_for_login(gui_entries)
            if gui_ok:
                # 每个账号窗口启动标题守护线程（窗口标题标注账号名）
                for n, _, p, _ in need_login:
                    threading.Thread(target=_gui_title_watch, args=(n, p),
                                     name=f"title-{n}", daemon=True).start()
                # 并行等待所有账号登录。每个账号登录成功后：
                #   除非 HEADLESS_MODE=gui（保留桌面窗口），否则立即关闭该账号的
                #   GUI 窗口并转无头后台运行；桌面继续保留给其它未登录账号。
                login_results = {}
                def _wait_one(n, d, p, em):
                    try:
                        lr = wait_login_done(p, em, user_dir=d)
                        if lr.get("ok") and HEADLESS_MODE != "gui":
                            # 登录成功 → 立即关闭该账号 GUI 窗口，转无头后台运行
                            logger.info(f"🖥️  账号 {n} 已登录，关闭 GUI 窗口并转无头后台运行")
                            close_browser(d, p)
                            time.sleep(2)
                            proc = launch_chrome(d, p, headless=True)
                            pid = proc.pid
                            for _ in range(15):
                                if get_running_pid(d):
                                    break
                                time.sleep(2)
                            lr["pid"] = pid
                            # 更新该账号在 browsers / _ACCOUNT_BROWSERS 中的信息
                            for bi in range(len(browsers)):
                                if browsers[bi][0] == n:
                                    browsers[bi] = (n, d, pid, p, lr)
                                    break
                            with _ACCOUNT_LOCK:
                                _ACCOUNT_BROWSERS[n] = {"pid": pid, "port": p}
                        else:
                            lr["pid"] = get_running_pid(d)
                        login_results[n] = lr
                    except Exception as e:
                        login_results[n] = {"ok": False, "reason": f"等待异常: {e}"}
                threads = []
                for n, d, p, em in need_login:
                    t = threading.Thread(target=_wait_one, args=(n, d, p, em), name=f"wait-{n}")
                    t.start()
                    threads.append(t)
                for t in threads:
                    t.join()
                # 所有账号等待结束：停止桌面（仅清理 GUI 浏览器，不影响已转无头的后台浏览器）
                stop_desktop()
                # 登录完成后回到无头模式继续任务（已转无头的账号不再重复启动）
                for idx, (n, d, p, em) in enumerate(need_login):
                    lr = login_results.get(n, {"ok": False, "reason": "未知"})
                    pid = lr.get("pid")
                    if lr.get("ok"):
                        if pid:
                            logger.info(f"✅ 账号 {n} 已登录，已在后台无头模式继续任务")
                        else:
                            logger.info(f"✅ 账号 {n} 已登录，自动回到无头模式继续任务")
                    else:
                        logger.warning(f"  ⚠️ 账号 {n} 登录未完成（{lr.get('reason')}），继续无头执行")
                        lr["reason"] = "等待手动登录超时/未完成，继续无头执行"
                    if not pid:
                        # 尚未有无头实例（未登录，或登录后未切换）→ 启动无头
                        proc = launch_chrome(d, p, headless=True)
                        pid = proc.pid
                        for _ in range(15):
                            if get_running_pid(d):
                                break
                            time.sleep(2)
                        # 更新 browsers 与 _ACCOUNT_BROWSERS 中该账号的 pid/result
                        for bi in range(len(browsers)):
                            if browsers[bi][0] == n:
                                browsers[bi] = (n, d, pid, p, lr)
                                break
                        with _ACCOUNT_LOCK:
                            _ACCOUNT_BROWSERS[n] = {"pid": pid, "port": p}
                    # 通知该账号登录结果
                    if lr.get("ok"):
                        lr_reason = lr.get("reason", "")
                        send("【登录成功】", f"账号 {n} ({em}) 已登录\n{lr_reason}\n已回到无头模式继续任务")
                    else:
                        send("【账号未登录】", f"账号 {n} ({em})\n未能在桌面完成手动登录，已继续无头执行任务")
            else:
                for n, d, _, em in need_login:
                    send("【账号未登录】",
                         f"账号 {n} ({em})\n{result.get('reason', '登录检查失败')}\n（桌面启动失败，无法手动登录）")
        else:
            # 未登录但不允许/不启用桌面 → 通知（已在循环内发送，这里兜底）
            pass

    # 保存状态，便于查错/复用
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "browsers": [
                    {"name": n, "user_dir": d, "pid": p, "port": pt,
                     "logged_in": r.get("ok"), "login_reason": r.get("reason")}
                    for n, d, p, pt, r in browsers
                ],
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"保存状态文件失败: {e}")

    # 通知：启动结果 + 登录状态汇总
    names = ", ".join(n for n, _, _, _, _ in browsers)
    logged = [f"{n}（{r['reason']}）" for n, _, _, _, r in browsers if r.get("ok")]
    not_logged = [f"{n}（{r['reason']}）" for n, _, _, _, r in browsers if not r.get("ok")]
    summary = f"Chromium 已启动 {len(browsers)} 个账号: {names}\n"
    if logged:
        summary += f"✅ 已登录: {'、'.join(logged)}\n"
    if not_logged:
        summary += f"ℹ️ 浏览器会话未登录（脚本依赖脚本猫 Cookie 运行，不影响执行）: {'、'.join(not_logged)}\n"
    summary += "「脚本猫-微软积分商城签到脚本」正在按 UserConfig 配置自动执行签到/搜索/点击任务..."
    send("【浏览器启动】", summary)

    try:
        # 保持运行，等待「脚本猫-微软积分商城签到脚本」完成（心跳每 1 小时汇报一次；全部账号完成后提前退出）
        HEARTBEAT = 3600
        if run_seconds <= 0:
            logger.info("⏳ 常驻模式，等待「脚本猫-微软积分商城签到脚本」执行（面板停止任务时自动退出）...")
            while not _ALL_DONE.wait(HEARTBEAT):
                logger.info("  💤 浏览器运行中，「脚本猫-微软积分商城签到脚本」持续执行...")
        else:
            logger.info(f"⏳ 保持浏览器运行 {run_seconds} 秒，等待「脚本猫-微软积分商城签到脚本」完成任务...")
            elapsed = 0
            while elapsed < run_seconds:
                step = min(HEARTBEAT, run_seconds - elapsed)
                if _ALL_DONE.wait(step):
                    logger.info("  🎉 全部账号任务已完成，提前结束")
                    break
                elapsed += step
                logger.info(f"  ⏱️  已运行 {elapsed}/{run_seconds} 秒")

    except KeyboardInterrupt:
        logger.warning("⚠️ 收到中断信号，准备关闭浏览器...")
    except Exception as e:
        logger.error(f"❌ 任务出错: {e}", exc_info=True)
    finally:
        if CLOSE_AFTER or _TERMINATED:
            logger.info("🚪 任务结束，正在关闭全部浏览器...")
            for name, user_dir, pid, port, result in browsers:
                close_browser(user_dir, port)
        # 任务结束，确保桌面（labwc/wayvnc/websockify）被拆除，回到无头默认态
        try:
            stop_desktop()
        except Exception:
            pass
        if os.path.isfile(STATE_FILE):
            try:
                os.remove(STATE_FILE)
            except Exception:
                pass
        logger.info("🎉 任务结束")
        send("【浏览器任务】", f"任务结束，{len(browsers)} 个账号浏览器已处理")


if __name__ == "__main__":
    # 面板停止任务时发 SIGTERM：转成 KeyboardInterrupt 触发 finally 清理（关浏览器+拆桌面），
    # 停止后立即恢复脚本启动前的状态；SIGKILL/崩溃则由容器看门狗（gui-watchdog.sh）兜底。
    signal.signal(signal.SIGTERM, lambda sig, frm: (_ for _ in ()).throw(KeyboardInterrupt))
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        logger.error(f"❌ 未捕获异常: {e}", exc_info=True)
    finally:
        # 兜底：无论任务正常/异常/SIGTERM 退出，都清理所有残留 profile 浏览器，
        # 避免面板停止任务后 chromium 进程残留
        logger.info("🧹 兜底清理残留浏览器进程...")
        for d in glob.glob(os.path.join(CHROME_USER_DATA_BASE, "user-*")):
            try:
                if get_running_pid(d):
                    close_browser(d, 0)
            except Exception:
                pass
        # 确保桌面（labwc/wayvnc/websockify）也被拆除，避免显示服务残留
        try:
            stop_desktop()
        except Exception:
            pass
        if os.path.isfile(STATE_FILE):
            try:
                os.remove(STATE_FILE)
            except Exception:
                pass
        logger.info("🎉 进程已清理完毕")