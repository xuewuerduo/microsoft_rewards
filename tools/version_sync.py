#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""README 版本表 + 各 py 文件头版本号自动同步。

两件事：

1. README 顶部版本表：唯一来源是 `microsoft-rewards.user.js` 的 `// @version`，
   读出来之后重写 <!-- VERSION:BEGIN --> ... <!-- VERSION:END --> 之间的内容。
2. 每个 py 文件的第 3 行 `# @version x.y.z`：唯一来源是该文件自己的 `__version__`，
   版本号提到文件第一屏，打开或 `grep -m1 '@version'` 就能看见，不用往下翻几百行。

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

BEGIN = "<!-- VERSION:BEGIN 本段由 tools/version_sync.py 自动生成（脚本取 // @version，py 取 __version__），勿手改 -->"
END = "<!-- VERSION:END -->"

# (相对路径, 展示名)
PY_TARGETS = [
    ("tools/zy.py", "面板任务 `tools/zy.py`（容器内叫 `启动浏览器_朱雀.py`）"),
    ("tools/sc_deploy.py", "部署工具 `tools/sc_deploy.py`"),
    ("tools/sc_sync.py", "商店发布 `tools/sc_sync.py`"),
]

RE_SCRIPT_VERSION = re.compile(r"^//\s*@version\s+(\S+)\s*$", re.M)
RE_PY_VERSION = re.compile(r"""^__version__\s*=\s*["']([^"']+)["']""", re.M)
RE_PY_HEADER = re.compile(r"^#\s*@version\s+(\S+)")
RE_BLOCK = re.compile(r"<!-- VERSION:BEGIN.*?-->.*?<!-- VERSION:END -->", re.S)

# py 文件第一屏的版本行：只在文件开头几行里找/插，避免正文误命中
HEAD_SCAN_LINES = 8
HEADER_TMPL = "# @version {ver}   ← 与下方 __version__ 同值；本行由 tools/version_sync.py 同步，勿手改"

