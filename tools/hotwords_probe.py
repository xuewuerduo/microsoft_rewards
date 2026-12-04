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

文件内容与面板一致，最少只要一个 key：
    {"api_key":"sk-xxx","base_url":"https://api.deepseek.com","model":"deepseek-chat",
     "temperature":0.95,"timeout":60,"words_per_account":60,"direct_ratio":0.2}
"""
import argparse
import json
import os
import random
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
PROBE_VERSION = "1.0.7"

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

    if zy.AI_API_KEY:
        try:
            u = urlparse(zy.AI_BASE_URL)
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
        diagnose(zy)
        return 0

    if a.seed >= 0:
        random.seed(a.seed)

    names, names_src = account_names(a)
    per = a.per or zy.AI_WORDS_PER_ACCOUNT
    n_direct = max(0, min(int(round(per * zy.HOTWORD_DIRECT_RATIO)), per - 10))
    use_ai = not a.no_ai

    print()
    line("═")
    print(f" 搜索词预演（不启动浏览器） · {time.strftime('%Y-%m-%d %H:%M:%S')}")
    line("═")
    print(f" 配置   每号 {per} 条 = AI {per - n_direct} + 直采 {n_direct}"
          f"（直采比例 {zy.HOTWORD_DIRECT_RATIO:.2f}）")
    print(f" 引擎   {engine} v{getattr(zy, '__version__', '?')} · 预演 v{PROBE_VERSION}")
    if use_ai and zy.AI_API_KEY:
        print(f" 模型   {zy.AI_MODEL} @ {zy.AI_BASE_URL}（temp {zy.AI_TEMPERATURE}）")
        print(f" 密钥   {mask_key(zy.AI_API_KEY)} ← {src}")
    else:
        print(" 模型   不调用 AI")
    print(f" 账号   {', '.join(names)}（{names_src}，仅用于验证分发差异）")

    # 没读到 key 就别静默跑兜底 —— 那样打出来的不是完整词表，容易被误当成「AI 就这水平」
    if use_ai and not zy.AI_API_KEY:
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
    if not pool:
        diagnose(zy)
    print(f"📌 直采   {len(cand)} 条通过筛选（2~{zy.HOTWORD_DIRECT_MAXLEN} 字 / 无媒体腔 / 同话题只留一条）")
    if cand:
        print("        ", " · ".join(cand[:24]) + (" …" if len(cand) > 24 else ""))
    if n_direct and len(cand) < n_direct:
        print(f"         ⚠️ 候选比配额少（{len(cand)} < {n_direct}），差额会用热搜词补")

    mapping, meta = zy._build_word_mapping(names, per, pool=pool, clean_pool=clean, use_ai=use_ai)

    if meta["ai_words"]:
        u = meta["usage"] or {}
        print(f"\n🤖 AI     {meta['ai_words']} 条 / {meta['chains']} 组链"
              f"（入 {u.get('prompt_tokens', '?')} / 出 {u.get('completion_tokens', '?')} token，"
              f"{time.time() - t0:.1f}s）")
    if meta["error"]:
        print(f"\n⚠️  {meta['error']}")
        d = meta.get("ai_diag") or {}
        if d:
            if d.get("model"):
                print(f"   模型    {d['model']} @ {zy.AI_BASE_URL}"
                      f"（max_tokens={d.get('max_tokens')}）")
            if d.get("head"):
                print(f"   正文    {d['head'][:160].replace(chr(10), ' / ')}")
            if d.get("think_len") and not d.get("content_len"):
                print(f"   思考    {d.get('think_head', '')[:120].replace(chr(10), ' / ')}")
                print(f"   ↳ 正文一个字都没有：{d['think_len']} 字全花在思考过程上"
                      f"（典型的推理模型），已放大到 {d.get('max_tokens')} token 重试仍不够")
                print("   ↳ 最快解法：AI_CONFIG 里把 model 换成 deepseek-chat"
                      "（不思考、直接输出，48 条词十几秒就好）")
                print("   ↳ 暂时不想换：把 max_tokens 调到 8192，或把 words_per_account 减到 30")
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

    if a.save:
        out = Path(a.save)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "date": time.strftime("%Y-%m-%d"),
            "at": int(time.time() * 1000),
            "config": {"per": per, "ratio": zy.HOTWORD_DIRECT_RATIO,
                       "model": zy.AI_MODEL if use_ai and zy.AI_API_KEY else "",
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
