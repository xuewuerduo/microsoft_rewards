#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""搜索词预演：抓热榜 → 直采 + AI → 打印每个账号会拿到的词表。
**不启动浏览器、不写入容器目录**，纯本地看效果。

在仓库根目录执行：
    python tools/hotwords_probe.py                              # 默认 2 个占位账号
    python tools/hotwords_probe.py --accounts long,marvin       # 按真实账号名（只影响分发）
    python tools/hotwords_probe.py --no-ai                      # 不看 AI，只看热榜直采
    python tools/hotwords_probe.py --ratio 0.5                  # 临时改直采比例
    python tools/hotwords_probe.py --ai-config '{"api_key":"sk-xxx"}'
    python tools/hotwords_probe.py --save tmp/words.json        # 存一份 JSON 便于对比

环境变量与面板一致（AI_CONFIG / AI_WORDS_PER_ACCOUNT / HOTWORD_DIRECT_RATIO），
面板里配过的那套直接就能跑；命令行参数优先级更高。
"""
import argparse
import json
import os
import random
import sys
import tempfile
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 热榜接口有频率限制（连续跑几次就 429），词池缓存到临时目录，调比例时不用重复抓
CACHE = Path(tempfile.gettempdir()) / "wrjf-hotwords-pool.json"


def parse_args():
    ap = argparse.ArgumentParser(
        description="搜索词预演（不启动浏览器）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="例：python tools/hotwords_probe.py --accounts long,marvin --ratio 0.3 --save tmp/words.json",
    )
    ap.add_argument("--accounts", default="probe1,probe2",
                    help="账号名，逗号分隔（只影响分发差异，不需要真实存在）")
    ap.add_argument("--per", type=int, default=0, help="每账号词数，默认取 AI_WORDS_PER_ACCOUNT（60）")
    ap.add_argument("--ratio", type=float, default=None,
                    help="直采比例 0~0.7，默认取 HOTWORD_DIRECT_RATIO（0.3）")
    ap.add_argument("--no-ai", action="store_true", help="不调 AI，只看热榜直采/兜底")
    ap.add_argument("--ai-config", default="", help="临时覆盖 AI_CONFIG，如 '{\"api_key\":\"sk-xxx\"}'")
    ap.add_argument("--save", default="", help="把结果另存为 JSON")
    ap.add_argument("--show", type=int, default=24, help="候选词/独立词最多显示几条（默认 24）")
    ap.add_argument("--max-chains", type=int, default=30, help="每账号最多展示几组链（默认 30）")
    ap.add_argument("--seed", type=int, default=-1, help="随机种子（复现同一次结果）")
    ap.add_argument("--cache", type=int, default=30,
                    help="复用多少分钟内抓过的词池（默认 30；0=每次都重抓）")
    ap.add_argument("--refresh", action="store_true", help="强制重新抓热榜（忽略缓存）")
    ap.add_argument("-v", "--verbose", action="store_true", help="连 zy.py 的内部日志一起打印")
    return ap.parse_args()


def line(ch="─", n=56):
    print(ch * n)


def load_pool(minutes, refresh, zy):
    """抓词池，带分钟级缓存：调比例/账号时不用重复打接口（uapis 会 429 限流）。"""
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


def main():
    a = parse_args()

    # 环境变量必须在 import zy 之前落好（zy 在模块级读配置）
    if a.ai_config:
        os.environ["AI_CONFIG"] = a.ai_config
    if a.ratio is not None:
        os.environ["HOTWORD_DIRECT_RATIO"] = str(a.ratio)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import logging
    import zy
    if not a.verbose:
        logging.getLogger().setLevel(logging.ERROR)

    if a.seed >= 0:
        random.seed(a.seed)

    names = [s.strip() for s in a.accounts.split(",") if s.strip()] or ["probe1"]
    per = a.per or zy.AI_WORDS_PER_ACCOUNT
    n_direct = max(0, min(int(round(per * zy.HOTWORD_DIRECT_RATIO)), per - 10))
    use_ai = not a.no_ai

    print()
    line("═")
    print(f" 搜索词预演（不启动浏览器） · {time.strftime('%Y-%m-%d %H:%M:%S')}")
    line("═")
    print(f" 配置   每号 {per} 条 = AI {per - n_direct} + 直采 {n_direct}"
          f"（直采比例 {zy.HOTWORD_DIRECT_RATIO:.2f}）")
    print(f" 模型   {zy.AI_MODEL if (use_ai and zy.AI_API_KEY) else '不调用 AI'}")
    print(f" 账号   {', '.join(names)}（仅用于验证分发差异）")

    t0 = time.time()
    pool, clean = load_pool(a.cache, a.refresh, zy)
    cand = zy._pick_direct(clean, pool, 800) if pool else []
    print(f"\n🔥 热榜   {len(pool)} 条可用；其中实体词平台 {len(clean)} 条")
    print(f"📌 直采   {len(cand)} 条通过筛选（2~{zy.HOTWORD_DIRECT_MAXLEN} 字 / 无媒体腔 / 同话题只留一条）")
    if cand:
        print("        ", " · ".join(cand[:a.show]) + (" …" if len(cand) > a.show else ""))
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

    direct_set = set(meta["direct_words"])
    for n in names:
        item = mapping[n]
        words = list(item["words"])
        chains = [c for c in item["chains"] if len(c) >= 2]
        chained = {w for c in chains for w in c}
        solo = [w for w in words if w not in chained]
        nd = [w for w in solo if w in direct_set]
        print()
        line()
        print(f" {n}   {len(words)} 条（链词 {len(chained)} + 独立 {len(solo)}"
              f"，其中直采 {len(nd)}）" if meta["ai_words"]
              else f" {n}   {len(words)} 条（兜底模式：全部来自热搜，无话题链）")
        line()
        for i, c in enumerate(chains[:a.max_chains], 1):
            print(f" 🧵 {i:>2}. " + " → ".join(c))
        if len(chains) > a.max_chains:
            print(f"     …还有 {len(chains) - a.max_chains} 组链未显示")
        if solo:
            shown = solo[:a.show]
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
                       "accounts": names},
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
