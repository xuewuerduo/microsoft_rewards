#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""README 版本表自动同步。

唯一来源：`microsoft-rewards.user.js` 的 `// @version`。
读出来之后重写 README.md 里 <!-- VERSION:BEGIN --> ... <!-- VERSION:END --> 之间的内容，
所以 README 顶部的版本号永远等于脚本版本，不需要手改。

用法：
    python tools/version_sync.py                 # 同步写入 README.md
    python tools/version_sync.py --check         # 只检查，不一致时退出码 1
    python tools/version_sync.py --install-hook  # 安装 pre-commit 钩子（提交前自动同步）
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SCRIPT = ROOT / "microsoft-rewards.user.js"

BEGIN = "<!-- VERSION:BEGIN 本段由 tools/version_sync.py 自动生成，唯一来源是脚本 @version，勿手改 -->"
END = "<!-- VERSION:END -->"

# (相对路径, 展示名)
PY_TARGETS = [
    ("tools/zy.py", "面板任务 `tools/zy.py`（容器内叫 `启动浏览器_朱雀.py`）"),
    ("tools/sc_deploy.py", "部署工具 `tools/sc_deploy.py`"),
    ("tools/sc_sync.py", "商店发布 `tools/sc_sync.py`"),
]

RE_SCRIPT_VERSION = re.compile(r"^//\s*@version\s+(\S+)\s*$", re.M)
RE_PY_VERSION = re.compile(r"""^__version__\s*=\s*["']([^"']+)["']""", re.M)
RE_BLOCK = re.compile(r"<!-- VERSION:BEGIN.*?-->.*?<!-- VERSION:END -->", re.S)

HOOK_MARK = "tools/version_sync.py --write"
HOOK_BODY = """#!/bin/sh
# 提交前自动把 README.md 的版本表同步成脚本 @version
# 由 `python tools/version_sync.py --install-hook` 生成，删掉这个文件即可取消
cd "$(git rev-parse --show-toplevel)" || exit 0
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
"$PY" tools/version_sync.py --write --quiet || exit 1
git add README.md >/dev/null 2>&1 || true
exit 0
"""


def read_text(path: Path) -> str:
    """按原样读（保留原有换行符，避免整文件 diff）。"""
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def script_version() -> tuple[str, int]:
    """返回 (版本号, @version 所在行号)。"""
    if not SCRIPT.exists():
        fail(f"找不到脚本文件：{SCRIPT}")
    text = read_text(SCRIPT)
    m = RE_SCRIPT_VERSION.search(text)
    if not m:
        fail(f"{SCRIPT.name} 里没找到 `// @version`")
    line_no = text[: m.start()].count("\n") + 1
    return m.group(1), line_no


def py_version(rel: str) -> str:
    path = ROOT / rel
    if not path.exists():
        fail(f"找不到文件：{rel}")
    m = RE_PY_VERSION.search(read_text(path))
    if not m:
        fail(f"{rel} 里没找到 `__version__ = \"x.y.z\"`")
    return m.group(1)


def build_block(ver: str, line_no: int) -> str:
    rows = [
        "| 文件 | 当前版本 | 版本号定义在 |",
        "| --- | --- | --- |",
        f"| 脚本 `microsoft-rewards.user.js` | **{ver}** | 第 {line_no} 行 `// @version` |",
    ]
    for rel, label in PY_TARGETS:
        rows.append(f"| {label} | {py_version(rel)} | `__version__` |")

    return "\n".join(
        [
            BEGIN,
            "",
            "**四个文件独立发版**：只改哪个就升哪个，互不牵连。下表由脚本 `@version` 自动生成。",
            "",
            *rows,
            "",
            "> 版本号撞车是正常的（脚本 1.2.0 和 `zy.py` 将来的 1.2.0 是两次无关的发布）。",
            "> 认版本时带上文件名：说「脚本 vX」/「zy.py vY」，别只说「vX」。",
            END,
        ]
    )


def sync(check_only: bool, quiet: bool) -> int:
    if not README.exists():
        fail(f"找不到 {README.name}")
    text = read_text(README)
    if BEGIN not in text or END not in text:
        fail(
            "README.md 里缺少版本标记，请先加入下面两行（中间内容会由本脚本填充）：\n"
            f"{BEGIN}\n{END}"
        )

    ver, line_no = script_version()
    block = build_block(ver, line_no)
    new_text = RE_BLOCK.sub(lambda _m: block, text, count=1)

    if new_text == text:
        if not quiet:
            print(f"✅ README 版本表已是最新：脚本 v{ver}")
        return 0

    if check_only:
        old = RE_BLOCK.search(text).group(0)
        m_old = re.search(r"脚本 `microsoft-rewards\.user\.js`[^\n]*?\*\*(.+?)\*\*", old)
        old_ver = m_old.group(1) if m_old else "未知"
        print(
            "❌ README 版本表与脚本不一致"
            f"（README 里是 {old_ver}，脚本是 {ver}）\n"
            "   运行 `python tools/version_sync.py` 修好，或提交时让钩子自动处理。"
        )
        return 1

    write_text(README, new_text)
    if not quiet:
        print(f"✅ 已同步 README 版本表：脚本 v{ver}")
        for rel, _label in PY_TARGETS:
            print(f"   {rel}: v{py_version(rel)}")
    return 0


def install_hook(force: bool) -> int:
    git_dir = ROOT / ".git"
    if not git_dir.exists():
        fail("当前目录不是 git 仓库，找不到 .git")
    hook = git_dir / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)

    if hook.exists():
        existing = read_text(hook)
        if HOOK_MARK not in existing and not force:
            fail(
                f"{hook} 已存在且不是本工具生成的钩子。\n"
                "确要覆盖请加 --force（原文件会备份成 pre-commit.bak）。"
            )
        if HOOK_MARK not in existing:
            (hook.parent / "pre-commit.bak").write_text(existing, encoding="utf-8")

    hook.write_text(HOOK_BODY, encoding="utf-8")
    try:
        os.chmod(hook, 0o755)
    except OSError:
        pass  # Windows 上 chmod 不起作用，Git 自己会按可执行脚本处理
    print(f"✅ 已安装 pre-commit 钩子：{hook}")
    print("   之后每次 git commit 都会自动把 README 版本表对齐脚本 @version。")
    return 0


def fail(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr)
    raise SystemExit(2)


def main() -> int:
    ap = argparse.ArgumentParser(description="把 README 的版本表同步成脚本 @version")
    ap.add_argument("--check", action="store_true", help="只检查，不一致时退出码 1")
    ap.add_argument("--write", action="store_true", help="写入 README（默认行为，保留此参数供钩子调用）")
    ap.add_argument("--install-hook", action="store_true", help="安装 pre-commit 钩子")
    ap.add_argument("--force", action="store_true", help="覆盖已有的 pre-commit 钩子")
    ap.add_argument("--quiet", action="store_true", help="静默（供钩子调用）")
    args = ap.parse_args()

    if args.install_hook:
        return install_hook(args.force)
    return sync(check_only=args.check, quiet=args.quiet)


if __name__ == "__main__":
    raise SystemExit(main())