HOOK_MARK = "tools/version_sync.py --write"
HOOK_BODY = """#!/bin/sh
# 提交前自动把 README.md 的版本表同步成脚本 @version，并把各 py 文件头的 # @version 对齐 __version__
# 由 `python tools/version_sync.py --install-hook` 生成，删掉这个文件即可取消
cd "$(git rev-parse --show-toplevel)" || exit 0
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
"$PY" tools/version_sync.py --write --quiet || exit 1
git add README.md tools/zy.py tools/sc_deploy.py tools/sc_sync.py >/dev/null 2>&1 || true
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


def py_header(rel: str) -> tuple[str | None, int | None]:
    """返回 py 文件头部的 (# @version 值, 行号)，只扫前 HEAD_SCAN_LINES 行。"""
    path = ROOT / rel
    if not path.exists():
        fail(f"找不到文件：{rel}")
    for i, line in enumerate(read_text(path).split("\n")[:HEAD_SCAN_LINES], start=1):
        m = RE_PY_HEADER.match(line)
        if m:
            return m.group(1), i
    return None, None


def build_block(ver: str, line_no: int) -> str:
    rows = [
        "| 文件 | 当前版本 | 版本号定义在 |",
        "| --- | --- | --- |",
        f"| 脚本 `microsoft-rewards.user.js` | **{ver}** | 第 {line_no} 行 `// @version` |",
    ]
    for rel, label in PY_TARGETS:
        _head_ver, head_line = py_header(rel)
        where = f"第 {head_line} 行 `# @version`" if head_line else "`__version__`"
        rows.append(f"| {label} | {py_version(rel)} | {where} |")

    return "\n".join(
        [
            BEGIN,
            "",
            "**四个文件独立发版**：只改哪个就升哪个，互不牵连。下表由 `tools/version_sync.py` 自动生成"
            "（脚本取 `// @version`，py 取各自的 `__version__`，文件头的 `# @version` 自动对齐）。",
            "",
            *rows,
            "",
            "> 版本号都在文件第一屏：脚本第 4 行、三个 py 第 3 行。一把抓："
            "`grep -m1 -E '@version' microsoft-rewards.user.js tools/*.py`",
            ">",
            "> 版本号撞车是正常的（脚本 1.2.0 和 `zy.py` 将来的 1.2.0 是两次无关的发布）。",
            "> 认版本时带上文件名：说「脚本 vX」/「zy.py vY」，别只说「vX」。",
            END,
        ]
    )


def sync_py_headers(check_only: bool, quiet: bool) -> int:
    """把每个 py 文件第一屏的 `# @version` 对齐到它自己的 `__version__`。

    版本号唯一来源仍是 `__version__`（各文件独立发版），这行只是「搬到第一屏」的展示行，
    由本脚本生成，所以不会出现两处各写一个版本号、改一处忘一处的情况。
    """
    changed: list[dict] = []
    for rel, _label in PY_TARGETS:
        path = ROOT / rel
        ver = py_version(rel)
        want = HEADER_TMPL.format(ver=ver)
        lines = read_text(path).split("\n")

        idx = None
        for i in range(min(HEAD_SCAN_LINES, len(lines))):
            if RE_PY_HEADER.match(lines[i]):
                idx = i
                break

        if idx is None:
            anchor = 0
            for i in range(min(5, len(lines))):
                if lines[i].startswith("#") and "coding" in lines[i]:
                    anchor = i
                    break
            lines.insert(anchor + 1, want)
            changed.append({"rel": rel, "path": path, "text": "\n".join(lines),
                            "ver": ver, "line": anchor + 2, "why": "缺文件头 `# @version`"})
            continue

        if lines[idx] == want:
            continue
        old_ver = RE_PY_HEADER.match(lines[idx]).group(1)
        lines[idx] = want
        changed.append({"rel": rel, "path": path, "text": "\n".join(lines),
                        "ver": ver, "line": idx + 1,
                        "why": f"文件头写 {old_ver}，`__version__` 是 {ver}"})

    if not changed:
        if not quiet:
            summary = "、".join(f"{rel} v{py_version(rel)}" for rel, _ in PY_TARGETS)
            print(f"✅ 各 py 文件头 `# @version` 与 `__version__` 一致：{summary}")
        return 0

    if check_only:
        print("❌ py 文件头版本号不对：", file=sys.stderr)
        for c in changed:
            print(f"   {c['rel']}：{c['why']}", file=sys.stderr)
        print("   运行 `python tools/version_sync.py` 修好，或提交时让钩子自动处理。", file=sys.stderr)
        return 1

    for c in changed:
        write_text(c["path"], c["text"])
        if not quiet:
            print(f"✅ {c['rel']} 第 {c['line']} 行 → `# @version {c['ver']}`（{c['why']}）")
    return 0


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
        print("❌ README 版本表与代码不一致，表里现在是：", file=sys.stderr)
        for line in old.split("\n"):
            if line.startswith("| ") and "---" not in line:
                print(f"   {line}", file=sys.stderr)
        print(
            "   运行 `python tools/version_sync.py` 修好，或提交时让钩子自动处理。",
            file=sys.stderr,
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
    ap = argparse.ArgumentParser(description="同步 README 版本表与各 py 文件头的 `# @version`")
    ap.add_argument("--check", action="store_true", help="只检查，不一致时退出码 1")
    ap.add_argument("--write", action="store_true", help="写入 README 与 py 文件头（默认行为，保留此参数供钩子调用）")
    ap.add_argument("--install-hook", action="store_true", help="安装 pre-commit 钩子")
    ap.add_argument("--force", action="store_true", help="覆盖已有的 pre-commit 钩子")
    ap.add_argument("--quiet", action="store_true", help="静默（供钩子调用）")
    args = ap.parse_args()

    if args.install_hook:
        return install_hook(args.force)

    rc = sync_py_headers(check_only=args.check, quiet=args.quiet)
    rc = max(rc, sync(check_only=args.check, quiet=args.quiet))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
