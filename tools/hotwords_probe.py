#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""搜索词预演：抓热榜 → 直采 + AI → 打印每个账号会拿到的**完整**词表。
**不启动浏览器、不写入容器目录**，纯本地看效果。

仓库里和朱雀面板里都能跑：面板里没有 zy.py，脚本会按文件名加载同目录的
「启动浏览器_朱雀.py」（词表逻辑只有那一份）；不带参数时直接用面板配好的
AI_CONFIG 和 BING_ACCOUNTS，所以面板「调试」里直接执行就能看到当天真实的词表。

AI 配置的读法与 zy.py / 面板完全一致（同一个 AI_CONFIG），命令行只是多给了
「从文件读」和「只给 key」两个入口，免得 Windows 下 JSON 引号被吃掉：

    python tools/hotwords_probe.py                          # 自动找配置，生成完整词表
    python tools/hotwords_probe.py --ai-key sk-xxx          # 只给 key，其余走默认
    python tools/hotwords_probe.py --compare                # 比 chat 与 flash（默认就这两个）
    python tools/hotwords_probe.py --model deepseek-flash   # 只换这一轮模型
    python tools/hotwords_probe.py --accounts long,marvin   # 按真实账号名分发
    python tools/hotwords_probe.py --no-ai                  # 只看热榜直采
    python tools/hotwords_probe.py --ratio 0.3              # 临时改直采比例
    python tools/hotwords_probe.py --save tmp/words.json    # 存一份 JSON 便于对比

配置查找顺序（找到即用，和 zy.py 解析的是同一个 AI_CONFIG）：
    1. --ai-key / --ai-config '<json>'   命令行临时覆盖
    2. --ai-config-file <path>           指定文件
    3. tools/ai-config.json              本机常用位置（已在 .gitignore 里，不会进仓库）
    4. ~/.wrjf/ai-config.json
    5. 环境变量 AI_CONFIG                面板 / 容器用的那套

v1.0.16 起头部多打一块「AI_CONFIG 来源 + 每个配置项的生效值和读取来源」
（enable / temperature / timeout / words_per_account / max_tokens / feed_n /
direct_ratio / direct_len），专门用来验证环境变量有没有被读到、读到的是哪份。

文件内容与面板一致，最少只要一个 key：
    {"api_key":"sk-xxx","base_url":"https://api.deepseek.com","model":"deepseek-chat",
     "temperature":0.95,"timeout":60,"words_per_account":60,"direct_ratio":0.2}
"""
import argparse
import json
import os
import random
import re
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 预演脚本自己的版本：和 zy.py 独立发版，头部会打印，方便确认面板里的文件换没换
PROBE_VERSION = "1.0.19"

# 默认对比这两个：--compare 不带值就用它。
# chat 是"改写 + 排版"型，出词快、便宜；flash 会先思考，能不能出词看服务商让不让关思考。
COMPARE_DEFAULT = "deepseek-chat,deepseek-flash"

# 热榜接口有频率限制（连续跑几次就 429），词池缓存到临时目录，调比例时不用重复抓
CACHE = Path(tempfile.gettempdir()) / "wrjf-hotwords-pool.json"

# 本机配置文件位置（与容器里的环境变量内容一致，只是换成文件好管理）
CONF_FILES = [
    Path(__file__).resolve().parent / "ai-config.json",
    Path.home() / ".wrjf" / "ai-config.json",
]


def parse_args():
    ap = argparse.ArgumentParser(
        description="搜索词预演（不启动浏览器，生成完整词表）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="例：python tools/hotwords_probe.py --ai-key sk-xxx --accounts long,marvin",
    )
    ap.add_argument("--accounts", default="",
                    help="账号名，逗号分隔；默认取 BING_ACCOUNTS，没配则用占位账号")
    ap.add_argument("--per", type=int, default=0, help="每账号词数，默认取 AI_WORDS_PER_ACCOUNT（60）")
    ap.add_argument("--ratio", type=float, default=None,
                    help="直采比例 0~0.7，默认取 HOTWORD_DIRECT_RATIO（0.2）")
    ap.add_argument("--no-ai", action="store_true", help="不调 AI，只看热榜直采/兜底")
    ap.add_argument("--ai-key", default="", help="只给密钥，其余参数用默认（推荐，免转义）")
    ap.add_argument("--model", default="", help="临时换模型（不改面板配置），如 deepseek-flash")
    ap.add_argument("--compare", nargs="?", const=COMPARE_DEFAULT, default="", metavar="M1,M2",
                    help=f"对比模型；不带值时就是 {COMPARE_DEFAULT}（同一批热榜、同一随机种子各跑一遍）")
    ap.add_argument("--ai-config", default="", help="整包覆盖 AI_CONFIG，如 '{\"api_key\":\"sk-xxx\"}'")
    ap.add_argument("--ai-config-file", default="", help="从 JSON 文件读 AI 配置")
    ap.add_argument("--save", default="", help="把结果另存为 JSON")
    ap.add_argument("--show", type=int, default=0, help="独立词最多显示几条（0=全部，默认全部）")
    ap.add_argument("--max-chains", type=int, default=0, help="每账号最多展示几组链（0=全部）")
    ap.add_argument("--seed", type=int, default=-1, help="随机种子（复现同一次结果）")
    ap.add_argument("--cache", type=int, default=30,
                    help="复用多少分钟内抓过的词池（默认 30；0=每次都重抓）")
    ap.add_argument("--refresh", action="store_true", help="强制重新抓热榜（忽略缓存）")
    ap.add_argument("--diag", action="store_true", help="只做连通性诊断（热榜接口 / AI），不生成词")
    ap.add_argument("-v", "--verbose", action="store_true", help="连 zy.py 的内部日志一起打印")
    return ap.parse_args()


def line(ch="─", n=56):
    print(ch * n)


def die(msg, code=3):
    print(f"\n❌ {msg}")
    sys.exit(code)


def mask_key(k):
    """密钥脱敏：只留头尾，够确认「配的是哪把」，又不至于贴到截图里泄露。"""
    k = str(k or "").strip()
    if not k:
        return "（空）"
    if len(k) <= 12:
        return k[:3] + "***"
    return f"{k[:6]}…{k[-4:]}"


def has_ai_key(zy):
    """配没配 AI：platforms 写法把 key 分散在各平台块里，顶层 AI_API_KEY 是空的，
    所以要整条链上看有没有任何一把 key。"""
    if (getattr(zy, "AI_API_KEY", "") or "").strip():
        return True
    try:
        return any((p.get("api_key") or "").strip() for p in zy._ai_providers())
    except Exception:
        return False


def first_key(zy):
    """链上第一把非空 key（用来脱敏显示）。"""
    try:
        for p in zy._ai_providers():
            if (p.get("api_key") or "").strip():
                return p["api_key"]
    except Exception:
        pass
    return zy.AI_API_KEY


def use_only_model(zy, model, base_url=None, api_key=None):
    """把这一轮的模型链收成一条（不动 AI_CONFIG / 面板配置）。
    如果这个名字本来就在配置的链里，沿用它的 base_url / api_key（跨平台也不会打错地址）。
    老引擎没有 AI_PROVIDERS，退回只改 AI_MODEL——那版请求用的就是它。

    查找必须基于**原始链**（AI_PROVIDERS）：compare 跑第二个模型时，override 里
    还挂着上一个模型截断后的链，在里面搜不到下一轮的模型，key 会漏成空——
    platforms 写法顶层又没 key，于是被误判「未配置 AI key」整条跳过。"""
    provs = getattr(zy, "AI_PROVIDERS", None)
    if not provs and hasattr(zy, "_ai_providers"):
        try:
            provs = zy._ai_providers()
        except Exception:
            provs = []
    if provs and (not base_url or not api_key):
        for p in provs:
            if p["model"] == model:
                base_url = base_url or p["base_url"]
                api_key = api_key or p["api_key"]
                break
    zy.AI_MODEL = model
    if hasattr(zy, "AI_PROVIDERS_OVERRIDE"):
        zy.AI_PROVIDERS_OVERRIDE = [{
            "model": model,
            "base_url": (base_url or zy.AI_BASE_URL).rstrip("/"),
            "api_key": api_key or zy.AI_API_KEY,
        }]


def _source_of(zy, conf, conf_key, env_name):
    """复刻 zy._ai_get 的取值优先级（AI_CONFIG > 单项环境变量 > 默认），
    只用来标注「生效值是从哪读的」，判断逻辑以 zy.py 里那份为准。
    查 AI_CONFIG 里的键也要按归一后的键再查一次，和引擎的读法保持一致。
    旧引擎可能没有 _ai_norm_key，兜底一个等价的简版归一。"""
    norm = getattr(zy, "_ai_norm_key", None)
    if norm is None:
        norm = lambda k: str(k).strip().lower().replace("_", "").replace("-", "")
    v = conf.get(conf_key)
    if v is None:
        v = conf.get(norm(conf_key))
    if v is not None and str(v).strip() != "":
        return f"AI_CONFIG.{conf_key}"
    if (os.getenv(env_name) or "").strip():
        return env_name
    return "内置默认"


def env_report(zy, src, ratio_note=""):
    """把每个配置项的「生效值 + 从哪读的」整块摆出来，专门回答
    「环境变量到底读没读到」「AI_CONFIG 是不是面板那份」这类问题。"""
    conf = getattr(zy, "_AI_CONF", {})
    items = [
        ("enable(出词开关)", zy.AI_HOTWORDS_ENABLE,
         _source_of(zy, conf, "enable", "AI_HOTWORDS_ENABLE")),
        ("temperature", zy.AI_TEMPERATURE,
         _source_of(zy, conf, "temperature", "AI_TEMPERATURE")),
        ("timeout", f"{getattr(zy, 'AI_TIMEOUT', '?')}s",
         _source_of(zy, conf, "timeout", "AI_TIMEOUT")),
        ("words_per_account", zy.AI_WORDS_PER_ACCOUNT,
         _source_of(zy, conf, "words_per_account", "AI_WORDS_PER_ACCOUNT")),
        ("max_tokens", getattr(zy, "AI_MAX_TOKENS", "?"),
         _source_of(zy, conf, "max_tokens", "AI_MAX_TOKENS")),
        ("feed_n", getattr(zy, "AI_FEED_N", "?（旧引擎）"),
         _source_of(zy, conf, "feed_n", "AI_FEED_N")),
        ("direct_ratio", zy.HOTWORD_DIRECT_RATIO,
         _source_of(zy, conf, "direct_ratio", "HOTWORD_DIRECT_RATIO") + ratio_note),
        ("direct_len", f"{zy.HOTWORD_DIRECT_MINLEN}~{zy.HOTWORD_DIRECT_MAXLEN}字",
         "环境变量" if (os.getenv("HOTWORD_DIRECT_MINLEN") or
                        os.getenv("HOTWORD_DIRECT_MAXLEN")) else "内置默认"),
        ("DS_SEARCH", getattr(zy, "DS_SEARCH", "?"),
         "环境变量" if os.getenv("DS_SEARCH") else "内置默认 auto（有官方 key 就用）"),
        ("DS_SEARCH 窗口", f"{getattr(zy, 'DS_SEARCH_DAYS', '?')} 天",
         "环境变量 DS_SEARCH_DAYS" if os.getenv("DS_SEARCH_DAYS") else "内置默认"),
    ]
    print(f" AI_CONFIG 来源：{src or '未配置'}"
          + ("（本次整体配置就是这个来源）" if src == "环境变量 AI_CONFIG" else ""))
    if os.getenv("AI_CONFIG") and src and src != "环境变量 AI_CONFIG":
        print(f"        ⚠️ 环境变量 AI_CONFIG 也存在，但本次被更高优先级的 {src} 盖住了")
    print(f"        单项环境变量：AI_API_KEY={'设了' if os.getenv('AI_API_KEY') else '未设'}"
          f"  BING_ACCOUNTS={'设了' if os.getenv('BING_ACCOUNTS') else '未设'}")
    for name, val, from_ in items:
        print(f"        {_pad(name, 18)} = {val}   ← {from_}")


def chain_desc(zy):
    """把配置好的一条或多条模型压成一行，方便一眼确认配对了。
    有平台名显示「平台名·模型名」；没配名字时跨平台带域名区分。"""
    def lbl(p):
        return f"{p['name']}·{p['model']}" if p.get("name") else p["model"]
    try:
        provs = zy._ai_providers() if hasattr(zy, "_ai_providers") else []
    except Exception:
        provs = []
    if not provs:
        return f"{zy.AI_MODEL} @ {zy.AI_BASE_URL}"
    hosts = {p["base_url"] for p in provs}
    if len(hosts) == 1:
        return " → ".join(lbl(p) for p in provs) + f" @ {provs[0]['base_url']}"
    if all(p.get("name") for p in provs):
        return " → ".join(lbl(p) for p in provs)
    return " → ".join(f"{lbl(p)}@{p['base_url'].split('://')[-1].split('/')[0]}"
                      for p in provs)


def resolve_conf(a):
    """理清配置从哪来，统一落成 AI_CONFIG 环境变量 —— 后面 zy.py 用它自己那套解析，
    所以这里不需要重复实现字段别名/默认值。返回 (来源说明, JSON 文本)。"""
    if a.ai_config:
        return "--ai-config 参数", a.ai_config

    if a.ai_key:
        # 只给 key 时，把已有的整包配置当底（文件/环境变量里的 base_url/model 等仍生效）
        base = {}
        for raw in (read_conf_file(CONF_FILES[0]), read_conf_file(CONF_FILES[1]),
                    (os.getenv("AI_CONFIG") or "").strip()):
            if raw:
                try:
                    base = json.loads(raw)
                    if isinstance(base, dict):
                        break
                    base = {}
                except Exception:
                    base = {}
        base["api_key"] = a.ai_key
        return "--ai-key 参数", json.dumps(base, ensure_ascii=False)

    if a.ai_config_file:
        p = Path(a.ai_config_file).expanduser()
        raw = read_conf_file(p)
        if raw is None:
            die(f"配置文件不存在或读不了：{p}")
        return str(p), raw

    for p in CONF_FILES:
        raw = read_conf_file(p)
        if raw:
            return str(p), raw

    raw = (os.getenv("AI_CONFIG") or "").strip()
    if raw:
        return "环境变量 AI_CONFIG", raw
    return "", ""


def read_conf_file(p):
    try:
        if p.exists():
            return p.read_text(encoding="utf-8-sig").strip()
    except Exception:
        pass
    return None


def load_zy():
    """拿到同目录那份 zy 逻辑，两个环境都能跑：
    - 仓库里：文件名就是 zy.py，普通 import 即可；
    - 朱雀面板里：同一份文件改名叫「启动浏览器_朱雀.py」，调试时还会被复制成
      `.__debug_<uuid>.py`，目录里根本没有 zy.py —— 按文件名加载，保证预演和面板
      跑的是同一套词表逻辑（不是复制一份代码出来）。
    """
    here = Path(__file__).resolve().parent
    try:
        import zy
        return zy, "zy.py"
    except ModuleNotFoundError as e:
        if e.name != "zy":        # zy.py 找到了、但它自己的依赖缺了，照实报错
            raise

    import importlib.util
    for name in ("启动浏览器_朱雀.py", "zy.py"):
        p = here / name
        if not p.exists():
            continue
        spec = importlib.util.spec_from_file_location("zy", p)
        if not spec or not spec.loader:
            continue
        mod = importlib.util.module_from_spec(spec)
        sys.modules["zy"] = mod
        spec.loader.exec_module(mod)
        return mod, name

    die(f"同目录下没找到 zy.py 或 启动浏览器_朱雀.py（当前目录：{here}）。\n"
        "   预演脚本复用面板那份逻辑，请把它和面板脚本放同一目录再跑。")


def diagnose(zy):
    """池子空了才最需要它：逐个热榜源看状态码——到底是 DNS、代理、证书，还是 429。
    只连端口 / 读状态码，不调用 AI（不花 token）。"""
    from urllib.parse import urlparse

    print("\n🔍 连通性诊断（按优先级逐个源）")

    prox = {k: os.getenv(k) for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
                                      "no_proxy", "NO_PROXY") if os.getenv(k)}
    print(f"  代理   {prox if prox else '未设置'}")

    codes, alive = {}, []
    for i, src in enumerate(zy.HOTBOARD_SOURCES, 1):
        # DeepSeek 搜索是特殊源（POST + Bearer + 按日期配额挑），没配官方 key 时
        # 主流程会静默跳过；这里说清原因，免得看到「8 个源」却只有 7 个有结果。
        if src.get("adapter") == "ds_search":
            _ready, _why = zy._ds_search_ready()
            if not _ready:
                print(f"  {i}. {src['name']:<12} 跳过（{_why}）")
                continue
        # 直接复用抓取函数：它会自己处理 GET/POST、body、Referer，
        # 也就能把掘金（POST 分类流）和别的源放在同一张表里测
        if src.get("single"):
            tasks = [(src["single"], (src.get("tasks") or [""])[0])]
        elif src.get("platforms"):
            pname = next(iter(src["platforms"]))
            tasks = [(pname, src["platforms"][pname])]
        else:
            print(f"  {i}. {src['name']:<12} 跳过（没有平台映射）")
            continue
        label = f"{i}. {src['name']}"
        try:
            url = src["tpl"].replace("{p}", tasks[0][1])
            host = urlparse(url).hostname
            try:
                socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
            except Exception as e:
                print(f"  {label:<14} DNS ✗ {type(e).__name__}: {e}")
                continue
            t0 = time.time()
            got, errs, skipped = zy._grab_source(src, tasks, time.time() + 20)
            words = [w for v in got.values() for w in v]
            if words:
                print(f"  {label:<14} OK   {time.time() - t0:>4.1f}s"
                      f"  解析出 {len(words):>3} 条  [{tasks[0][0]}]")
                alive.append(src["name"])
            else:
                brief = zy._err_brief(errs, skipped)
                print(f"  {label:<14} ✗    {time.time() - t0:>4.1f}s  {brief}")
                for k, v in errs.items():
                    if k.startswith("HTTP "):
                        codes[int(k[5:])] = codes.get(int(k[5:]), 0) + v
        except Exception as e:
            print(f"  {label:<14} ✗ {type(e).__name__}: {e}")

    if has_ai_key(zy):
        try:
            base = next((p["base_url"] for p in zy._ai_providers()
                         if (p.get("api_key") or "").strip()), zy.AI_BASE_URL)
            u = urlparse(base)
            port = u.port or (443 if u.scheme == "https" else 80)
            s = socket.create_connection((u.hostname, port), timeout=5)
            s.close()
            print(f"  AI     {u.hostname}:{port} 可连（{zy.AI_MODEL}）")
        except Exception as e:
            print(f"  AI     ✗ {type(e).__name__}: {e}")
    else:
        print("  AI     未配置密钥，跳过")

    if alive:
        print(f"\n  可用源：{'、'.join(alive)} —— 抓取时会自动用它们，不用你指定。")
    else:
        print("\n  所有源都没解析出词。")
    if 429 in codes:
        print("  429 = 该源按出口 IP 计数。uapis / 60s 各自独立计数，"
              "一个限流不影响另一个；多个都 429 时等十几分钟，或临时换出口。")
    if codes.get(403):
        print("  403 多半是云厂商 WAF/地区限制，换出口或加代理再试。")
    print("  想接自己的接口：环境变量 HOTBOARD_APIS='https://你的/api?type={p}'"
          "（; 分隔多个，自动排到最后兜底）")


def load_pool(minutes, refresh, zy):
    """抓词池，带分钟级缓存：调比例/账号时不用重复打接口（热榜接口会 429 限流）。"""
    if minutes > 0 and not refresh and CACHE.exists():
        try:
            d = json.loads(CACHE.read_text(encoding="utf-8"))
            age = (time.time() * 1000 - float(d.get("at", 0))) / 60000
            if 0 <= age <= minutes and d.get("pool"):
                print(f"（复用 {age:.0f} 分钟前抓的词池；加 --refresh 可强制重抓）")
                return list(d["pool"]), list(d.get("clean") or [])
        except Exception:
            pass
    pool, clean = zy._fetch_hot_pool()
    if pool:
        try:
            CACHE.write_text(json.dumps({"at": int(time.time() * 1000),
                                         "pool": pool, "clean": clean}, ensure_ascii=False),
                             encoding="utf-8")
        except Exception:
            pass
    return pool, clean


def account_names(a):
    """账号名默认跟着面板的 BING_ACCOUNTS 走 —— 预演看到的就是真跑时的分发结果。"""
    if a.accounts:
        return [s.strip() for s in a.accounts.split(",") if s.strip()], "--accounts 参数"
    raw = (os.getenv("BING_ACCOUNTS") or "").strip()
    if raw:
        try:
            data = json.loads(raw)
            names = [str(x.get("name") or "").strip() for x in data if isinstance(x, dict)]
            names = [n for n in names if n]
            if names:
                return names, "BING_ACCOUNTS"
        except Exception:
            print("（BING_ACCOUNTS 不是合法 JSON，改用占位账号）")
    return ["probe1", "probe2"], "占位"


def _disp_w(s):
    """显示宽度：中文/全角算 2 格，用来对齐带汉字的表头（不然列会歪）。"""
    return sum(2 if ord(c) > 127 else 1 for c in str(s))


def _pad(s, w, right=False):
    gap = " " * max(0, w - _disp_w(s))
    return gap + str(s) if right else str(s) + gap


def _word_stats(words):
    """词表体检：字数分布是判断「像不像人搜」最直接的坐标——prompt 规则 2 给的
    目标是 40% 短 / 45% 中 / 15% 长，这里就按同一把尺子量。"""
    n = len(words)
    if not n:
        return {"n": 0, "short": 0, "mid": 0, "long": 0, "eng": 0, "dup": 0, "avg": 0.0}
    return {
        "n": n,
        "short": sum(1 for w in words if len(w) <= 6),
        "mid": sum(1 for w in words if 7 <= len(w) <= 12),
        "long": sum(1 for w in words if len(w) >= 13),
        "eng": sum(1 for w in words if re.search(r"[A-Za-z0-9]", w)),
        "dup": n - len(set(words)),
        "avg": sum(len(w) for w in words) / n,
    }


def compare_models(a, zy, pool, clean, cand, names, per, n_direct, seed):
    """同一批热榜、同一个随机种子，把几个模型各跑一遍，词表并排摆出来。

    直采那部分是确定性筛选，对每个模型完全一样；差异只在 AI 生成的那几十条。
    所以这里固定直采的选择（同一个 seed），谁好谁坏只由 AI 决定，别被随机数带偏。
    """
    models = [s.strip() for s in a.compare.split(",") if s.strip()]
    if len(models) < 2:
        die(f"--compare 至少要两个模型，逗号分隔；不带值默认就是 {COMPARE_DEFAULT}")
    acc = names[0]

    # 推理模型一次思考可能三四十秒，撞上限还要按 8192 再来一次：
    # 沿用 60s 的 AI_TIMEOUT 会半路超时，白等。只在这一轮放宽，不改面板配置。
    old_timeout = getattr(zy, "AI_TIMEOUT", 60)
    zy.AI_TIMEOUT = max(old_timeout, 180)

    print()
    line("═")
    print(f" 🧪 模型对比 · {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" 同一批热榜 {len(pool)} 条 · 同一随机种子 {seed} · 只看第一个账号 {acc} 的 {per} 条")
    print(f" 直采 {n_direct} 条对每个模型完全相同，差异全在 AI 那 {per - n_direct} 条")
    print(f" 单次最多等 {zy.AI_TIMEOUT}s（推理模型会慢，别以为是卡死）")
    line("═")

    try:
        return _compare_run(a, zy, pool, clean, models, acc, per, seed)
    finally:
        zy.AI_TIMEOUT = old_timeout      # 恢复，别把 180s 带到下一轮


def _compare_run(a, zy, pool, clean, models, acc, per, seed):

    rows = []
    for m in models:
        use_only_model(zy, m)
        random.seed(seed)          # 每个模型都从同一个随机状态起步
        t0 = time.time()
        mapping, meta = zy._build_word_mapping([acc], per, pool=pool,
                                               clean_pool=clean, use_ai=True)
        dt = time.time() - t0
        words = list(mapping[acc]["words"])
        chains = [c for c in mapping[acc]["chains"] if len(c) >= 2]
        rows.append({"model": m, "meta": meta, "usage": meta.get("usage") or {},
                     "secs": dt, "words": words, "chains": chains,
                     "st": _word_stats(words)})

    # 逐模型打印：先给结论行（条数/链/token/耗时），再给词表本身
    for r in rows:
        st, u, meta = r["st"], r["usage"], r["meta"]
        print()
        line()
        print(f" {r['model']}   {st['n']}/{per} 条 · {len(r['chains'])} 组链 · "
              f"{r['secs']:.1f}s · 入 {u.get('prompt_tokens', '?')} "
              f"出 {u.get('completion_tokens', '?')} token"
              + (f" · 挡掉 {meta['ai_dropped']} 条负面"
                 if meta.get("ai_dropped") else ""))
        line()
        if meta.get("error"):
            print(f" ⚠️  {meta['error']}")
            d = meta.get("ai_diag") or {}
            if d.get("think_len") and not d.get("content_len"):
                print(f"     ↩ {d['think_len']} 字全在思考里（{d.get('think_head', '')[:80]}…）")
        chained = {w for c in r["chains"] for w in c}
        solo = [w for w in r["words"] if w not in chained]
        for i, c in enumerate(r["chains"], 1):
            print(f" 🧵 {i:>2}. " + " → ".join(c))
        if solo:
            print(" 🎲 独立：" + " · ".join(solo))

    # 汇总：字数分布对齐 prompt 规则 2 的目标（40/45/15），偏差越小越像人搜
    def pct(v, n):
        return (v * 100 // n) if n else 0

    print()
    line("═")
    print(" " + "".join(_pad(h, w, h != "模型") for h, w in
                       [("模型", 20), ("条数", 6), ("AI产出", 8), ("链", 6), ("耗时", 8),
                        ("2-6字", 8), ("7-12字", 8), ("13+", 6), ("含英文", 8), ("重复", 6)]))
    line()
    best, best_dev = "", 1e9
    for r in rows:
        st, meta = r["st"], r["meta"]
        n = st["n"] or 1
        dev = (abs(pct(st["short"], n) - 40) + abs(pct(st["mid"], n) - 45)
               + abs(pct(st["long"], n) - 15))
        # 只有真正让 AI 出了词的才参与「最接近目标」评比：
        # AI 0 条时剩的全是热搜兜底词，分布再好看也不是模型写的
        if not meta.get("error") and meta.get("ai_words") and dev < best_dev:
            best, best_dev = r["model"], dev
        flag = "" if not meta.get("error") else " ⚠"
        print(" " + _pad(r["model"] + flag, 20) + _pad(st["n"], 6, True)
              + _pad(meta.get("ai_words", 0), 8, True) + _pad(len(r["chains"]), 6, True)
              + _pad(f"{r['secs']:.1f}s", 8, True) + _pad(f"{pct(st['short'], n)}%", 8, True)
              + _pad(f"{pct(st['mid'], n)}%", 8, True) + _pad(f"{pct(st['long'], n)}%", 6, True)
              + _pad(st["eng"], 8, True) + _pad(st["dup"], 6, True))
    line()
    print(" 目标分布（prompt 规则 2）：2-6 字 40% · 7-12 字 45% · 13-18 字 15%")
    if best:
        print(f" 分布最接近目标的：{best}（偏差 {best_dev} 个百分点）")
    if len(rows) == 2:
        a1, b1 = set(rows[0]["words"]), set(rows[1]["words"])
        print(f" 两个模型重合 {len(a1 & b1)}/{per} 条"
              + ("（几乎一样，换模型没意义）" if len(a1 & b1) > per * 0.8 else ""))
    print(" 注：「AI产出」是模型一次写出来的原始条数（会再按每号 per 条裁剪）；"
          "为 0 就是没写出来，剩下的全是热搜兜底词。有 ⚠️ 的行不参与上面的分布评比。")

    if a.save:
        out = Path(a.save)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "date": time.strftime("%Y-%m-%d"),
            "per": per, "ratio": zy.HOTWORD_DIRECT_RATIO, "seed": seed,
            "pool": len(pool), "direct_candidates": cand,
            "models": [{"model": r["model"], "words": r["words"], "chains": r["chains"],
                        "secs": round(r["secs"], 1), "stats": r["st"],
                        "error": r["meta"].get("error", ""),
                        "usage": r["usage"], "diag": r["meta"].get("ai_diag") or {}}
                       for r in rows],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n💾 已保存：{out}")

    print()
    line("═")
    print(" 只做验证：没动浏览器、没写 /app/data/hotwords，也没改面板配置。")
    line("═")
    return 0


def main():
    a = parse_args()

    # 预演不改动容器里的词表文件；但 zy 的词池缓存要落盘（接口挂了靠它兜底），
    # 本机跑时指到临时目录，容器里沿用 /app/data/hotwords
    if not os.environ.get("HOTWORDS_DIR"):
        if os.name != "posix":
            os.environ["HOTWORDS_DIR"] = str(Path(tempfile.gettempdir()) / "wrjf-hotwords")
        else:
            try:
                Path("/app/data/hotwords").mkdir(parents=True, exist_ok=True)
            except Exception:
                os.environ["HOTWORDS_DIR"] = str(Path(tempfile.gettempdir()) / "wrjf-hotwords")

    src, raw = resolve_conf(a)

    # 环境变量必须在 import zy 之前落好（zy 在模块级读配置）
    if raw:
        os.environ["AI_CONFIG"] = raw
    if a.ratio is not None:
        os.environ["HOTWORD_DIRECT_RATIO"] = str(a.ratio)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import logging
    zy, engine = load_zy()
    if not a.verbose:
        logging.getLogger().setLevel(logging.ERROR)

    # 面板里的那份可能还没更新：缺函数就直说，别让它跑到一半抛 AttributeError
    missing = [n for n in ("_build_word_mapping", "_pick_direct", "_soft_ok", "_direct_ok")
               if not hasattr(zy, n)]
    if missing:
        die(f"加载到的面板脚本太旧（{engine} v{getattr(zy, '__version__', '未知')}，"
            f"缺 {', '.join(missing)}）。\n"
            "   先把面板里的 启动浏览器_朱雀.py 换成与 tools/zy.py 同一个版本（≥1.2.9）再跑。")

    if a.diag:
        print()
        line("═")
        print(f" 连通性诊断（不生成词） · {time.strftime('%Y-%m-%d %H:%M:%S')}")
        line("═")
        env_report(zy, src)
        diagnose(zy)
        return 0

    if a.seed >= 0:
        random.seed(a.seed)

    names, names_src = account_names(a)
    per = a.per or zy.AI_WORDS_PER_ACCOUNT
    # 老版面板脚本没有这个常量（默认 2 字），带上默认值免得 AttributeError
    minlen = getattr(zy, "HOTWORD_DIRECT_MINLEN", 2)
    n_direct = max(0, min(int(round(per * zy.HOTWORD_DIRECT_RATIO)), per - 10))
    use_ai = not a.no_ai

    # 临时换模型：只截断这一轮的模型链，AI_CONFIG / 面板一个字不改。
    # 注意不能只改 zy.AI_MODEL —— 请求用的是 AI_PROVIDERS 里那一条。
    if a.model and not a.compare:
        use_only_model(zy, a.model)

    # 参数问题在抓热榜之前就拦掉：抓一轮要打十几个接口，白等还可能撞 429
    if a.compare:
        if a.no_ai:
            die("--compare 要调 AI，不能同时加 --no-ai")
        if len([s for s in a.compare.split(",") if s.strip()]) < 2:
            die(f"--compare 至少要两个模型，逗号分隔；不带值默认就是 {COMPARE_DEFAULT}")

    print()
    line("═")
    print(f" 搜索词预演（不启动浏览器） · {time.strftime('%Y-%m-%d %H:%M:%S')}")
    line("═")
    print(f" 配置   每号 {per} 条 = AI {per - n_direct} + 直采 {n_direct}"
          f"（直采比例 {zy.HOTWORD_DIRECT_RATIO:.2f}）")
    env_report(zy, src,
               "（来自 --ratio 参数）" if a.ratio is not None else "")
    print(f" 引擎   {engine} v{getattr(zy, '__version__', '?')} · 预演 v{PROBE_VERSION}")
    # 最常见的踩坑：预演已经换成新版，面板里那份引擎还是旧的，于是这轮所有新开关
    # 都没生效（flash 的关思考、feed_n、直采 5~10 字），跑出来的结论也就不作数。
    # 与其让人对着「思考 -」猜，不如直接把差异摆出来。
    _miss = []
    if not hasattr(zy, "AI_THINKING"):
        _miss.append("关思考(AI_THINKING)")
    if not hasattr(zy, "AI_FEED_N"):
        _miss.append("喂给AI的条数(AI_FEED_N)")
    if getattr(zy, "HOTWORD_DIRECT_MINLEN", 2) < 5:
        _miss.append("直采 5~10 字")
    if _miss:
        print(f" ⚠️ 引擎偏旧  缺 {'、'.join(_miss)} —— 这几项这轮不生效")
        print(f"             面板里的 {engine} 要重传 tools/zy.py 才会更新")
    if use_ai and has_ai_key(zy):
        think = getattr(zy, "AI_THINKING", "-")
        if a.compare:
            print(f" 模型   对比 {a.compare} @ {zy.AI_BASE_URL}（思考 {think}）")
        else:
            chain = chain_desc(zy)
            try:
                n_prov = len(zy._ai_providers())
            except Exception:
                n_prov = 1
            tail = f"；{n_prov} 条按顺序降级" if n_prov > 1 else ""
            print(f" 模型   {chain}（temp {zy.AI_TEMPERATURE}，思考 {think}{tail}）")
        print(f" 密钥   {mask_key(first_key(zy))} ← {src}")
    else:
        print(" 模型   不调用 AI")
    print(f" 账号   {', '.join(names)}（{names_src}，仅用于验证分发差异）")

    # 没读到 key 就别静默跑兜底 —— 那样打出来的不是完整词表，容易被误当成「AI 就这水平」
    if use_ai and not has_ai_key(zy):
        print()
        line("!")
        print(" 没读到 AI 配置：现在只能出热搜兜底词，不是完整词表。")
        print(" 任选一种配好再跑（zy.py / 面板用的是同一个 AI_CONFIG）：")
        print('   1) 只给 key：  python tools/hotwords_probe.py --ai-key sk-xxx')
        print(f'   2) 建文件：    {CONF_FILES[0]}')
        print('      {"api_key":"sk-xxx","base_url":"https://api.deepseek.com",'
              '"model":"deepseek-chat"}')
        print('   3) 环境变量：  AI_CONFIG=\'{"api_key":"sk-xxx"}\'')
        print(" 只想看热榜直采请显式加 --no-ai。")
        line("!")
        return 3

    t0 = time.time()
    pool, clean = load_pool(a.cache, a.refresh, zy)
    cand = zy._pick_direct(clean, pool, 800) if pool else []
    print(f"\n🔥 热榜   {len(pool)} 条可用；其中实体词平台 {len(clean)} 条")
    if use_ai:
        if hasattr(zy, "AI_FEED_N"):
            n_feed = zy.AI_FEED_N
            print(f"🤖 素材   喂给 AI 前 {min(n_feed, len(pool))}/{len(pool)} 条"
                  f"（AI_FEED_N={n_feed}，调到 {len(pool)} 就是全塞给它）")
        else:
            # 旧引擎把 90 写死了，说「AI_FEED_N=90」会让人以为能调——其实调了也没用
            print(f"🤖 素材   喂给 AI 前 {min(90, len(pool))}/{len(pool)} 条"
                  f"（旧引擎写死 90，重传 zy.py 后才能用 AI_FEED_N 调）")
    if not pool:
        diagnose(zy)
    print(f"📌 直采   {len(cand)} 条通过筛选（{minlen}~{zy.HOTWORD_DIRECT_MAXLEN} 字 / 无媒体腔 / 同话题只留一条）")
    if cand:
        print("        ", " · ".join(cand[:24]) + (" …" if len(cand) > 24 else ""))
    if n_direct and len(cand) < n_direct:
        print(f"         ⚠️ 候选比配额少（{len(cand)} < {n_direct}），差额会用热搜词补")

    if a.compare:
        if a.no_ai:
            die("--compare 要调 AI，不能同时加 --no-ai")
        seed = a.seed if a.seed >= 0 else 20241204
        return compare_models(a, zy, pool, clean, cand, names, per, n_direct, seed)

    mapping, meta = zy._build_word_mapping(names, per, pool=pool, clean_pool=clean, use_ai=use_ai)

    if meta["ai_words"]:
        u = meta["usage"] or {}
        print(f"\n🤖 AI     {meta['ai_words']} 条 / {meta['chains']} 组链"
              f"（入 {u.get('prompt_tokens', '?')} / 出 {u.get('completion_tokens', '?')} token，"
              f"{time.time() - t0:.1f}s）")
        if meta.get("ai_dropped"):
            print(f"   🚫 挡掉 {meta['ai_dropped']} 条：模型写了讣告/犯罪/新闻主角体这类硬负面，"
                  f"整组丢弃")
    if meta["error"]:
        print(f"\n⚠️  {meta['error']}")
        d = meta.get("ai_diag") or {}
        if d:
            if d.get("model"):
                # 多平台时诊断里记的是实际失败那条的地址；旧引擎没记才退回全局的
                bu = d.get("base_url") or zy.AI_BASE_URL
                print(f"   模型    {d['model']} @ {bu}"
                      f"（max_tokens={d.get('max_tokens')}）")
            if d.get("head"):
                print(f"   正文    {d['head'][:160].replace(chr(10), ' / ')}")
            if d.get("think_len") and not d.get("content_len"):
                print(f"   思考    {d.get('think_head', '')[:120].replace(chr(10), ' / ')}")
                print(f"   ↳ 正文一个字都没有：{d['think_len']} 字全花在思考过程上（典型的推理模型）")
                if d.get("retried"):
                    print(f"   ↳ 已带 thinking=disabled、用 {d.get('max_tokens')} token 重试过一次"
                          "还是这样：这家服务商不让关思考，预算也不够写词表")
                print("   ↳ 换回不思考的模型最快：加 --model deepseek-chat 就能试，不用改面板")
                print("   ↳ 还想用这个模型：把 words_per_account 降到 30 再跑（输出少一半，"
                      "思考完还有点余量写出正文）")
            elif d.get("finish") == "length":
                print(f"   ↳ 正文写到一半撞到 max_tokens={d.get('max_tokens')} 上限："
                      "把 AI_CONFIG 的 max_tokens 调大，或把 words_per_account 调小")
            elif d.get("http") == 200 and not d.get("content_len"):
                print("   ↳ 模型返回空内容：多半是 model 名在这个服务商不存在"
                      "（鉴权先过、模型校验在后，所以不会报 400）——换成文档里的模型名再试，"
                      "DeepSeek 官方是 deepseek-chat / deepseek-reasoner")
    if meta["direct_used"]:
        print(f"📌 实际直采 {meta['direct_used']} 条/号")
    if meta.get("loose_words"):
        print(f"⚠️  {meta['loose_words']} 条是未过滤的热搜词（干净词不够凑满），AI 正常时不会出现")

    if meta["source"] == "none":
        print("\n❌ 既没拿到 AI 词也没拿到热榜词：脚本会用自己的内置词池，不影响签到。")
        if not pool:
            print("   一个平台都没返回，多半是热榜接口限流（HTTP 429）——短时间内反复跑预演就会撞上。")
            print("   等 10 分钟再试；或者别加 --refresh，默认会复用 30 分钟内抓过的词池。")
        else:
            print("   检查网络能否访问 uapis.cn；容器外若挂了代理，先确认代理是通的。")
        return 2

    # 完整性校验：每号是不是真的拿到了 per 条、同号内有没有重复
    bad = []
    for n in names:
        ws = mapping[n]["words"]
        dup = len(ws) - len(set(ws))
        if len(ws) < per or dup:
            bad.append(f"{n} {len(ws)}/{per} 条" + (f"，重复 {dup} 条" if dup else ""))
    if bad:
        print(f"\n⚠️  词表不完整：{'；'.join(bad)}（脚本会用自带词池补，不影响签到）")
    else:
        print(f"\n✅ 完整：{len(names)} 个账号 × {per} 条 = {len(names) * per} 条，无重复")

    for n in names:
        item = mapping[n]
        words = list(item["words"])
        chains = [c for c in item["chains"] if len(c) >= 2]
        chained = {w for c in chains for w in c}
        solo = [w for w in words if w not in chained]
        print()
        line()
        print(f" {n}   {len(words)} 条（链词 {len(chained)} + 独立 {len(solo)}）" if meta["ai_words"]
              else f" {n}   {len(words)} 条（兜底模式：全部来自热搜，无话题链）")
        line()
        shown_chains = chains if a.max_chains <= 0 else chains[:a.max_chains]
        for i, c in enumerate(shown_chains, 1):
            print(f" 🧵 {i:>2}. " + " → ".join(c))
        if len(chains) > len(shown_chains):
            print(f"     …还有 {len(chains) - len(shown_chains)} 组链未显示（--max-chains 0 看全部）")
        if solo:
            shown = solo if a.show <= 0 else solo[:a.show]
            print(" 🎲 独立：" + " · ".join(shown) + (" …" if len(solo) > len(shown) else ""))
        if not chains and not solo:
            print(" （空：这个账号没分到词）")

    if use_ai and has_ai_key(zy):
        print(f"\n💡 想换模型比一比：加个 --compare（不带值就是 {COMPARE_DEFAULT}），"
              "同一批热榜、同一随机种子，两张词表并排看。")

    if a.save:
        out = Path(a.save)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "date": time.strftime("%Y-%m-%d"),
            "at": int(time.time() * 1000),
            "config": {"per": per, "ratio": zy.HOTWORD_DIRECT_RATIO,
                       "model": zy.AI_MODEL if use_ai and has_ai_key(zy) else "",
                       "conf_from": src, "accounts": names},
            "meta": meta,
            "pool_sample": pool[:80],
            "direct_candidates": cand,
            "accounts": {n: mapping[n] for n in names},
        }
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n💾 已保存：{out}")

    print()
    line("═")
    print(" 只做验证，没动浏览器、没写 /app/data/hotwords。")
    line("═")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消")
        sys.exit(130)
