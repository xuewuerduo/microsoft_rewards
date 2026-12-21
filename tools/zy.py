#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @version 1.2.45   ← 与下方 __version__ 同值；本行由 tools/version_sync.py 同步，勿手改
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
可选 BING_RUN_SECONDS  兜底运行秒数（默认 0=不参与）：正常情况下运行时长由收工时间
                          决定，这个值只在「RUN_WINDOW 留空 + 没配 RUN_DEADLINE」时生效；
                          0=常驻，等到全部账号报完成再关
可选 RUN_WINDOW        运行时段（默认 09:00-23:00，与脚本 Config.winTime 一致；
                          没进时段就不启动浏览器，
                          避免浏览器空等白占资源）。取值：
                            08:00-11:00            具体时段
                            morning / afternoon / evening / night / allday
                                                  预设（上午/下午/晚上/夜间/全天）
                            morning,evening        多段，逗号分隔
                          留空=不限制（一直可跑）
                        分工：朱雀面板的 Cron 表达式写 `0 0 9 * * *`（每天 9:00 拉起一次），
                          开机时刻由本脚本在 RUN_WINDOW 内随机挑（到点才启动浏览器，
                          等待期间只占一个空闲进程）。真正的签到执行时刻归「脚本猫」：
                          v1.0.0 起脚本按自己的 @crontab 每 30 分钟唤醒一次，醒来先看
                          Config.winTime（默认 09:00~23:00）在不在时段内，在就跑一轮。
                          计划文件仍然会写（含开机/收工时刻，便于排查），但新脚本不再读它。
可选 RUN_DEADLINE      收工时间（默认取 RUN_WINDOW 末点）：所有任务到此为止，
                          浏览器运行时长由它决定 —— 运行时长不再看 BING_RUN_SECONDS。
                          配了就以配的为准（如 21:30）；
                          ★ 启动偏晚时不再死守这条线，见 RUN_LATE_EXTEND
可选 RUN_START_RANDOM  是否由本脚本在 RUN_WINDOW 内摇开机时刻（默认 1=摇；0=开窗即跑）
可选 ACCOUNT_STAGGER_START  账号独立启动（默认 1=开）：面板拉起时刻早于
                          ACCOUNT_STAGGER_BEFORE_HHMM 时，5 个账号的开机时刻「一把摇好」，
                          之后各自到点启动自己的浏览器，真正错峰、互不影响（同一天重启沿用）。
                          设 0 = 始终用旧行为：全账号共用一个开机时刻、同时上线。
可选 ACCOUNT_STAGGER_BEFORE_HHMM  账号独立启动的生效截止时刻（默认 14:00）：
                          面板拉起时刻早于此时刻 → 账号独立启动；
                          到点及之后拉起 → 五个账号一起启动（任务顺序仍由脚本 🎲 随机，不受影响）。
                          留空 = 全天都启用账号独立启动。
可选 ACCOUNT_STAGGER_SPREAD_MIN  账号开机时刻散布窗口分钟（默认 180=3 小时）：
                          5 个账号的时刻一次性摇好、全压在「起点 ~ 起点+该值」内，
                          再各自按时刻启动（不是串行等前一个跑完）；0=铺满整个可用窗口。
可选 ACCOUNT_STAGGER_MIN_GAP_SEC  相邻账号开机时刻的最小间隔秒数（默认 240=4 分钟）：
                          启动流程是串行的（等时刻 → 启浏览器 → 部署脚本猫 → 查登录），
                          一台账号从开机到处理完实测 40~70 秒（登录检查超时要 90 秒），
                          所以摇完号会强制把各账号时刻拉开这个间隔，排在后面的账号
                          才不会「自己的时刻到了、前一台还没处理完」而被拖后甚至整段跳过。
                          设 0 = 不强制（回到各账号独立摇号，间隔可能只有几十秒）。
可选 RUN_WINDOW_MISSED 不在时段内时：auto（默认）只要离收工还够 RUN_MIN_SECONDS 就启动
                          （窗口过完也跑，绝不跨天死等）；wait 等到下一段（含跨天）；skip 直接结束
可选 RUN_LATE_EXTEND   启动偏晚时是否「跑完再结束」（默认 1=开启）：
                          若现在距收工不足一轮 RUN_MIN_SECONDS，不再像以前那样直接放弃启动，
                          而是把收工时刻从现在起顺延一整轮，让脚本猫有足够时间把任务跑完；
                          全部账号报「已完成」会提前结束，不必等满顺延后的时长。
                          设 0 = 恢复旧行为（来不及就不启动）
可选 RUN_MIN_SECONDS   最短可用运行时长（默认 10800=180 分钟），决定「值不值得开机 / 偏晚时顺延多长」：
                          ① 摇号上限收紧到「收工 - 最短时长」，不会摇到窗口末尾；
                          ② 窗口已过但还够时间也照样启动；
                          ③ 不够时间且 RUN_LATE_EXTEND=1：照常启动，收工从现在顺延一整轮；
                             设 0 才是不启动（旧行为）；
                          ④ 开机确实晚了也照跑，RUN_LATE_EXTEND=1 时收工会顺延，不再硬卡 18:00；
                          ⑤ 等手动登录的时间也不会吃掉这段时间（至少留 60 秒扫码）
                          设 0 = 不设门槛（多晚都开机，到点就关）
可选 RUN_GRACE_SECONDS 到收工时间若「脚本猫」还没报全部完成，再宽限多少秒收尾（默认 0=准点收工）
可选 RUN_WAIT_LOG_SECONDS 等待开机期间「距开机还有多久」日志的间隔秒数（默认 3600=1 小时
                          一条；到点前 10 分钟会再单独提示一条）。设 0 无效（最小 60）
可选 LAUNCH_ATTEMPTS 浏览器启动重试次数（默认 3，每次观察 LAUNCH_CHECK_SECONDS=6 秒）
可选 ZHUQUE_CHROME_USER_DATA  浏览器用户目录根路径（默认 /data/profiles）
可选 CHROME_BIN               Chromium 可执行文件路径（默认自动探测）
 可选 HEADLESS_MODE            浏览器显示模式：
                                  auto   （默认）无头启动；检测到未登录时，若 DESKTOP_ENABLE=1
                                          则自动拉起 noVNC 桌面让你通过网页登录，登录后自动回无头
                                  always 永远无头（未登录仅发通知，不拉桌面）
                                  gui    始终带界面（桌面 + GUI 浏览器，测试/调试用）
 可选 DESKTOP_ENABLE           是否允许脚本拉起桌面（默认 1；0=禁用，等价 always）
 可选 GUI_READY_TIMEOUT        等 GUI 窗口 CDP 就绪的总秒数（默认 45）
 可选 GUI_AUTOSTART_WAIT       先留几秒让桌面自己拉窗口（autostart / start-windows）。
                                 到点还没起来，就不再依赖桌面脚本，由脚本直接执行
                                 /tmp/gui-browser-cmds/<账号>.sh（默认 12）
 可选 GUI_X11_RETRY_TIMEOUT    Wayland 下始终没有窗口、但环境里有 DISPLAY 时，
                                 换 --ozone-platform=x11 重试的秒数（默认 20）
 可选 LUMEN_URL                桌面查看地址提示（默认 http://<主机>:8080/vnc.html）
 可选 DESKTOP_LOGIN_WAIT       等待手动登录的最长秒数（默认 0=不设超时，
                                 GUI 桌面一直保持到登录成功为止）

   脚本猫扩展 + 签到脚本自动部署（同目录 sc_deploy.py，新加用户不用再手工点）
 可选 SC_AUTO_DEPLOY           浏览器起来后自动装「脚本猫扩展 + 源站脚本 + Cookie 授权」
                                （默认 1；0=关闭，回到纯手工/模板方式）
 可选 SC_SCRIPT_ID             兼容保留（脚本来源已固定 Gitea raw，不再按 ID 取码）
 可选 SC_SCRIPT_NAME           已装脚本名片段（默认「微软积分」）
 可选 SC_EXT_DIR               脚本猫解包扩展目录（默认从 /app/extensions、/data/extensions 找）
 可选 SC_AUTO_UPDATE           校准「已装脚本 vs 源站最新」，落后就更新
                                （默认 1；0=只在 --update-script 时手动更新）
 可选 SC_DEPLOY_UPDATE         每个账号浏览器起来、扩展/授权就绪后，立刻把脚本对齐源站最新
                                （默认 1；0=回到旧行为：这里只装扩展+授权，版本留给开跑前统一校准）
                                为什么要提前：profile 里常留着上一版脚本，而脚本自带 @updateURL
                                + 部署时开着「静默更新」，脚本猫会在运行中自己升级，升完 cron
                                不重新注册 → 该账号彻底静默（2026-12-09 dehongliu 12:32 升级后
                                74 分钟零日志）。部署后就对齐，脚本猫没有可升的版本，从源头断掉。
 可选 SC_KICK                  装好/更新完脚本后，主动让脚本猫「立即运行」这个脚本一次
                                （默认 1；0=只靠脚本猫每 30 分钟的 @crontab 唤醒）
                                为什么需要：脚本是 @crontab 脚本，正常靠定时唤醒；但实跑里
                                出现「脚本装好了、cron 却一直不敲门」，两账号 4 小时零日志
                                （2026-12-09）。主动踢一脚 = 脚本猫菜单里的「立即运行」，
                                只影响什么时候开跑，不改脚本自己的轮次与份额记账。
 可选 SC_EXT_UPDATE            任务开始前校准脚本猫扩展插件版本
                                （默认 1；0=不检查扩展，只校准脚本）
 可选 SC_EXT_REPO              扩展版本来源仓库（默认 scriptscat/scriptcat）
 可选 SC_EXT_AUTOINSTALL       扩展落后时自动下载官方包覆盖解包目录（默认 1；0=只报告）
 可选 SC_EXT_MIRROR            GitHub 下载加速站，逗号分隔，按顺序试
                                （默认 https://ghfast.top/,https://ghproxy.net/,
                                 https://gh-proxy.com/ ；置空或 off=只直连）
 通知方式                      统一走朱雀面板的 notify.send（渠道在面板配置），
                                本脚本不写 webhook；面板未注入时降级为仅打印日志
 可选 SC_EXT_LATEST_TTL        「线上最新版」查询缓存秒数（默认 1800）
 可选 SC_EXT_PREP_MIN_GAP      启动预检与开跑前复核的最小间隔秒数（默认 300；
                                间隔内直接复用启动时的结果，不重查 GitHub、不重下包）
 可选 SC_CALIB_WAIT_SEC        已废弃（保留只为兼容旧配置）：v0.81 起不再等「首轮心跳」，
                                四个账号部署完就校准；比对是只读的。
                                v1.0.0 起脚本按自己的 @crontab 唤醒、不读计划，所以没有
                                「暂缓开跑」这回事；改看脚本的「本轮进入执行流程/本轮结束」
                                日志判轮次空窗，最多等 60 秒。
 可选 BROWSER_MAX_AGE_HOURS    沿用的浏览器「寿命」上限（默认 6 小时；0=不限制）。
                                超过就关掉重建：跨天/崩溃残留的实例常带着失效的登录态
                                和被冻结的扩展后台，「进程活着」不等于「还能干活」。
 可选 SC_CLOSE_ON_DONE         账号自己任务完成就关它的浏览器（默认 1=开）。
                                触发点有三个：① 脚本报全天达标（QLREPORT-END）；
                                ② 脚本报「今日所选任务已全部完成…休眠」；③ 全部账号完成后的收尾。
                                每个账号独立关闭，全关完主循环立刻结束，不挂到收工时刻。
                                设 0 = 单账号完成时不立刻关（留到全部完成后的收尾），排查用。
                                ⚠️ 不管这个值怎么设，任务进程退出前都会无条件关闭全部浏览器
                                （v1.1.7 起，不再看 CLOSE_AFTER）。
 可选 SC_IDLE_CLOSE_MIN        连续多少分钟一条脚本日志都没有，就关掉该账号的浏览器（默认 0=不启用）。
                                设成 120 这类值时：只在「②自动修复也救不回来」之后才动手，
                                关掉后该账号按「未完成」处理，其余账号照跑；全部收尾后
                                面板日志会打「🧹 账号 X 已 N 分钟没有任何脚本日志 → 关闭…」。
                                用来治「报不出完成、一直挂到收工」的账号（5 个就是 5 个常驻 Chromium）。
 可选 SC_STUCK_READS           连续多少轮「进度读数完全一样」就判定停滞并关浏览器（默认 3，0=不启用）。
                                读数取自脚本每轮的汇总日志（达标 x/y、阅读 a/b、PC a/b、总积分 N），
                                一轮一条，所以 3 轮 ≈ 1 小时没动。
                                「本轮阅读/搜索份额掷到 0」的空转轮不计入（脚本按设计就没碰那项，
                                读数不动是必然的），计数会清零重来；否则「PC 已满、阅读每轮 1/3 概率掷 0」
                                这种正常状态会被误判成停滞、把还在干活的浏览器关掉。
                                到线时会先在日志里打一遍「📋 任务运行情况」（每个账号跑到哪一步、
                                最后日志多久前、连续几轮没变），再关该账号的浏览器。
                                治「日志一直在刷、但一点进展都没有」的账号 —— 按静默时长永远等不到它。
 可选 SC_CLOSE_DELAY           账号报「全部完成」后等多少秒再关浏览器（默认 20；0=立刻关）。
                                留这 20 秒是为了让脚本把 finish()/状态落盘/「本轮结束」
                                这条尾巴跑完，否则轮次忙标记会一直停在「忙」。

  扩展更新走两段式（v0.82 起）：
    ① 进程一启动：直接去 GitHub（走加速站）取最新脚本猫扩展，解包到本地固定目录
       （SC_EXT_DIR 或 /app/extensions/scriptcat），不读浏览器、不跟浏览器比对；
    ② 浏览器起来、任务开始前：逐账号比「浏览器已装版本 vs 本地目录版本」，
       一致 → 继续检查用户脚本更新 → 放行任务；不一致 → reload 扩展（不重启浏览器）。

   命令行维护参数（面板正常运行时不带参数，行为完全不变）
     python3 zy.py --update-script    手动把签到脚本更新到源站最新版
                                      （浏览器没在跑会临时拉起，完成后自动关闭）
     python3 zy.py --update-ext       手动把脚本猫扩展对齐到线上最新版
                                      （先刷本地目录：GitHub 加速站下载解包；
                                        再逐账号 reload 对齐，不重启浏览器）
     python3 zy.py --install-script   重新安装/修复扩展 + 脚本 + Cookie 授权
     python3 zy.py --script-status    查看各账号已装脚本版本

   ⚠️ 自动部署/更新依赖同目录的 sc_deploy.py（上传 zy.py 时请一并上传）。
      缺这个文件时会退回旧行为（只靠 --load-extension + 模板），不会中断任务。

   脚本猫日志采集开关 SC_LOG_CAPTURE / SC_LOG_POLL / SC_LOG_BASELINE
                          （默认开启、30 秒轮询、all=连上后先倾倒「本次任务启动以来」
                          的全部日志，避免部署慢的新账号漏掉首次计划/排程日志；
                          改 now=仅收采集器挂载之后的新日志）在脚本顶部常量中修改。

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

脚本猫扩展经 --load-extension 自动加载（账号 profile 已引用脚本猫解压扩展时跳过）；
「脚本猫-微软积分商城签到脚本」不再依赖模板手工预装 —— 新加的用户第一次跑任务时，
本脚本会调用同目录 sc_deploy.py，通过 CDP 自动完成：装扩展 → 开「允许用户脚本」
→ 装 Gitea raw 最新脚本并启用 → 开「静默更新」→ 写 Cookie 永久授权（全程无 GUI 点击）。
旧账号（模板 _template 克隆出来的）已经自带脚本时，这一步只做「确保启用 + 补授权」，不会重复安装。
"""

# 项目版本号：与根目录 microsoft-rewards.user.js 的 @version / CHANGELOG 保持一致。
# 部署到容器后可用 `python3 zy.py --version` 或看启动日志首行核对是不是同一份。
# 发版时与 JS @version 一起 bump；仅 py 侧修复时也可单独 bump（如本次 1.1.0：JS 仍为 1.0.9）。
# 改完记得同步文件第 3 行的 `# @version`（tools/version_sync.py 会自动对齐）。
__version__ = "1.2.45"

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
import concurrent.futures
import urllib.error
import urllib.request
import http.server
import subprocess
import shlex
import sqlite3
import logging
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta

# ==============================
# 🔧 图形界面显示（朱雀镜像 = 原生 Wayland / sway + wayvnc + noVNC）
#    镜像已在 entrypoint 中设置 WAYLAND_DISPLAY / XDG_RUNTIME_DIR，
#    浏览器通过 --ozone-platform=wayland 原生渲染，无需 X11 DISPLAY。
# ==============================

# ── 朱雀面板通知 ────────────────────────────────────────────────────────────
# 面板执行任务时会注入 PYTHONPATH 并生成 helpers/notify.py，直接 `from notify import send`
# 即走面板里配置的通知渠道（钉钉/企微/飞书等都在面板维护），本脚本不再写死 webhook。
# 未注入时主动探测常见 helpers 路径；仍找不到就只打日志，绝不拖垮任务。
_PANEL_NOTIFY = None
try:
    from notify import send as _PANEL_NOTIFY
except ImportError:
    try:
        for _p in ("/app/data/helpers", "/data/helpers"):
            if _p not in sys.path and os.path.isdir(_p):
                sys.path.append(_p)
        from notify import send as _PANEL_NOTIFY
    except ImportError:
        pass

NOTIFY_SOURCE = "朱雀面板通知" if _PANEL_NOTIFY else "仅日志（面板未注入 notify）"


def send(title, content):
    """统一走朱雀面板通知；任何异常只打日志，不影响签到任务。"""
    if _PANEL_NOTIFY is None:
        print(f"[通知] {title}\n{content}")
        return
    try:
        _PANEL_NOTIFY(title, content)
    except Exception as e:
        print(f"[通知] {title}（面板通知异常: {e}）")


# 日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
logger = logging.getLogger()

# 脚本内部参数（一般无需修改；可用朱雀任务级环境变量覆盖）
CHROME_USER_DATA_BASE = os.getenv("ZHUQUE_CHROME_USER_DATA", "/data/profiles")
STATE_FILE = os.getenv("ZHUQUE_STATE_FILE", "/app/data/chrome-browser-state.json")
# 历史兼容，**不参与任何判断**：v1.1.7 起任务收尾一律关闭浏览器（见 main() 的 finally），
# 这个值只在启动日志里回显，留着是免得看日志的人以为它还能控制收尾。
CLOSE_AFTER = True
# 🧪 初始化模式（BING_INIT_ACCOUNTS）跑完之后的浏览器去留：
#   1 / 不设 = 登录向导全部过完之后关掉浏览器 + 拆桌面（默认：登完就收工，cookie 已落盘不会丢）
#   0       = 一直保持运行（想在 noVNC 里反复核对就设 0）
# 只对初始化模式生效；有账号 / 站点没过时一律不关（关了还得重开重登）。
# 正常签到流程不受这个值影响（那条路收尾本来就关）。
INIT_CLOSE_BROWSER = str(os.getenv("BING_INIT_CLOSE", "1")).strip().lower() in ("1", "true", "yes", "on")
RANDOM_DELAY = 0            # 任务开始时随机延迟上限秒数（0=不延迟）

# ⏰ 运行时段（把「脚本猫」里的时间段配置搬到这里，没进时段就不启动浏览器，省资源）
# 取值：具体时段 "08:00-11:00"；预设 morning/afternoon/evening/night/allday；
#       可逗号分隔多段，如 "morning,evening" 或 "08:00-11:00,14:00-17:00"；留空=不限制（一直可跑）
# 默认与脚本的 Config.winTime 保持一致（09:00-23:00）：两边不一致时，脚本会在
# 窗口外打「🌙 当前不在运行时段」空转，而本脚本还在等它干活（2026-11-23 实证）。
RUN_WINDOW = os.getenv("RUN_WINDOW", "09:00-23:00").strip()
# 不在时段内时怎么办：
#   auto（默认）今天还没到窗口 → 等到窗口开始；今天的窗口已经过完 → 直接结束，绝不越过窗口末点
#   wait        不在窗口内就等到下一段（含跨天），旧行为
#   skip        不在窗口内就直接结束
RUN_WINDOW_MISSED = os.getenv("RUN_WINDOW_MISSED", "auto").strip().lower()
# 收工时间：所有任务到这个点必须结束（关浏览器）。zy.py 按「开机 → 收工」算运行时长。
# 留空（默认）= 取 RUN_WINDOW 最后一段的末点（09:00-23:00 → 23:00）；
# 想更早收工才需要显式配，如 RUN_DEADLINE=21:00。
RUN_DEADLINE = os.getenv("RUN_DEADLINE", "").strip()
# 最短可用运行时长（默认 10800=180 分钟）：开机后至少要给「脚本猫」留这么久，才值得开机。
# 设为 3 小时而不是 1.5 小时：搜索是每日硬配额（PC 约 50 次、一次 1~2 分钟，合计 1~1.5 小时），
# 加上阅读/活动卡片，1.5 小时根本压不进去，会在 18:00 被直接截断。
# 它是「开不开机」的门槛，不是「跑多久」的承诺 —— 收工时间永远不动：
#   ① 摇号上限收紧到「收工 - 最短时长」，正常不会摇到窗口末尾；
#   ② 不在窗口内但距收工还够，照样启动（能跑多少算多少）；
#   ③ 距收工不够这个数就不启动（跑了也完不成）；
#   ④ 真的开机太晚，跑到收工就关；允许顺延时也绝不越过当天 0 点（见 RUN_LATE_EXTEND）。
# 设 0 = 不设门槛（多晚都开机，到点就关）。
RUN_MIN_SECONDS = int(os.getenv("RUN_MIN_SECONDS", "10800"))
# 脚本一轮的硬上限（30 分钟预算 + 20 分钟收尾 = 50 分钟；脚本侧 ROUND_HARD_LIMIT）。
# 收工时刻必须晚于最后一次「每 30 分钟唤醒」至少这么久，否则那一轮必被掐断 —— 用来在日志里提前预警。
# 脚本 2026-11-24 起 cron 由 20 分钟改为 30 分钟、单轮预算 20→30 分钟，这里同步 2400→3000。
SCRIPT_ROUND_MIN_SECONDS = int(os.getenv("SCRIPT_ROUND_MIN_SECONDS", "3000"))
# 启动偏晚（现在距收工不足一轮 RUN_MIN_SECONDS）时怎么办：
#   1（默认）不再直接放弃启动，也不再死守收工时刻；把收工从「现在」顺延一整轮
#     （now + RUN_MIN_SECONDS），让脚本猫有足够时间把今天该跑的跑完，跑完再结束。
#     ⚠ 顺延硬上限 = 当天 23:59：任务绝不允许排到 0 点之后（用户要求 2026-11-22）。
#     截断后连 10 分钟都不到就不再启动 —— 跑也跑不出结果。
#   0 旧行为：来不及跑完就不启动浏览器（下午才起来时会整天一个任务都不跑）。
RUN_LATE_EXTEND = os.getenv("RUN_LATE_EXTEND", "1").strip().lower() not in ("0", "false", "no", "off")
# 到收工时间时，若「脚本猫」还没报「全部完成」，再宽限多少秒收尾。
# 默认 0 = 准点收工：到 18:00 立刻关浏览器，不为「差几分钟」往后拖。
RUN_GRACE_SECONDS = int(os.getenv("RUN_GRACE_SECONDS", "0"))
# 等待开机期间「距开机还有多久」的心跳日志间隔（秒）。默认 3600=1 小时一条。
# 原来是固定 600 秒，9:00 拉起、14:50 开机的话一天要刷 30 多条，把真正有用的日志顶掉了。
# 想更安静可设 7200，想看细一点可设 600。
RUN_WAIT_LOG_SECONDS = max(60, int(os.getenv("RUN_WAIT_LOG_SECONDS", "3600")))
# 浏览器启动重试：拉起后观察 LAUNCH_CHECK_SECONDS 秒，秒退则重试，最多 LAUNCH_ATTEMPTS 次
LAUNCH_ATTEMPTS = int(os.getenv("LAUNCH_ATTEMPTS", "3"))
LAUNCH_CHECK_SECONDS = float(os.getenv("LAUNCH_CHECK_SECONDS", "6"))
# 开机时刻是否在 RUN_WINDOW 内随机。
# 默认 1：面板每天 9:00 只拉起一次，由本脚本在 RUN_WINDOW（09:00-15:00）内随机挑开机时刻，
# 到点才真正启动浏览器（等待期间只占一个空闲进程）。设 0 = 一起来就开浏览器、不随机。
RUN_START_RANDOM = os.getenv("RUN_START_RANDOM", "1").strip().lower() not in ("0", "false", "no", "off")
# 随机开机时刻落盘（同一天只摇一次，面板重启任务不会重新摇号）
RUN_START_STATE = os.getenv("RUN_START_STATE", "/app/data/zy-run-start.json")
# 账号独立启动（默认 1）：面板早于 ACCOUNT_STAGGER_BEFORE_HHMM 拉起 zy.py 时，
# 5 个账号的开机时刻在 RUN_WINDOW 内「一把摇好」，之后各自到点启动自己的浏览器 ——
# 五个账号真正错开，而不是串行等前一个跑完再启下一个。
# 0 = 旧行为：全账号共用一个开机时刻、同时上线。
# 每个账号的时刻同样落盘（同一天重启沿用，不会重摇）。
ACCOUNT_STAGGER_START = os.getenv("ACCOUNT_STAGGER_START", "1").strip().lower() not in ("0", "false", "no", "off")
# 账号独立启动的生效截止时刻（默认 14:00，按面板拉起本脚本的时刻判断）：
#   拉起时刻 < 该点 → 账号独立启动（各账号摇各自开机时刻，错峰上线）；
#   拉起时刻 ≥ 该点 → 五个账号一起启动，抢时间把今天任务跑完（任务顺序仍由脚本 🎲 随机）。
# 留空 = 全天都启用账号独立启动。
ACCOUNT_STAGGER_BEFORE_HHMM = os.getenv("ACCOUNT_STAGGER_BEFORE_HHMM", "14:00").strip()
# 账号开机时刻散布窗口（分钟，默认 180=3 小时）：把可用开机区间压到
# 「最早时刻 ~ 最早时刻+该值」，5 个账号的时刻一次性摇好、全落在这段内，再各自到点启动。
# 注意这不是「每个账号间隔 3 小时」—— 5 个时刻是在同一段内各自随机分配的。
# 0 = 不压缩，用整个 [lo, hi] 区间散布（窗口很长时最后账号会很晚才起）。
ACCOUNT_STAGGER_SPREAD_MIN = int(os.getenv("ACCOUNT_STAGGER_SPREAD_MIN", "180"))
# 相邻账号开机时刻的最小间隔（秒，默认 240=4 分钟）：
#   启动流程是串行的（等时刻 → 启浏览器 → 部署脚本猫 → 查登录），一台账号从开机到
#   处理完要 40~70 秒（登录检查超时 90 秒）。摇完号强制拉开这个间隔，排在后面的账号
#   才不会被前一台的流水线拖后（1.2.30 实测：dehongliu 12:27 被 long 12:31 的等待整段跳过）。
#   0 = 不强制（各账号独立摇号，间隔可能只有几十秒）。
ACCOUNT_STAGGER_MIN_GAP_SEC = int(os.getenv("ACCOUNT_STAGGER_MIN_GAP_SEC", "240"))
# 任务计划文件（供「脚本猫」读取：开机时刻 + 收工时刻，它在区间内二次随机执行）
RUN_PLAN_FILES = ["/app/data/zy-run-plan.json", "/usr/share/novnc/zy-run-plan.json"]
# 计划读取接口的候选端口：用与 noVNC/GUI 不同的独立端口，彻底避开 8080 上的
# websockify。这样自建接口永远不会抢 GUI 的页面端口，「让位给 websockify」那套
# 逻辑也就不再触发（仍保留作兜底）。改这里时要同步改 zy.js 的 PLAN_DEFAULT_URLS /
# PORT_TABLE_URLS 和 Config.planUrl 默认值。
PLAN_HTTP_PORTS = [int(x) for x in os.getenv("RUN_PLAN_PORTS", "47831,47832,47833").split(",") if x.strip()]
_PLAN_HTTP_TEXT = ""      # 接口当前返回的计划内容（write_run_plan 时刷新）
_PLAN_HTTP_PORT = 0       # 已经起来的端口（0=没起）
# 自建接口的 server 对象：拉起 noVNC 桌面时若它正占着 noVNC 端口（8080），
# 必须主动关掉让位给 websockify，否则 /vnc.html 404 → GUI 打不开。
_PLAN_HTTP_SERVER = None
# 是否曾为桌面让出过 noVNC 端口：桌面停止（websockify 关闭）后要把自建接口挂回去，
# 否则 8080 空着，脚本猫读不到端口映射/计划。
_PLAN_HTTP_YIELDED = False
# gui 模式「复用桌面」分支里修复 noVNC（stop→start）最多尝试一次，
# 否则四个账号依次进分支会把刚拉起的窗口反复杀掉。
_NOVNC_REPAIR_DONE = False

# ── 账号 → CDP 端口 映射（让脚本猫「认领自己那台浏览器」）─────────────────
# 为什么不靠 localStorage：脚本猫这套脚本是 @crontab 后台脚本，容器里没有注入
# 页面上下文（2026-11-20 四小时日志里「🖥️ 页面上下文已加载」出现 0 次），
# 于是 zy.py 写进去的 __mp_cdp_port 没人读。
# 后台脚本唯一拿得到的自身身份是「自己的 cookie」：每个 profile 的 MUID 不同，
# 所以这里把「MUID → 端口」吐出去，脚本猫按自己的 MUID 认领端口，不依赖页面注入。
# 端口表落盘位置：无头模式靠本进程的只读接口读 /app/data 这份；
# GUI 模式没有自建接口，靠 websockify 静态目录（/usr/share/novnc）那份。
PORT_MAP_FILES = [p for p in (
    os.getenv("PORT_MAP_FILE", "/app/data/zy-ports.json"),
    "/usr/share/novnc/zy-ports.json",
) if p]
_PORT_MAP = {}
# 本轮实际收工时刻（epoch 毫秒），随端口表一起发给脚本。
# 脚本靠它接管「运行时段」：容器里开机/收工由本脚本决定，面板的
# Config.winTime 只是它脱离容器单独用时的兜底。
_RUN_UNTIL_MS = 0
_PORT_MAP_TEXT = ""
_PORT_MAP_LOCK = threading.Lock()
# 账号名 → 该账号当日搜索词文件内容（JSON 文本）；"_default" 是取不到账号名时的兜底
_HOTWORDS_TEXT = {"_default": ""}
# 邮箱（小写）→ 账号名。**取词的唯一可靠键**：
# 账号名 = 用户目录名（long/marvin），改目录名、脚本本地记错都会对不上，
# 邮箱是 BING_ACCOUNTS 里登录比对用的那个，两端都能拿到，不会串号。
_HOTWORDS_EMAIL = {}


class _PlanHandler(http.server.BaseHTTPRequestHandler):
    """极小只读接口：只认 /zy-run-plan.json 和 /zy-ports.json，其它一律 404。

    脚本猫没有文件权限，只能走 HTTP；这个接口挂在独立端口（默认 47831），
    与 GUI 的 8080 隔离，不依赖桌面是否启动。"""

    def _serve(self, with_body: bool):
        path = (self.path or "").split("?")[0].rstrip("/")
        if path in ("/zy-run-plan.json", "/zy-run-plan"):
            body = (_PLAN_HTTP_TEXT or "").encode("utf-8")
        elif path in ("/zy-ports.json", "/zy-ports"):
            body = (_PORT_MAP_TEXT or "").encode("utf-8")
        elif path in ("/zy-hotwords.json", "/zy-hotwords"):
            # ?email=<邮箱> 优先（唯一可靠），其次 ?name=<账号名>（老脚本/兼容），
            # 都没有或没命中 → 兜底池（带 fallback 标记，脚本据此区分「自己的」还是「别人的」）
            q = parse_qs(urlparse(self.path or "").query)
            email = (q.get("email") or [""])[0].strip().lower()
            name = (q.get("name") or [""])[0].strip()
            # 两个参数都先当邮箱查一次：脚本按邮箱请求，手工用 ?name=<邮箱> 验证也能命中
            key = (_HOTWORDS_EMAIL.get(email) or _HOTWORDS_EMAIL.get(name.lower())
                   or name or email)
            body = (_HOTWORDS_TEXT.get(key) or _HOTWORDS_TEXT.get("_default") or "").encode("utf-8")
        else:
            self.send_error(404, "Not Found")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if with_body:
            try:
                self.wfile.write(body)
            except Exception:
                pass

    def do_GET(self):
        self._serve(True)

    def do_HEAD(self):
        self._serve(False)

    def log_message(self, *args):
        pass            # 每 10 分钟一次敲门，不刷日志

CDP_BASE_PORT = 9222        # CDP 调试起始端口（每个账号依次 +1；设 0 关闭 CDP，跳过登录检查）
CHROME_BIN = os.getenv("CHROME_BIN", "")  # Chromium 可执行文件路径（留空自动探测）

# 🧩 脚本猫扩展 + 签到脚本的自动部署（同目录 sc_deploy.py）
HERE = os.path.dirname(os.path.abspath(__file__))        # 本脚本所在目录（sc_deploy.py 也在这里）
# 新加账号（profile 里还没有脚本猫/脚本）时，浏览器起来后自动装扩展、装源站最新脚本、
# 开「允许用户脚本」「静默更新」并写 Cookie 永久授权，不需要再手工点。
SC_AUTO_DEPLOY = os.getenv("SC_AUTO_DEPLOY", "1").strip().lower() not in ("0", "false", "no", "off")
SC_SCRIPT_ID = os.getenv("SC_SCRIPT_ID", "6006")        # 兼容保留；脚本来源固定为 Gitea raw
SC_SCRIPT_NAME = os.getenv("SC_SCRIPT_NAME", "微软积分")  # 已装脚本名片段
SC_EXT_DIR = os.getenv("SC_EXT_DIR", "")                # 脚本猫解包扩展目录（留空自动探测）
# 任务开跑前校准版本（默认开）。注意时机：浏览器刚起来时**不**做，等脚本猫首轮心跳
# 到了（脚本已加载、任务还没开跑）再统一做一次，避免刚启动就 reload 打断初始化。
SC_AUTO_UPDATE = os.getenv("SC_AUTO_UPDATE", "1").strip().lower() not in ("0", "false", "no", "off")
# 部署后立即把该账号的脚本对齐源站最新（默认开；受 SC_AUTO_UPDATE 总闸约束）。
# 不这么做的话：profile 里留着上一版脚本 + 部署时开了「静默更新」+ 脚本自带 @updateURL
# → 脚本猫会在运行中自己升级，升级后 cron 不重新注册，该账号就彻底静默。
# 2026-12-09 dehongliu：11:48 带 v1.3.16 起跑 → 12:32 脚本猫自己升到 v1.3.18 →
# 之后 74 分钟零日志，直到静默止损才被抓到。部署后立刻对齐就没有可升的版本了。
SC_DEPLOY_UPDATE = os.getenv("SC_DEPLOY_UPDATE", "1").strip().lower() not in ("0", "false", "no", "off")
# 装好/更新完脚本后主动踢一脚：让脚本猫「立即运行」这个脚本一次（默认开）。
# 脚本是 @crontab 脚本，正常 30 分钟唤醒一次；但 2026-12-09 实跑里两个账号的浏览器从
# 11:47/13:44 起就一直没被 cron 敲过门（4 小时里唯一的脚本日志是脚本猫自己的
# install success / silent update script），签到一次都没跑。用脚本猫自己的
# 「立即运行」通道踢一脚，就能把「等下一次 cron」变成「现在就跑」，也让静默止损
# 真正能救回来（只 reload 扩展并不发起执行）。
SC_KICK = os.getenv("SC_KICK", "1").strip().lower() not in ("0", "false", "no", "off")
# 同上，顺带校准脚本猫扩展插件本身（磁盘解包目录有新版本就 reload；商店版点一次更新）
SC_EXT_UPDATE = os.getenv("SC_EXT_UPDATE", "1").strip().lower() not in ("0", "false", "no", "off")
# 已废弃：v0.81 起不再等「脚本猫首轮心跳」（实测白等 30~100 秒）。
# 变量保留只为不打断既有 .env；读进来的值不再参与任何判断。
SC_CALIB_WAIT_SEC = int(os.getenv("SC_CALIB_WAIT_SEC", "180") or 180)
# 校准前等「正在跑的那一轮跑完」的上限秒数：校准会重建后台上下文，
# 中途插进去会把那一轮掐断（线上 20:45 long 那轮就是这么丢的）
SC_CALIB_ROUND_WAIT = int(os.getenv("SC_CALIB_ROUND_WAIT", "300") or 300)

# ── 任务开关（BING_TASKS）────────────────────────────────────────────────
# 一个 JSON 环境变量管住脚本里的全部 Tasks.*：
#     BING_TASKS={"sign":true,"read":true,"search":true,"edge":true,"intlDaily":false}
# 为什么放到面板：UserConfig 的 default 只在「从来没有存过值」时生效，老 profile 的
# GM 存储里早就写死了 true/false，改 default 一辈子不生效（Edge 连签就是这么被 v1.3.8
# 写死成 false 的）。面板一处改动 → 端口表 tasks 字段 → 每个账号的脚本猫各自应用，
# 多账号同时生效，也不用逐个进浏览器点。
TASK_SWITCH_KEYS = {
    "sign": "签到", "read": "阅读", "promos": "活动卡片", "quiz": "Quiz", "search": "搜索",
    "edge": "Edge 连签", "desktopWeekly": "桌面专属", "monthly": "月度计划",
    "claimPoints": "领分", "intlDaily": "国际版每日活动",
}
_TASK_ON = ("1", "true", "on", "yes", "y", "开", "开启", "是")
_TASK_OFF = ("0", "false", "off", "no", "n", "关", "关闭", "否")


def _parse_task_switches(raw):
    """BING_TASKS=JSON → {"edge": True, ...}（键名去掉可选的 Tasks. 前缀）。

    空 / 非法 / 不是对象 → 返回 {}，表示「本次不干预」：脚本继续用自己存着的开关，
    绝不因为面板少配一项就把所有任务关掉。
    """
    txt = str(raw or "").strip()
    if not txt:
        return {}
    try:
        obj = json.loads(txt)
    except Exception as e:
        logger.warning(f"⚠️ BING_TASKS 不是合法 JSON（{e}），本次不干预任务开关：{txt[:150]}")
        return {}
    if not isinstance(obj, dict):
        logger.warning(f"⚠️ BING_TASKS 要写成 JSON 对象，收到 {type(obj).__name__}，本次不干预")
        return {}
    out, unknown, bad = {}, [], []
    for k, v in obj.items():
        key = str(k).strip().replace("Tasks.", "")
        if key not in TASK_SWITCH_KEYS:
            unknown.append(str(k))
            continue
        if isinstance(v, bool):
            on = v
        else:
            s = str(v).strip().lower()
            if s in _TASK_ON:
                on = True
            elif s in _TASK_OFF:
                on = False
            else:
                bad.append(f"{k}={v!r}")
                continue
        out[key] = on
    if unknown:
        logger.warning(f"⚠️ BING_TASKS 里有不认识的键（已忽略）：{', '.join(unknown)}"
                       f"；可用：{', '.join(TASK_SWITCH_KEYS)}")
    if bad:
        logger.warning(f"⚠️ BING_TASKS 里这些值看不懂（已忽略）：{', '.join(bad)}")
    return out


TASK_SWITCHES = _parse_task_switches(os.getenv("BING_TASKS", ""))

# 🖥️ 显示模式（默认无头浏览器省资源；检测未登录时按需拉起 noVNC 桌面让用户登录）
# HEADLESS_MODE: auto(默认) / always(永远无头) / gui(始终带界面)
HEADLESS_MODE = os.getenv("HEADLESS_MODE", "auto").lower()
DESKTOP_ENABLE = os.getenv("DESKTOP_ENABLE", "1") in ("1", "true", "yes", "on")
DESKTOP_SCRIPT = os.getenv("DESKTOP_SCRIPT", "/usr/local/bin/desktop.sh")  # 桌面启停脚本
LUMEN_URL = os.getenv("LUMEN_URL", "http://<主机>:8080/vnc.html")  # noVNC 桌面访问地址提示
DESKTOP_SETTLE = 8              # 拉起桌面后等待秒数（等 labwc + chromium 就绪）
GUI_READY_TIMEOUT = int(os.getenv("GUI_READY_TIMEOUT", "45"))  # 等待 GUI 浏览器 CDP 就绪的最长秒数（首次启动 profile 较慢）
# GUI 窗口兜底：桌面脚本（desktop.sh 的 autostart / start-windows）是黑盒，它没执行
# /tmp/gui-browser-cmds/*.sh 时，脚本只能干等到超时再静默回退无头。这里改成：
# 先留 GUI_AUTOSTART_WAIT 秒让桌面自己拉，没起来就自己 sh 执行窗口命令，再不行换 X11 重试。
GUI_AUTOSTART_WAIT = int(os.getenv("GUI_AUTOSTART_WAIT", "12"))        # 留给桌面 autostart 自己拉窗口的秒数
GUI_X11_RETRY_TIMEOUT = int(os.getenv("GUI_X11_RETRY_TIMEOUT", "20"))  # Wayland 无窗口且存在 DISPLAY 时换 X11 重试的秒数
_TERMINATED = False             # 收到 SIGTERM（面板停止任务）置 True，强制走 finally 清理浏览器
_INIT_MODE_ACTIVE = False       # BING_INIT_ACCOUNTS 模式：收尾时保留浏览器与桌面，不做兜底清理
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
# all(默认)=连上后先倾倒「脚本运行开始时刻(_SCRIPT_START_TS)」以来的日志，再只收新日志。
#   为什么默认 all：账号是串行部署+挂载的，靠后的账号（尤其新加的）部署最慢，
#   它「装扩展→装脚本→重载→首次认领端口→首次生成计划」的日志全打在采集器挂载之前；
#   用 now 会把这段整段丢掉 → 表现为「新账号看不到 📋计划/🎲排程」。
#   倾倒起点是本次进程启动时刻，不会混入跨天/上次手动跑的历史日志，安全。
# now=只输出采集器挂载之后的新日志（旧行为，可能漏掉部署慢账号的首次计划日志）。
# （朱雀面板「环境变量」页添加 SC_LOG_BASELINE=now / all 可覆盖）
SC_LOG_BASELINE = os.getenv("SC_LOG_BASELINE", "all").lower()
# 前台隐藏「每次唤醒一条 exec script complete」空敲门日志：无信息量、纯刷屏
# （v1.0.0 起是每 20 分钟一条，仍属噪声）。
# 只影响 print，不影响日志采集、脚本脚印判定、任务完成判定（那些都在打印点之前）。
# 想恢复显示：面板环境变量里设 SC_HIDE_HEARTBEAT=0
SC_HIDE_HEARTBEAT = os.getenv("SC_HIDE_HEARTBEAT", "1").lower() in ("1", "true", "yes", "on")
_SCRIPT_START_TS = int(time.time() * 1000)   # 脚本运行开始时刻（baseline=all 时作为日志游标起点）

# 🚨 账号脚本「完全没跑」告警：浏览器已启动、但宽限期内一条用户脚本日志都没有 → 单独告警
# 心跳本身由 xf.js 每轮结束发 [QLREPORT-MSG]（zy.py 按账号名发通知）；这里是它的兜底——
# 脚本根本没运行时连心跳都发不出，只能由日志采集侧发现「零脚印」。
ALERT_NO_RUN = os.getenv("ALERT_NO_RUN", "1") in ("1", "true", "yes", "on")
# 宽限期（分钟）：浏览器启动后多久还没任何脚本日志就告警。
# 为什么是 50：脚本按 @crontab 每 30 分钟唤醒一次，浏览器起来后第一轮
# 最多要等 30 分钟，再叠加轮内错峰 0~5 分钟，静默上限约 35 分钟 —— 宽限期必须大于它，
# 否则每个账号第一轮都会误报「脚本未运行」。原 40 是按 20 分钟节拍定的，换 30 分钟后
# 只剩 5 分钟余量，后台定时器一延迟就会误报，故抬到 50（留 15 分钟余量）。
NO_RUN_GRACE_MIN = int(os.getenv("NO_RUN_GRACE_MIN", "50"))
# 快速自愈宽限（秒，v1.2.44）：部署时已经用「立即运行」踢过一脚，脚本正常几秒内
# 必出日志。过了这么久还零脚印就别等 50 分钟 —— 直接进入分阶段自愈
# （补踢 → reload 扩展 → 重启浏览器）。2026-12-15 long 就是沙箱握手失败后
# 静默挂了一下午，日志采集侧还看不到那几条无脚本名的内部错误。
SC_NORUN_GRACE_SEC = int(os.getenv("SC_NORUN_GRACE_SEC", "45") or 45)
SC_NORUN_REPAIR = os.getenv("SC_NORUN_REPAIR", "1") in ("1", "true", "yes", "on")
# 脚本「跑到一半停摆」阈值（分钟）。按 30 分钟节拍定：一轮结束后
# 到下一轮开跑之间，正常情况下最长静默 ≈ 30 分钟（等 cron）+ 5 分钟（错峰）= 35 分钟。
# 原来 40 分钟是按 20 分钟节拍定的，换 30 分钟节拍后会把正常的轮间空窗判成停摆，
# 触发没必要的修复（reload 扩展会把正在跑的那一轮掐断），所以抬到 50。
STALL_ALERT_MIN = int(os.getenv("STALL_ALERT_MIN", "50"))
# 复用前校验：浏览器连续运行超过这么多小时就关掉重起。
# 为什么要有：跨天/上次崩溃残留的浏览器会被「已在运行，沿用」，可它的登录态、
# 扩展后台、cron 挂载都可能已经烂掉（线上 joe 就是沿用了一个陈旧实例，脚本认领
# 到端口却读不到登录态，整轮白跑）。与其猜它还能不能用，不如过了寿命就重建。
BROWSER_MAX_AGE_HOURS = float(os.getenv("BROWSER_MAX_AGE_HOURS", "6") or 6)
# 脚本报「全部完成」后，等这么多秒再关该账号浏览器。
# 为什么要等：QLREPORT-END 打在每轮汇总里，紧接着还有 finish()/状态落盘/「本轮结束」
# 日志；立刻关浏览器会把这段尾巴切掉，还让 zy.py 的轮次忙标记停在「忙」。
SC_CLOSE_DELAY = int(os.getenv("SC_CLOSE_DELAY", "20") or 20)
# 账号自己任务完成就关它的浏览器（默认开）。这是「不等到收工」的关键：
# 每个账号独立关闭，全部关掉后主循环提前结束，不必挂到收工时刻。
# 设 0 = 单账号完成时不立刻关（留到全部完成后的收尾），排查用。
SC_CLOSE_ON_DONE = os.getenv("SC_CLOSE_ON_DONE", "1").strip().lower() not in ("0", "false", "no", "off")
# 账号连续多少分钟「一条脚本日志都没有」就直接关掉它的浏览器（省内存/省 CPU）。
# 默认 0 = 关闭这个兜底（不动它，行为与以前一致）。为什么要有：
#   脚本报不出「全部完成」的账号（桌面任务缺 Chrome、国际版活动没下发 hash、
#   Cookie 掉登录……）会一直挂到收工 —— 5 个账号就是 5 个常驻 Chromium。
# 取值要明显大于 STALL_ALERT_MIN（默认 50），否则自动修复还没试完浏览器就被关了。
SC_IDLE_CLOSE_MIN = int(os.getenv("SC_IDLE_CLOSE_MIN", "0") or 0)
# 「有声音但一点没进展」的判定：脚本每轮会打一条汇总（达标 x/y、阅读 a/b、PC a/b、总积分 N），
# 连续这么多轮读数完全一样 → 判定停滞，先打一次运行情况再关浏览器。默认 3 轮（约 1 小时）。
# 为什么单独一个开关：这类账号日志一直在刷（每 20 分钟一轮），按「静默时长」永远等不到；
# 但它其实早就不动了（典型：达标 5/7，差的 2 项是锁卡/国际版没下发，永远补不上）。
# 设 0 = 只按静默时长止损，不按进度判停滞。
SC_STUCK_READS = int(os.getenv("SC_STUCK_READS", "3") or 0)
SC_EXT_ID = "ndcooeababalnlpkfedmmbbbgkljhpjf"  # 脚本猫扩展 ID（Chrome 商店安装版）。仅为额外线索，
#   识别主要靠探测 IndexedDB（不依赖扩展名/ID，扩展猫/改名版同样适用）

# 热搜词生成：已由「脚本猫-微软积分商城签到脚本」（zy.js）直接调用 uapis.cn 接口获取，
# 本地不再生成热搜词文件（如仍需保留可设 True）
GENERATE_HOTBOARD = False   # 是否在启动前生成热搜词文件
HOTBOARD_OUTPUT = os.getenv("ZHUQUE_HOTBOARD_OUTPUT", "/opt/novnc/hotboard_all.json")  # 输出文件（noVNC 静态目录）
HOTBOARD_API = "https://uapis.cn/api/v1/misc/hotboard"   # 默认源；实际抓取走 HOTBOARD_SOURCES
HOTBOARD_PLATFORMS = [
    "bilibili", "acfun", "weibo", "zhihu", "zhihu-daily", "douyin", "kuaishou",
    "douban-movie", "douban-group", "tieba", "hupu", "ngabbs",
    "v2ex", "52pojie", "coolapk", "baidu", "thepaper", "toutiao",
    "qq-news", "sina", "sina-news", "netease-news", "huxiu", "ifanr", "sspai",
    "ithome", "ithome-xijiayi", "juejin", "jianshu", "guokr", "36kr", "51cto",
    "csdn", "nodeseek", "hellogithub", "lol", "genshin", "honkai", "starrail",
    "weread", "weatheralarm", "earthquake", "history"
]
# 抓取节流：uapis.cn 按出口 IP 计数，以前 12 并发把 44 个请求一次打过去，
# 实测必撞 429「请求过于频繁」，之后十几分钟内一个平台都不返回。
# 现在只抓 16 个（白名单平台优先），3 并发 + 随机间隔，总量降一个数量级。
HOTBOARD_MAX_PLATFORMS = max(6, min(44, int(os.getenv("HOTBOARD_MAX_PLATFORMS", "16") or 16)))
HOTBOARD_WORKERS = max(1, min(8, int(os.getenv("HOTBOARD_WORKERS", "3") or 3)))
HOTBOARD_TIMEOUT = max(3, min(30, int(os.getenv("HOTBOARD_TIMEOUT", "8") or 8)))
# 多源依次尝试的总时限：全挂也不能把启动卡住（AI 和浏览器还在后面排队）
HOTBOARD_DEADLINE = max(10, min(180, int(os.getenv("HOTBOARD_DEADLINE", "45") or 45)))
# 攒到这么多词就够 AI 生成了，后面的备用源不必再试
HOTBOARD_ENOUGH = max(30, min(400, int(os.getenv("HOTBOARD_ENOUGH", "80") or 80)))
HOTBOARD_CLEAN_PATTERN = re.compile(r'[^\u4e00-\u9fa5a-zA-Z0-9]')
HOTBOARD_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
# 「实体词」平台：实测 44 个榜单，绝大多数标题都是长句/水贴（「XX官方回应XX」
# 「临时超短趋势楼交流贴」），能直接当搜索词的只有书影音类——标题本身就是片名/书名。
# 豆瓣小组、虎扑、NGA、知乎、V2EX 全是帖子体，一个都不能要，宁可直采少几条。
HOTBOARD_CLEAN_PLATFORMS = {
    "douban-movie", "weread", "hellogithub",
}
# 必抓平台：直采来源（书影音）+ 掘金。这几个不受「每轮只抓 16 个」的随机截断，
# 否则 uapis 正常时也可能刚好把掘金摇掉，当天就没有技术圈的热词。
HOTBOARD_MUST_PLATFORMS = set(HOTBOARD_CLEAN_PLATFORMS) | {"juejin"}

# ── 热榜源：按优先级排列，一个源整体不可用（429 / 证书过期 / 改版）就换下一个 ──
# 每个源两种形态：
#   platforms={平台: 该源的参数}   → 多平台源，每个平台一次请求
#   single=平台名                   → 单平台源，一次请求（官方/专题接口）
# 换源是有必要的：uapis.cn 按出口 IP 限流，一旦 429 十几分钟内全挂；
# 60s、codelife、豆瓣、百度各自独立计数，一个挂了立刻换另一个，词就不断。
_HB_60S = {
    "weibo": "weibo", "zhihu": "zhihu", "bilibili": "bili", "douyin": "douyin",
    "baidu": "baidu", "toutiao": "toutiao", "ithome": "ithome", "juejin": "juejin",
    "v2ex": "v2ex", "36kr": "36kr", "hupu": "hupu", "tieba": "tieba",
}
HOTBOARD_SOURCES = [
    {"name": "uapis", "tpl": "https://uapis.cn/api/v1/misc/hotboard?type={p}",
     "platforms": {p: p for p in HOTBOARD_PLATFORMS}},
    {"name": "60s", "tpl": "https://60s.viki.moe/v2/{p}", "platforms": _HB_60S},
    {"name": "codelife", "tpl": "https://api.codelife.cc/api/top/list?lang=cn&id={p}",
     "platforms": {"weibo": "KqndgxeLl9", "zhihu": "mproPpoq6O", "baidu": "Jb0vmloB1G"}},
    # 单平台源：只在多平台源都没给出「实体词」时才用，补上直采的种子
    {"name": "豆瓣热门", "single": "douban-movie", "referer": "https://movie.douban.com/",
     "tpl": "https://movie.douban.com/j/search_subjects?type=movie"
            "&tag=%E7%83%AD%E9%97%A8&page_limit=20&page_start=0"},
    # 掘金：搜索热词接口要客户端签名，拿不到；改抓「分类推荐流」的标题——
    # 后端/前端/AI/工具 各取一页，就是当天技术圈在聊的东西，和热榜等价。
    {"name": "掘金", "single": "juejin", "method": "POST", "referer": "https://juejin.cn/",
     "tpl": "https://api.juejin.cn/recommend_api/v1/article/recommend_cate_feed",
     "tasks": ["6809637769959178254", "6809637767543259144", "6809637773935378440",
               "6809637771511070734"],
     "body": '{"cate_id":"{p}","id_type":2,"client_type":2608,"sort_type":200,'
             '"cursor":"0","limit":20}'},
    {"name": "百度热搜", "single": "baidu", "referer": "https://top.baidu.com/",
     "tpl": "https://top.baidu.com/api/board?platform=wise&tab=realtime"},
    {"name": "IT之家热榜", "single": "ithome", "referer": "https://www.ithome.com/",
     "tpl": "https://m.ithome.com/api/news/newslistpageget?Tag=%E7%83%AD%E6%A6%9C&ot=0"},
    {"name": "B站热门", "single": "bilibili", "referer": "https://www.bilibili.com/",
     "tpl": "https://api.bilibili.com/x/web-interface/popular?ps=30&pn=1"},
]
# 自建/第三方接口（可选）：环境变量 HOTBOARD_APIS 用 ; 或换行分隔多个 URL 模板，
# 模板里用 {p} 表示平台名（与 uapis 同一套命名），没有 {p} 就整条只请求一次。
# 优先级最低——前面全挂了才会用它。
for _i, _u in enumerate([x.strip() for x in
                         re.split(r"[;\n]", os.getenv("HOTBOARD_APIS", "")) if x.strip()]):
    HOTBOARD_SOURCES.append({
        "name": f"自定义{_i + 1}", "tpl": _u,
        "platforms": ({p: p for p in HOTBOARD_PLATFORMS} if "{p}" in _u else {}),
        "single": "" if "{p}" in _u else f"custom{_i + 1}",
    })

# ── 🔤 每日搜索词（热搜抓取 → 直采 + DeepSeek 改写 → 按账号分发）──
# 链路：① 本地并发抓各平台热榜（快、免费、原始标题留在日志里可查）
#       ② 交给 AI 做「挑 + 改」：剔梗词/灾难新闻、压长短标题、按话题链拼追问
#       ③ 直采：从实体词平台的热榜里挑「短、无媒体腔」的词直接用，占 per 的一定比例
#          —— 签到只认「搜到结果」，直采词保证结果率，AI 词保证像人，两者掺着用
#       ④ AI 失败/没额度/超时 → 直接拿清洗后的热搜词兜底，签到不受影响
# 多账号：各账号的词允许重叠，但集合不能完全相同（避免两号搜出同一批词）。
_AI_KEY_ALIAS = {
    "apikey": "api_key", "key": "api_key", "token": "api_key",
    "baseurl": "base_url", "url": "base_url", "endpoint": "base_url",
    "temperature": "temperature", "temp": "temperature",
    "wordsperaccount": "words_per_account", "words": "words_per_account",
    "enable": "enable", "enabled": "enable",
    "platform": "name", "label": "name", "备注": "name",      # 平台名称，纯展示用
}


def _ai_norm_key(k):
    """键名归一：大写/小写、AI_ 前缀、下划线/横线、驼峰 → 同一个规范名。
    AI_MODEL / ai_model / model / Model 都归到 model；apiKey / API_KEY / api_key 都归到 api_key。"""
    key = str(k).strip().lower()
    if key.startswith("ai_"):
        key = key[3:]
    key = key.replace("_", "").replace("-", "").replace(" ", "")
    return _AI_KEY_ALIAS.get(key, key)


def _ai_conf():
    """AI 配置整包：面板里只配一个环境变量 AI_CONFIG（JSON），省得填七八个。"""
    raw = (os.getenv("AI_CONFIG") or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except Exception as e:
        logger.warning(f"⚠️ AI_CONFIG 不是合法 JSON（{e}），已忽略，改用单项环境变量")
        return {}
    if not isinstance(data, dict):
        logger.warning("⚠️ AI_CONFIG 必须是一个 JSON 对象，已忽略")
        return {}
    return {_ai_norm_key(k): v for k, v in data.items()}


def _ai_get(conf, key, env, default, cast=str, lo=None, hi=None):
    """取值优先级：AI_CONFIG > 单项环境变量 > 内置默认。
    两处都配了且不一致时打一行提示，避免「改了没生效」这种排查黑洞。
    conf 的键已过 _ai_norm_key（去下划线），所以除了原始键再查一次归一后的键，
    否则 max_tokens / feed_n / direct_ratio 这类带下划线的键会静默落回默认值。"""
    v_conf = conf.get(key)
    if v_conf is None:
        v_conf = conf.get(_ai_norm_key(key))
    v_env = os.getenv(env)
    if v_conf is not None and str(v_conf).strip() != "":
        if v_env is not None and str(v_env).strip() and str(v_env).strip() != str(v_conf).strip():
            logger.warning(f"⚠️ {env}={v_env} 与 AI_CONFIG.{key}={v_conf} 冲突，以 AI_CONFIG 为准")
        raw = v_conf
    elif v_env is not None and str(v_env).strip() != "":
        raw = v_env
    else:
        raw = default
    try:
        if cast is bool:
            val = str(raw).strip().lower() not in ("0", "false", "no", "off", "n")
        else:
            val = cast(raw)
    except (TypeError, ValueError):
        logger.warning(f"⚠️ {env}={raw!r} 不是合法值，改用默认 {default!r}")
        val = str(default).strip().lower() not in ("0", "false", "no", "off", "n") if cast is bool else cast(default)
    if lo is not None and val < lo:
        val = lo
    if hi is not None and val > hi:
        val = hi
    return val


_AI_CONF = _ai_conf()
AI_CONFIG_USED = bool(_AI_CONF)
AI_HOTWORDS_ENABLE = _ai_get(_AI_CONF, "enable", "AI_HOTWORDS_ENABLE", "1", bool)
AI_API_KEY = str(_ai_get(_AI_CONF, "api_key", "AI_API_KEY", "")).strip()   # key 可放 JSON 里，也可单配
AI_BASE_URL = str(_ai_get(_AI_CONF, "base_url", "AI_BASE_URL", "https://api.deepseek.com")).strip().rstrip("/")
AI_MODEL = str(_ai_get(_AI_CONF, "model", "AI_MODEL", "deepseek-chat")).strip()
AI_TIMEOUT = _ai_get(_AI_CONF, "timeout", "AI_TIMEOUT", "60", int, lo=10)   # 生成上百条要十几秒，别设太短
AI_TEMPERATURE = _ai_get(_AI_CONF, "temperature", "AI_TEMPERATURE", "0.95", float, lo=0.0, hi=2.0)
# 每账号最终拿多少条（= 这个号一天搜几次）。词表由「AI + 直采」凑满这个数。
AI_WORDS_PER_ACCOUNT = _ai_get(_AI_CONF, "words_per_account", "AI_WORDS_PER_ACCOUNT", "30", int, lo=20, hi=200)
# 单次输出上限。推理模型（deepseek-flash 这类）会先写一大段 thinking，
# 预算给少了正文一个字都写不出来（实测 1638 token 全花在思考上，正文 0 字）。
AI_MAX_TOKENS = _ai_get(_AI_CONF, "max_tokens", "AI_MAX_TOKENS", "4000", int, lo=200)
# 撞到 length 截断后放大预算重试一次；8192 是 DeepSeek 单次输出的上限
AI_RETRY_TOKENS = _ai_get(_AI_CONF, "retry_tokens", "AI_RETRY_TOKENS", "8192", int, lo=500)
# 要不要关掉「思考」。auto = 模型名像推理模型（flash / reasoner / r1 …）时先试着关；
# off = 一律带关闭参数；on = 从不带。关不掉也不丢词——见 _ai_hotwords 的预算阶梯。
AI_THINKING = str(_ai_get(_AI_CONF, "thinking", "AI_THINKING", "auto")).strip().lower()
if AI_THINKING not in ("auto", "off", "on"):
    AI_THINKING = "auto"
# 喂给 AI 的素材条数**下限**。实际喂多少由 want 决定：要的词多就自动多喂
# （feed = max(AI_FEED_N, want×0.9)），避免「要 180 条词只给 120 条标题」逼模型瞎编。
# 默认 120：单/双账号时够覆盖当天各平台热点，prompt 又不至于太长。
# 原来 90 条是「按池子顺序切一刀」——池子打散后小平台（掘金/IT之家这类只有几行）经常
# 整块漏掉，AI 出的词就偏成影视八卦。v1.2.23 起由 _stratified_sample() 按平台
# 分层抽：每个平台先保自己的热榜头条，再按平台轮转补齐，小平台不会整块丢。
# 想「不筛选全塞」就调到 320（= 池子上限），池子本身就是全平台原始标题，
# 只剔过下载站用语、长数字型号和超 32 字的长句。
AI_FEED_N = _ai_get(_AI_CONF, "feed_n", "AI_FEED_N", "120", int, lo=20, hi=320)
# 词源冗余倍数：AI 一次要生成「每号配额 × 账号数 × 这个倍数」条候选。
# 1.0 = 刚好够分（每号一条不多），1.4 = 每号保底之后再留 40% 供挑选/去重损耗。
# 按账号数线性放大，而不是写死一个绝对条数——此前默认 240 条对单账号是纯浪费
# （1 个号只用 24 条，却要求模型写 240 条，既慢又容易被截断），对 8 个号又不够。
AI_POOL_RATIO = _ai_get(_AI_CONF, "pool_ratio", "AI_POOL_RATIO", "1.4", float, lo=1.0, hi=4.0)
# 绝对下限（老配置兼容）。0 = 不用，完全按 pool_ratio × 账号数 自适应；
# 非 0 时仍照旧兜一个绝对条数。想固定「每次至少生成 N 条」才需要设它。
AI_POOL_WORDS = _ai_get(_AI_CONF, "pool_words", "AI_POOL_WORDS", "0", int, lo=0, hi=600)


def _ai_provider_list(conf):
    """把 AI_CONFIG 解析成「有序降级链」：前一条出够了就不问后一条。

    写法一（推荐，两级结构）：platforms 数组，一个元素一个平台，顺序即优先级。
    平台内模型从前往后试；key 失效（401/402）这个平台的每条都会失败，
    等于整站跳过，自动落到下一个平台——正合「key 挂了换平台」的直觉：

      "platforms": [
        {"name": "聚合站A",                       # 平台名称，日志里显示它
         "base_url": "https://a.example.com/v1",
         "api_key": "sk-aaa",
         "models": ["deepseek-chat", "deepseek-flash"]},
        {"name": "DeepSeek官方",
         "base_url": "https://api.deepseek.com",
         "api_key": "sk-bbb",
         "models": ["deepseek-chat"]}
      ]

    写法二（平铺，v1.2.16 起兼容）：models 数组，字符串继承顶层 base_url/api_key，
    对象可自带 base_url/api_key/name 换平台：
      "models": ["deepseek-chat", {"model": "qwen-max", "base_url": "...", "api_key": "..."}]
      "models": "deepseek-chat,deepseek-flash"

    "name"（别名 platform / label / 备注）纯展示：日志和诊断里显示「平台名·模型名」；
    顶层写一个 name 可作为平铺字符串项的默认名。不写就只显示模型名。
    models 也可以写成一行逗号串。同一个 (base_url, model) 重复会被去掉，避免白等一轮。
    """
    top_name = str(conf.get("name") or "").strip()
    out, seen = [], set()

    def add(model, base_url, api_key, name):
        model = str(model or "").strip()
        if not model:
            return
        key = (base_url, model)
        if key in seen:
            return
        seen.add(key)
        out.append({"model": model, "base_url": base_url,
                    "api_key": api_key, "name": name})

    # 写法一：platforms 平台分块（先解析，优先级在前）
    plats = conf.get("platforms")
    if isinstance(plats, list):
        for pl in plats:
            if not isinstance(pl, dict):
                continue
            d = {_ai_norm_key(k): v for k, v in pl.items()}
            pbase = str(d.get("base_url") or AI_BASE_URL).rstrip("/")
            pkey = str(d.get("api_key") or AI_API_KEY).strip()
            pname = str(d.get("name") or "").strip()
            ms = d.get("models")
            if isinstance(ms, str):
                ms = [s.strip() for s in ms.split(",") if s.strip()]
            elif not isinstance(ms, list):
                ms = []
            if not ms:
                single = str(d.get("model") or "").strip()
                if single:
                    ms = [single]
            for m in ms:
                add(m, pbase, pkey, pname)

    # 写法二：平铺 models（或 model 本身就是数组/逗号串）
    raw = conf.get("models")
    if not raw:
        m = conf.get("model")
        if isinstance(m, list) or (isinstance(m, str) and "," in m):
            raw = m
    if isinstance(raw, str):
        items = [s.strip() for s in raw.split(",") if s.strip()]
    elif isinstance(raw, list):
        items = list(raw)
    else:
        items = []
    for it in items:
        if isinstance(it, str) and it.strip():
            add(it, AI_BASE_URL, AI_API_KEY, top_name)
        elif isinstance(it, dict):
            d = {_ai_norm_key(k): v for k, v in it.items()}      # 容许 apiKey / baseUrl
            add(d.get("model"),
                str(d.get("base_url") or AI_BASE_URL).rstrip("/"),
                str(d.get("api_key") or AI_API_KEY).strip(),
                str(d.get("name") or top_name).strip())

    if not out:
        add(AI_MODEL, AI_BASE_URL, AI_API_KEY, top_name)
    return out


AI_PROVIDERS = _ai_provider_list(_AI_CONF)
# 预演 --model / --compare 用：临时把整条链替成一条，跑完不用还原配置
AI_PROVIDERS_OVERRIDE = None


def _ai_providers():
    return AI_PROVIDERS_OVERRIDE or AI_PROVIDERS


def _ai_has_key():
    """整条链上有没有可用 key —— platforms 写法把 key 放在平台块里，
    顶层 AI_API_KEY 为空。只看顶层会在启动横幅里误报「未配 key / 不调 AI」，
    而实际生成词时走的是链上那把 key（今天日志就是这样自相矛盾）。"""
    if (AI_API_KEY or "").strip():
        return True
    try:
        return any((p.get("api_key") or "").strip() for p in _ai_providers())
    except Exception:
        return False


def _ai_first_key():
    """链上第一把非空 key，给启动横幅脱敏显示用。"""
    if (AI_API_KEY or "").strip():
        return AI_API_KEY
    try:
        for p in _ai_providers():
            if (p.get("api_key") or "").strip():
                return p["api_key"]
    except Exception:
        pass
    return AI_API_KEY


def _p_label(p):
    """一条通道的显示名：配了 name（平台名称）就「平台名·模型名」，否则只显示模型名。"""
    return f"{p['name']}·{p['model']}" if p.get("name") else p["model"]


AI_MODEL_LABEL = _p_label(AI_PROVIDERS[0])      # 首选通道的显示名，写日志用



# 直采比例：每账号 per 条里，有多少条直接取「筛过的短实体热榜词」。
# 实测：44 个榜单筛下来每天只剩 10~15 条能用的（书影音名为主），所以默认 0.2；
#              调高到 0.3 只会让词池更偏影视书，并不会更「像人」。
# 0   = 全 AI（词好看但约八成搜不到结果）
# 0.2 = 12/60 直采 + 48 AI（默认：结果率有底，主题不会过度集中）
# 0.3 = 18/60 直采（候选往往不够，差额仍要热搜顶）
HOTWORD_DIRECT_RATIO = _ai_get(_AI_CONF, "direct_ratio", "HOTWORD_DIRECT_RATIO", "0.2", float, lo=0.0, hi=0.7)
HOTWORDS_DIR = os.getenv("HOTWORDS_DIR", "/app/data/hotwords")      # 每账号一个文件
HOTWORDS_SERVED_DIR = os.getenv("HOTWORDS_SERVED_DIR", "/usr/share/novnc")  # noVNC 静态兜底路径
HOTWORDS_MAX_POOL = max(60, int(os.getenv("HOTWORDS_MAX_POOL", "320") or 320))
HOTWORDS_REUSE_DAY = os.getenv("HOTWORDS_REUSE_DAY", "1").strip().lower() not in ("0", "false", "no", "off")
# 明显不是人搜的东西：版本号、连续数字、下载站/工具站用语
HOTWORD_JUNK = re.compile(
    r"[vV]\d{2,}"
    r"|(下载|破解|绿色版|破解版|官网|网址|入口|安装包|源码|注册机|激活码|序列号|客服"
    r"|免费版|在线生成|生成器|输入法|编辑器|播放器|加速器|客户端|教程下载)"
)
# 媒体腔：直采时整条丢掉。真人不会打「XX官方回应XX传闻」这种句子，
# 这种词搜出来的结果页也跟自己的搜索意图对不上，比 AI 词还假。
HOTWORD_MEDIA = re.compile(
    r"(回应|官宣|宣布|辟谣|致歉|道歉|通报|曝光|曝|疑似|疑|冲上|热搜|网友"
    r"|定档|开播|收官|杀青|破纪录|登顶|霸榜|刷屏|反转|塌房|翻车|互撕"
    r"|恋情|婚变|离婚|首发|亮相|揭晓|盘点|速看|提醒|注意)"
)
# 直采词的长度区间：5~10 字。
# 2~4 字的短词（懦夫 / 八仙 / 故土 / 黑球 / 空枪）多半是片名、剧名和常用词撞车，
# 单看就像机器硬塞进词表的；5 字往上才更像一个真的搜索意图
# （「苹果电脑便签」「杭州四季青冬装」「作业熔断机制」）。
# 上限放到 10 是因为 5~6 字档里可用的实体词一天只有几条，越窄越要靠热搜兜底。
HOTWORD_DIRECT_MINLEN = int(os.getenv("HOTWORD_DIRECT_MINLEN", "5") or 5)
HOTWORD_DIRECT_MAXLEN = int(os.getenv("HOTWORD_DIRECT_MAXLEN", "10") or 10)
# 直采额外的负面特征。热榜里大量是「帖子体」和「赛事/游戏公告」，这些当搜索词一眼假：
#   「临时超短趋势楼交流贴」「xg对战dk开始了」「47版本活动跃迁其二」「谁才是GOAT」
HOTWORD_DIRECT_BAD = re.compile(
    r"(吗|呢|吧|呀|嘛|啊|咋|啥|怎么|为什么|如何|是否|有没有|要不要|值得"
    r"|楼|贴|交流|分享|记录|求助|讨论|吐槽|请问|回复|置顶|更新中"
    r"|对战|开打|争夺|决赛|联赛|赛季|版本|公告|祈愿|活动|上线|开服|攻略|阵容|副本"
    r"|谁才是|我可能|我的|我在|来袭|必看|盘点|推荐|爆款)"
)
# 「事件体」：5~10 字这一档，热榜里大都是事件标题而不是实体词——
#   白鹿鞋穿反了 / 白小纯青稚已和好 / 那威家属发布讣告 / 九阳股份否认收购腾讯阿里。
# 这些当搜索词一眼假，还会把讣告、离世这类负面事件带进词表（prompt 规则 6 明令剔除）。
# 挡掉之后剩下的是片名、品类、话题短语（罗小黑战记 / 个人博客搭建过程 / 浙江作业熔断机制）。
# 觉得筛太狠可以用 HOTWORD_DIRECT_EVENT=0 关掉。
HOTWORD_DIRECT_EVENT_ON = os.getenv("HOTWORD_DIRECT_EVENT", "1").strip().lower() not in (
    "0", "false", "no", "off")
HOTWORD_DIRECT_EVENT = re.compile(
    r"(了|已|又|再|将|被|遭|否认|回应|发布|讣告|去世|离世|身亡|致歉|发声|现身"
    r"|同框|风波|争议|火了|刷屏|爆火|热议|留言|哪些|叫停|批准|收购)"
)
# 负面/灾难/犯罪类：任何档位都不许进词表。
# 热榜里这类标题占比很高，AI 一旦没出词、走热搜兜底，词表就会变成
# 「那威家属发布讣告」「男子假扮女童隔空猥亵获刑15年半」「男子打工感染病菌去世」——
# 既不像是人主动搜的，也不该出现在一个签到脚本的搜索行为里。
# 宁可当天词表少几条，也不塞这些（签到只认是否搜到结果，少几条不影响）。
HOTWORD_NEGATIVE = re.compile(
    r"(讣告|去世|逝世|身亡|殉职|遇难|死亡|尸体|遗体|自杀|轻生|坠亡|坠楼"
    r"|猥亵|性侵|强奸|获刑|判刑|服刑|坐牢|杀人|凶杀|命案|投毒|拐卖|虐待|家暴"
    r"|车祸|溺水|火灾|爆炸|坍塌|地震|洪水|泥石流|事故|严重意外"
    r"|癌|绝症|病危|感染|确诊"
    r"|谣言|辟谣|维权|讨薪|欠薪|破产|爆雷|跑路|诈骗|传销|退保"
    # 案件/纠纷类：热榜标题的高发区，当搜索词既不像人搜也不该搜
    r"|失联|遇害|被杀|刺伤|砍伤|殴打|霸凌|痛哭|裁决|判决|起诉|被捕|落网|涉嫌"
    # 新闻主角开头：没人会这么搜（男子洗手池里画出西游记 / 女子地铁上…）
    r"|^(男子|女子|小伙|大爷|大妈|老人|男童|女童|少年|少女|司机|游客))"
)

# AI 出词只挡「硬负面」：死亡、犯罪、性侵这一类。
# 为什么不复用 HOTWORD_NEGATIVE：那套里有 谣言/退保/维权/起诉，
# 「保险 退保 划算吗」本身是个正常搜索，收进来会误伤真词。
# 规则 6 已经要求模型避开负面事件，但实测它不总守
# （这轮 chat 写了「提前退保 谣言」，flash 写了「云旗 郝熠然 起诉 红秀」）。
HOTWORD_AI_BAD = re.compile(
    r"(讣告|去世|逝世|身亡|殉职|遇难|死亡|尸体|遗体|猝死|自杀|轻生|坠亡|坠楼"
    r"|猥亵|性侵|强奸|获刑|判刑|服刑|杀人|凶杀|命案|投毒|拐卖|虐待|家暴"
    r"|遇害|被杀|刺伤|砍伤|殴打|霸凌"
    r"|^(男子|女子|小伙|大爷|大妈|老人|男童|女童|少年|少女))"
)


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


# ==============================
# 🔤 每日搜索词：热搜抓取 → AI 改写 → 按账号分发
# ==============================

def _word_ok(w: str) -> bool:
    """一条搜索词能不能用：长度 2~20、无站点用语、无连续数字（年份除外）"""
    w = (w or "").strip()
    if not (2 <= len(w) <= 20):
        return False
    if HOTWORD_JUNK.search(w):
        return False
    for d in re.findall(r"\d+", w):
        if len(d) >= 3 and not re.match(r"^(19|20)\d{2}$", d):
            return False
    return True


def _material_ok(w: str) -> bool:
    """「能当 AI 素材」的宽筛：标题可以长一些（掘金/IT之家的技术文章标题
    普遍 20~30 字，按 20 字上限整条丢掉，AI 就永远看不到技术话题了）。
    站点用语、乱码、长数字型号仍然剔掉——这些交给 AI 也只会污染词表。
    注意：放宽的只是「素材」，最终进词表的词仍要过 _direct_ok / _soft_ok。"""
    w = (w or "").strip()
    if not (2 <= len(w) <= 32):
        return False
    if HOTWORD_JUNK.search(w):
        return False
    for d in re.findall(r"\d+", w):
        if len(d) >= 3 and not re.match(r"^(19|20)\d{2}$", d):
            return False
    return True


def _pool_cache_path():
    return os.path.join(HOTWORDS_DIR, "pool.json")


def _write_pool_cache(pool, clean):
    """把这次抓到的词池存一份：接口限流时不至于当天没词可用。
    只存原始词，不含账号信息；覆盖写，永远保留最近一次成功的。"""
    try:
        Path(HOTWORDS_DIR).mkdir(parents=True, exist_ok=True)
        with open(_pool_cache_path(), "w", encoding="utf-8") as f:
            json.dump({"date": time.strftime("%Y-%m-%d"), "at": int(time.time() * 1000),
                       "pool": pool, "clean": clean}, f, ensure_ascii=False)
    except Exception:
        pass


def _read_pool_cache(max_days=2):
    """读最近一次成功的词池。超过 max_days 天就作废：热榜词放太久，跟当天也没关系了。"""
    try:
        with open(_pool_cache_path(), "r", encoding="utf-8") as f:
            d = json.load(f)
        day = str(d.get("date") or "")
        if day:
            age = (datetime.now().date() - datetime.strptime(day, "%Y-%m-%d").date()).days
            if age > max_days:
                return [], [], day
        return list(d.get("pool") or []), list(d.get("clean") or []), day
    except Exception:
        return [], [], ""


def _pick_platforms():
    """这次要抓哪些平台：必抓平台（直采来源 + 掘金）排在最前、不被随机截断；
    其余平台随机取，凑满 HOTBOARD_MAX_PLATFORMS。每轮随机是为了让不同日子
    喂给 AI 的素材不完全一样。"""
    must = [p for p in HOTBOARD_PLATFORMS if p in HOTBOARD_MUST_PLATFORMS]
    others = [p for p in HOTBOARD_PLATFORMS if p not in HOTBOARD_MUST_PLATFORMS]
    random.shuffle(others)
    return must + others[: max(0, HOTBOARD_MAX_PLATFORMS - len(must))]


_HB_TITLE_KEYS = ("title", "word", "title_display", "hot_word", "query", "name")


def _hb_walk(node, out, depth=0):
    """从任意结构的 JSON 里挖标题。各源返回形状差太多（list / data / subjects /
    Result / cards[].content[].word），递归找「标题字段」最省事，对方改版也不容易挂。
    深度给到 12：百度热搜是 cards→content→content→word 四层嵌套，6 层不够。"""
    if depth > 12 or len(out) >= 300:
        return
    if isinstance(node, list):
        for it in node:
            if isinstance(it, (dict, list)):
                _hb_walk(it, out, depth + 1)
    elif isinstance(node, dict):
        for k in _HB_TITLE_KEYS:
            v = node.get(k)
            if isinstance(v, str) and v.strip():
                out.append(v)
                return
        for v in node.values():
            if isinstance(v, (dict, list)):
                _hb_walk(v, out, depth + 1)


def _grab_source(src, tasks, deadline):
    """按平台并发抓一个源。tasks = [(平台名, 该源的参数)]。

    返回 (got, errs, skipped)：got 是 {平台: [标题]}，errs 是失败原因计数。
    撞 429 立刻熔断**这一个源**（IP 级限流，重试和继续打只会拉长冷却），
    外层拿到空结果就换下一个源——这正是多源的意义。"""
    got, errs = {}, {}
    skip = [0]
    stop = threading.Event()

    def one(task):
        pname, param = task
        if stop.is_set() or time.time() > deadline:
            return pname, [], "skipped"
        # 节流放在 worker 里：3 个线程各自隔 0.35~0.9s 才发一个请求，约 3 个/秒。
        # 热榜不需要毫秒级新鲜度，慢十来秒换「不撞 429」值得。
        time.sleep(random.uniform(0.35, 0.9))
        url = src["tpl"].replace("{p}", param)
        headers = {"User-Agent": HOTBOARD_UA}
        if src.get("referer"):
            headers["Referer"] = src["referer"]
        body = (src.get("body") or "").replace("{p}", param).encode() or None
        method = src.get("method", "POST" if body else "GET")
        if body:
            headers["Content-Type"] = "application/json"
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=HOTBOARD_TIMEOUT) as r:
                data = json.loads(r.read().decode("utf-8", "ignore"))
            out = []
            _hb_walk(data, out)
            words = [HOTBOARD_CLEAN_PATTERN.sub("", t) for t in out]
            words = [w for w in words if w]
            return pname, words, "" if words else "empty"
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stop.set()        # 别重试、别打这个源剩下的平台，直接换源
            return pname, [], f"HTTP {e.code}"
        except Exception as e:
            return pname, [], type(e).__name__

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=HOTBOARD_WORKERS) as ex:
            for pname, words, err in ex.map(one, tasks):
                if words:
                    # 同一个平台可能对应多个请求（掘金按分类各抓一页），累加而不是覆盖
                    got.setdefault(pname, []).extend(words)
                elif err == "skipped":
                    skip[0] += 1
                elif err:
                    errs[err] = errs.get(err, 0) + 1
    except Exception as e:
        logger.warning(f"⚠️ 抓热搜异常：{e}")
    return got, errs, skip[0]


def _err_brief(errs, skipped):
    if not errs:
        return f"全部跳过×{skipped}" if skipped else "无返回"
    detail = "、".join(f"{k}×{v}" for k, v in sorted(errs.items(), key=lambda kv: -kv[1]))
    return detail + (f"、跳过×{skipped}" if skipped else "")


# 池里每个词来自哪个平台、在该平台热榜里排第几：{词: (平台名, 序号)}。
# 池子出门前会被 random.shuffle 打散，光看列表已经分不出平台了，
# 分层抽样（_stratified_sample）只能靠这张表还原「谁家的第几条」。
_POOL_PLAT = {}


def _fetch_hot_pool():
    """抓各平台热榜 → 去标点 → 剔站点用语 → 按前 6 字去重（同话题多标题只留一条）。
    只用标准库 urllib（不依赖 requests，容器/本机都能跑）；全挂返回 ([], [])，不抛错。

    **多源依次尝试**：HOTBOARD_SOURCES 里一个源整体不可用（429 / 证书 / 改版）就换下一个，
    不再死等 uapis。攒够词且拿到实体词就提前停，不把配额全用光。

    返回 (pool, clean_pool)：
      pool       全部平台的词，打散后给 AI 当素材（多样性优先）
      clean_pool 只来自 HOTBOARD_CLEAN_PLATFORMS 的词，给「直采」用（实体词优先）"""
    plats = _pick_platforms()
    deadline = time.time() + HOTBOARD_DEADLINE
    tagged, used, failed, covered = [], [], [], set()
    clean_n = 0
    _POOL_PLAT.clear()          # 每次重建池子都从零开始记，别混进上一次的平台归属

    for idx, src in enumerate(HOTBOARD_SOURCES):
        if src.get("single"):
            # 单平台源（豆瓣/百度/IT之家/B站/掘金/自定义）：平台已被前面的源拿到就跳过
            if src["single"] in covered:
                continue
            # tasks 为空 = 一次请求；给了 tasks = 同一个平台按参数发多次（掘金按分类各抓一页）
            tasks = [(src["single"], t) for t in src.get("tasks") or [""]]
        else:
            need = [p for p in plats if p in src["platforms"] and p not in covered]
            if failed:
                # 前面的源已经挂了 → 这个源把能覆盖的平台都用上，别只挑那一小撮，
                # 否则 uapis 一挂，备用源只贡献一两个平台的词，池子立刻变薄。
                extra = [p for p in src["platforms"] if p not in covered and p not in need]
                random.shuffle(extra)
                need += extra[: max(0, HOTBOARD_MAX_PLATFORMS - len(need))]
            if not need:
                continue
            tasks = [(p, src["platforms"][p]) for p in need]
        if time.time() > deadline:
            failed.append(f"{src['name']}：超总时限未试")
            break

        got, errs, skipped = _grab_source(src, tasks, deadline)
        if got:
            n = sum(len(v) for v in got.values())
            unit = f"{len(tasks)} 请求" if src.get("tasks") else f"{len(got)}/{len(tasks)} 平台"
            used.append(f"{src['name']} {unit} {n} 条")
            for pname, words in got.items():
                covered.add(pname)
                # 第三个字段就是平台名，留着给分层抽样用（这里已经知道每条的出处，
                # 出了这个循环就只剩一个打过散的扁平列表）。
                tagged.extend((w, pname in HOTBOARD_CLEAN_PLATFORMS, pname) for w in words)
            clean_n = sum(1 for t in tagged if t[1])
        else:
            failed.append(f"{src['name']} 失效（{_err_brief(errs, skipped)}）")
            logger.info(f"   ↳ {src['name']} 没拿到词（{_err_brief(errs, skipped)}），换下一个源")
        # 够了就停：词不贪多，AI 用不了那么多，配额留给下次。
        # 但「后面的源还能拿到的必抓平台」还没到手时不能停——否则掘金会被提前跳过。
        rest = HOTBOARD_SOURCES[idx + 1:]
        missing_must = [p for p in HOTBOARD_MUST_PLATFORMS
                        if p not in covered
                        and any(p == s.get("single") or p in (s.get("platforms") or {})
                                for s in rest)]
        if len(tagged) >= HOTBOARD_ENOUGH and clean_n >= 3 and not missing_must:
            break

    pool, clean, seen, pref = [], [], set(), set()
    rank = {}                   # {平台名: 已记账条数}，用来记「这条在该平台热榜排第几」
    for w, is_clean, plat in tagged:
        if not _material_ok(w) or (is_clean and not _word_ok(w)):
            continue
        if w in seen:
            continue
        key = w[:6]
        if key in pref:          # 同一话题在多个平台的不同标题，只留一条
            continue
        seen.add(w)
        pref.add(key)
        order = rank.get(plat, 0) + 1
        rank[plat] = order
        _POOL_PLAT[w] = (plat, order)    # 分层抽样靠它，shuffle 之后也认得出来
        pool.append(w)
        if is_clean:
            clean.append(w)
    random.shuffle(pool)
    random.shuffle(clean)

    if used:
        logger.info(f"🔥 热搜池：{' → '.join(used)}")
        logger.info(f"   ↳ 清洗去重后 {len(pool)} 条（其中实体词 {len(clean)} 条可直采）")
    if failed:
        logger.info(f"   ↳ 换源记录：{'；'.join(failed)}")
    if "juejin" not in covered:
        logger.info("   ↳ 今天没取到稀土掘金（uapis/60s 限流、掘金直连也没成），"
                    "词会偏生活/影视，不影响签到")

    if pool:
        _write_pool_cache(pool, clean)
    else:
        c_pool, c_clean, c_day = _read_pool_cache()
        if c_pool:
            logger.warning(f"   ↳ 所有热榜源都没返回，改用 {c_day} 抓到的词池"
                           f"（{len(c_pool)} 条）：热点不新，但搜索有结果")
            logger.warning(f"   ↳ 想把源加到自己的接口：HOTBOARD_APIS='https://你的/api?type={{p}}'")
            return c_pool[:HOTWORDS_MAX_POOL], c_clean[:HOTWORDS_MAX_POOL]
        logger.warning(f"   ↳ {len(HOTBOARD_SOURCES)} 个热榜源全部失败，且没有历史词池："
                       "脚本会用自带词池，签到不受影响")
        logger.warning("   ↳ 排查：python tools/hotwords_probe.py --diag 看每个源的状态；"
                       "也可以加自己的接口 HOTBOARD_APIS='https://你的/api?type={p}'")
    return pool[:HOTWORDS_MAX_POOL], clean[:HOTWORDS_MAX_POOL]

_AI_PROMPT = """下面是今天各平台热榜抓到的标题（原始、带媒体腔和站点用语）。
请为「一个普通用户」生成 {want} 条中文搜索词，模拟他这一天里会搜的东西。

规则：
1. 每条 2–18 个汉字，可用空格分词；不要标点、书名号、引号、表情
2. 长短分布：约 40% 2–6 字，45% 7–12 字，15% 13–18 字
3. 话题必须来自下面标题里出现过的主题，可以合理泛化，但不要编造不存在的地名、型号、人名、机构
4. 剔除站点用语和版本号（下载、破解、官网、生成器、输入法、客服、v01350 这类）
5. 剔除「没有可搜实体」的梗词（如"懦夫""八仙""突如其来的"），真人不会搜这种
6. 剔除灾难、死亡、事故类负面话题（普通人不会主动搜这些）
7. 一行输出一组「话题链」，**组内用 | 分隔**，每组 2–3 条；组内第 1 条是主题词，
   后 1–2 条是围绕它的自然追问。例：
   空气炸锅 | 空气炸锅 薯条 几分钟 | 空气炸锅怎么清洗
   失眠 | 失眠 褪黑素 有用吗
8. 像人打字：允许口语（咋、能不能、值不值、是不是），不要每条都写成"XX是什么"
9. 不要编号、不要分类标题、不要任何解释

今天的标题：
{titles}"""


def _parse_chains(text):
    """把模型输出解析成「话题链」列表：[[主题, 追问, 追问], ...]。
    主格式是「一行一组、组内用 | 分隔」——比空行分组抗噪：模型漏一个空行不会把两组黏在一起。
    模型实际会输出各种花活，这里逐层兜：
      ① 包在 ``` 代码块里、前面加「好的，以下是」→ 剥壳
      ② 全角竖线 ｜ / 箭头 → / > 、顿号分隔 → 一律当 |
      ③ 一条一行但没写 | → 一行一组（不能整体塞成一组，那样只会取到 3 条）
      ④ 都没有才退回「空行分组」的旧格式
    每组最多 3 条，全局去重。"""
    t = (text or "").strip()
    if not t:
        return []
    t = re.sub(r"```[a-zA-Z0-9_-]*", "", t)                 # 代码块围栏
    t = re.sub(r"^\s*(?:好的|以下是|这是|按你的要求)[^\n]*\n", "", t)   # 客套开场白
    t = t.replace("｜", "|")
    t = re.sub(r"\s*(?:→|-->|->|=>|＞)\s*", "|", t)           # 箭头也当分隔
    if t.lstrip().startswith(("[", "{")):                    # 模型偶尔直接吐 JSON
        try:
            items = []

            def _flat(o):
                if isinstance(o, str):
                    items.append(o)
                elif isinstance(o, list):
                    for x in o:
                        _flat(x)
                elif isinstance(o, dict):
                    for x in o.values():
                        _flat(x)
            _flat(json.loads(t))
            if items:
                t = "\n".join(items)
        except Exception:
            pass
    raw_lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
    if any("|" in ln for ln in raw_lines):
        groups = [ln.split("|") for ln in raw_lines]
    elif len(raw_lines) >= 4:
        # 模型没按格式写，只把词一条一行列出来：每行自己成一组。
        # 这时没有「联动」语义了，但词能用；总比解析出 0 条、整天走热搜兜底强。
        groups = [[ln] for ln in raw_lines]
    else:
        groups = [g.splitlines() for g in re.split(r"\n\s*\n", t)]

    chains, seen = [], set()
    for group in groups:
        chain = []
        for item in group:
            w = re.sub(r"^\s*\d+\s*[\.、\)]\s*", "", str(item))      # 顺手剥掉「1. 」
            w = re.sub(r"^[\-\*\s]+|[\s]+$", "", w).strip()
            if not w or w in seen or not _word_ok(w):
                continue
            seen.add(w)
            chain.append(w)
            if len(chain) >= 3:          # 一组最多 3 条，长链会吃掉半轮配额
                break
        if chain:
            chains.append(chain)
    return chains


# 名字里带这些的多半会先写一段思考（DeepSeek 的 flash / reasoner、通义 qwq、o 系列…）。
# 只是「猜」：猜错了顶多多发一个空参数，服务商不认识就当没写。
_REASONING_HINT = re.compile(r"(reason|think|\bflash\b|qwq|\br1\b|o[134](?:[-_]|$)|gpt-5)", re.I)
_THINK_OFF_OK = {}       # {base_url: True/False}：这家认不认 thinking 参数，试过就记住


def _is_reasoning_model(name=""):
    return bool(_REASONING_HINT.search(str(name or "")))


def _ai_one_provider(prov, prompt, want):
    """对一条 provider 出一次词（含撞上限后的放大重试）。
    返回 (chains, usage, info)，info 是给诊断用的现场记录。失败抛 RuntimeError。"""
    model, base_url, api_key = prov["model"], prov["base_url"], prov["api_key"]
    info = {"model": model, "base_url": base_url, "name": prov.get("name", "")}

    def call(max_tokens, extra="", think_off=False):
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt + extra}],
            "temperature": AI_TEMPERATURE,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if think_off:
            # 兼容写法：DeepSeek v3.2 / 智谱 / 多数 OpenAI 兼容中转都认这个；
            # 不认识的服务商会忽略或 400，下面捕获后去掉参数重发一次。
            body["thinking"] = {"type": "disabled"}
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=AI_TIMEOUT) as r:
                raw = r.read().decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            detail = e.read()[:400].decode("utf-8", "ignore")
            if think_off and e.code in (400, 404, 422):
                # 这家不认 thinking 参数 → 去掉重发，并记住这条通道以后别再带
                _THINK_OFF_OK[base_url] = False
                return call(max_tokens, extra, False)
            info.update({"http": e.code, "detail": detail[:400]})
            raise RuntimeError(f"HTTP {e.code} {detail[:160]}") from None
        data = json.loads(raw)
        choice = (data.get("choices") or [{}])[0] or {}
        msg = choice.get("message") or {}
        if think_off:
            _THINK_OFF_OK[base_url] = True
        return ((msg.get("content") or "").strip(),
                (msg.get("reasoning_content") or msg.get("reasoning") or "").strip(),
                choice, data)

    want_off = AI_THINKING == "off" or (AI_THINKING == "auto" and _is_reasoning_model(model))
    if _THINK_OFF_OK.get(base_url) is False:      # 之前吃过 400：这次别带了
        want_off = False

    # 中文输出留足预算：100 条词约是每行 2~3 条、25~30 字一行，want×26 够用。
    # 关不掉思考的推理模型直接按 retry_tokens 起步——先给 4000 撞一次墙再重试，
    # 等于白等一整轮（一次思考十几秒）。
    first_max = max(AI_MAX_TOKENS, want * 26)
    # 但 want 是随账号数涨的（2 号 × 100 条/号 → want 128 → 3.3k token 还行；
    # 账号再多，want×26 会顶破服务商的单次输出上限——DeepSeek 是 8192，超了直接 400，
    # 一次都出不来）。顶到 retry_tokens 就够：差的那部分由热搜池补齐，比整轮失败强。
    first_max = min(first_max, max(AI_MAX_TOKENS, AI_RETRY_TOKENS))
    if _is_reasoning_model(model) and not want_off:
        first_max = max(first_max, AI_RETRY_TOKENS)
    text, think, choice, data = call(first_max, think_off=want_off)
    usage = data.get("usage") or {}
    chains = _parse_chains(text)
    first_finish = choice.get("finish_reason")
    retried, used_max, used_off = False, first_max, want_off

    # 没出词 / 被截断 → 放大预算 + 强行关思考，再来一次。
    # 预算已经在天花板、思考本来就没开，再发一遍还是同一个上限，纯白等，跳过。
    can_gain = first_max < AI_RETRY_TOKENS or not want_off
    if can_gain and sum(len(c) for c in chains) < want and (first_finish == "length" or not text):
        retried = True
        used_max = max(first_max, AI_RETRY_TOKENS)
        used_off = True
        try:
            t2, th2, ch2, d2 = call(
                used_max,
                "\n\n直接输出词表。不要写任何思考过程、计划、数量统计或说明。",
                think_off=True)
            c2 = _parse_chains(t2)
            u2 = d2.get("usage") or {}
            usage = {
                "prompt_tokens": (usage.get("prompt_tokens") or 0) + (u2.get("prompt_tokens") or 0),
                "completion_tokens": (usage.get("completion_tokens") or 0)
                                     + (u2.get("completion_tokens") or 0),
            }
            # 取词多的那份；重试版若更差（比如又空）就保留第一次的结果
            if sum(len(c) for c in c2) >= sum(len(c) for c in chains):
                text, think, choice, chains = t2, th2, ch2, c2
        except Exception:
            pass          # 重试失败就用手上这份，调用方还有热搜兜底

    info.update({
        "http": 200,
        "finish": choice.get("finish_reason"),
        "first_finish": first_finish,
        "retried": retried,
        "max_tokens": used_max,
        "think_off": used_off,
        "content_len": len(text),
        "think_len": len(think),
        "think_head": think[:120],
        "head": text[:240],
        "words": sum(len(c) for c in chains),
        "chains": len(chains),
    })
    return chains, usage, info


def _stratified_sample(pool, n):
    """从池子里挑 n 条当 AI 素材：按平台分层，每个平台先保热榜头条，再按平台轮转补齐。

    为什么不能直接 pool[:n]：
      pool 出门前 random.shuffle 过，前缀在「条数」上是随机的，但小平台一共就三五条，
      随机前缀经常整块漏掉（掘金/IT之家/少数派这类技术源一丢，AI 只看得见影视八卦，
      出的词也就跟着偏）。反过来全量塞（n=320）又长、又让长尾标题把模型带偏。

    现在的取法：
      1) 每个平台按热榜顺序取第 1 条（＝当天各家头条，必留）
      2) 还有额度就第 2 条、第 3 条…… 平台轮转，先用完的小平台退出，大平台继续供词
      3) 抽完打散顺序 —— AI 看到的是混排标题，不会按平台成片出现

    没有平台信息的池子（历史缓存、内置词池）退化成随机抽样，行为和以前一致。
    """
    if n <= 0 or not pool:
        return []
    if len(pool) <= n:
        out = list(pool)
        random.shuffle(out)
        return out

    buckets = {}
    for w in pool:
        plat, order = _POOL_PLAT.get(w, ("", 0))
        buckets.setdefault(plat, []).append((order or 10 ** 6, w))
    if len(buckets) <= 1:                    # 认不出平台 → 随机抽，别假装分层
        return random.sample(pool, n)

    for plat in buckets:                     # 每个平台内部按热榜顺序排（越前越热）
        buckets[plat].sort(key=lambda x: x[0])

    out, depth, keys = [], 0, list(buckets)
    while len(out) < n:
        picked_this_round = False
        for plat in keys:
            if depth >= len(buckets[plat]):
                continue
            out.append(buckets[plat][depth][1])
            picked_this_round = True
            if len(out) >= n:
                break
        if not picked_this_round:            # 所有平台都掏空了（池子比 n 小）
            break
        depth += 1
    random.shuffle(out)
    return out


def _ai_hotwords(pool, want, diag=None, need=0):
    """按 AI_CONFIG.models 的顺序逐条试，谁先出够词就用谁；都不够就用词最多的那份。

    返回 (chains, usage)：chains 是 [[词,词,...], ...]，每组 2–3 条，组内顺序有意义
    （第 1 条主题、后两条追问），脚本靠它做「联动搜索」。失败由调用方兜底。

    need：够了就停的门槛——拿到这么多就不问后面的模型了（省额度）。
    不给就按 want 算；给了就是本次真正要凑的量（多账号时 = 两个号合计的八折）。

    推理模型（deepseek-flash 这类）会把预算全花在 thinking 上，正文一个字没写就撞上限。
    **reasoning_content 里的内容是思考过程，绝不能当词表用**——里面是「额外4条短；中总28」
    这种自言自语。两条路一起走：① 请求带 thinking=disabled（不认就 400，自动去掉重发）；
    ② 关不掉就一次给足预算（直接按 retry_tokens 起步，别先撞墙再重试）。
    """
    provs = _ai_providers()
    # 分层抽：每个平台的头条必进，小平台不会因为「排在池子后半段」就整块消失。
    # 素材条数也跟着产出量走：要 180 条词却只喂 120 条标题，模型就只能开始编。
    # 所以 AI_FEED_N 是**下限**，want 大了一比一往上补（一条标题至少能改出一条词）。
    feed = min(len(pool), max(AI_FEED_N, want))
    sample = _stratified_sample(pool, feed)
    titles = "\n".join(f"{i}. {w}" for i, w in enumerate(sample, 1))
    prompt = _AI_PROMPT.format(want=want, titles=titles)
    goal = need if need > 0 else want

    best, tries, last_err = None, [], None
    for prov in provs:
        try:
            chains, usage, info = _ai_one_provider(prov, prompt, want)
        except Exception as e:
            last_err = e
            tries.append({"model": prov["model"], "base_url": prov["base_url"],
                          "name": prov.get("name", ""), "words": 0, "err": str(e)[:120]})
            continue
        got = sum(len(c) for c in chains)
        tries.append({"model": prov["model"], "base_url": prov["base_url"],
                      "name": prov.get("name", ""), "words": got, "err": ""})
        if best is None or got > best[0]:
            best = (got, chains, usage, info)
        if got >= goal:
            break

    if diag is not None:
        diag["tried"] = tries
    if best is None:
        # 一条都没成：把最后一个错误抛出去，调用方的 except 会写成 meta["error"]。
        # 同时把「每条分别怎么挂的」留在 diag 里，否则只看到最后一条的错误。
        if diag is not None and tries:
            diag["model"] = tries[-1]["model"]
            diag["base_url"] = tries[-1]["base_url"]
            diag["detail"] = tries[-1]["err"]
        raise last_err or RuntimeError("所有模型都没返回内容")

    _, chains, usage, info = best
    if diag is not None:
        diag.update(info)
    return chains, usage


def _ai_diag_brief(diag):
    """把 AI 调用诊断压成一行，跟在「AI 只给了 N 条」后面。
    没有这行的话，用户只看到「0 条」，根本分不清是模型名错、正文被 thinking 吃光、
    还是格式不对全被 _word_ok 过滤掉了。"""
    if not diag:
        return ""
    parts = []
    if diag.get("http"):
        parts.append(f"HTTP {diag['http']}")
    if diag.get("model"):
        nm = diag.get("name")
        parts.append(f"model={nm + '·' + diag['model'] if nm else diag['model']}")
    tried = diag.get("tried") or []
    if len(tried) > 1:
        # 多模型降级链：说清前面几条为什么没用，否则只看最后一条会以为是配置写错
        fail = []
        cur_host = str(diag.get("base_url") or "").split("://")[-1].split("/")[0]
        for t in tried[:-1]:
            why = t["err"][:40] if t["err"] else f"{t['words']} 条不够"
            host = str(t.get("base_url") or "").split("://")[-1].split("/")[0]
            # 优先用平台名；没配名字时靠域名区分跨平台同名模型
            label = f"{t['name']}·{t['model']}" if t.get("name") else t["model"]
            if not t.get("name") and host and host != cur_host:
                label = f"{label}@{host}"
            fail.append(f"{label}（{why}）")
        parts.append(f"换过 {len(tried) - 1} 个模型：" + "、".join(fail))
    if diag.get("think_off"):
        parts.append("已关思考")
    if diag.get("finish"):
        parts.append(f"finish={diag['finish']}")
    if "content_len" in diag:
        parts.append(f"正文={diag['content_len']}字")
    if diag.get("think_len"):
        parts.append(f"思考={diag['think_len']}字")
    if diag.get("retried"):
        parts.append(f"已放大到 {diag.get('max_tokens')} token 重试过")
    elif diag.get("finish") == "length":
        parts.append(f"撞到 max_tokens={diag.get('max_tokens')} 上限")
    if diag.get("detail"):
        parts.append(f"响应={str(diag['detail'])[:160]}")
    return ("（" + "，".join(parts) + "）") if parts else ""


def _distribute_chains(chains, n_accounts, per):
    """按「整组」分给每个账号，**同一条链只会发给一个号**（多账号绝不重复）。

    为什么必须是硬约束：链是这个号「先搜 A，再搜 A 的追问」的一串连续行为。两个号拿到
    同一条链，等于同一天做了从头到尾一模一样的搜索——比词表部分重叠显眼得多。
    以前的写法是每个号各自 random 抽，只在「整张词表完全相同」时才重抽，所以链撞车是常态。

    分法：所有链一次性打乱，逐条发给「当前拿得最少、且还放得下」的号。
      · 每条链只发一次 → 任意两个号的链集合不相交；
      · 谁少给谁 → 池子不够时也是均分，不会出现某个号一条链都分不到；
      · 放不下就跳过，别硬塞（超了要给「每号正好 per 条」的收口补了又裁）。

    链总词数不足 n_accounts×per 时，各号链少一些，缺口由热搜**单条**词补；
    这条兜底路径补的是单条词、不是链，所以「链不重复」在任何情况下都成立。
    """
    if not chains:
        return [{"chains": [], "words": []} for _ in range(n_accounts)]
    picked = [[] for _ in range(n_accounts)]
    counts = [0] * n_accounts
    bag = list(range(len(chains)))
    random.shuffle(bag)
    for idx in bag:
        ch = chains[idx]
        cands = [i for i in range(n_accounts) if counts[i] + len(ch) <= per]
        if not cands:                     # 谁都放不下了 → 这条链本轮不用（不塞）
            continue
        i = min(cands, key=lambda k: (counts[k], random.random()))   # 少的先拿，同分随机
        picked[i].append(list(ch))
        counts[i] += len(ch)
    return [{"chains": p, "words": [w for c in p for w in c]} for p in picked]


def _distribute(words, n_accounts, per, disjoint=False):
    """纯词表分发。disjoint=False（直采用）：允许重叠，只要集合不完全相同；
    disjoint=True（热搜兜底 / 其余非直采词）：**各号互斥**，一个词只发给一个号。"""
    if not words:
        return [[] for _ in range(n_accounts)]
    if disjoint:
        # 轮转派发，和 _distribute_chains 一个思路：谁少给谁，每词只发一次。
        # 池子不够分满时，后面的号少几条（收口会再兜一次），但绝不重复。
        picked = [[] for _ in range(n_accounts)]
        counts = [0] * n_accounts
        bag = words[:]
        random.shuffle(bag)
        for w in bag:
            cands = [i for i in range(n_accounts) if counts[i] < per]
            if not cands:
                break
            i = min(cands, key=lambda k: (counts[k], random.random()))   # 少的先拿，同分随机
            picked[i].append(w)
            counts[i] += 1
        return picked

    out, seen_sets = [], []
    k = min(per, len(words))
    if len(words) <= per + 5 and n_accounts > 1:
        # 池子刚好够抽满：每号少拿一成，否则每个账号的 random.sample 都会把整池拿走，
        # 两个号的词表一模一样（多账号最容易被看出问题的形态）。
        # 单账号不降：只有一号词表，不存在「两个号撞车」，少拿纯属白丢条数。
        k = max(8, int(len(words) * 0.9))
    for _ in range(n_accounts):
        pick = random.sample(words, k)
        for _try in range(8):
            if not any(set(pick) == s for s in seen_sets):
                break
            pick = random.sample(words, k)
        seen_sets.append(set(pick))
        out.append(pick)
    return out


def _direct_ok(w):
    """直采候选：5~10 字 + 无媒体腔 + 不是帖子体/赛事公告 + 纯中文常用字。宁缺毋滥。"""
    w = (w or "").strip()
    if not _word_ok(w):
        return False
    if not (HOTWORD_DIRECT_MINLEN <= len(w) <= HOTWORD_DIRECT_MAXLEN):
        return False
    if HOTWORD_MEDIA.search(w) or HOTWORD_DIRECT_BAD.search(w):
        return False
    if HOTWORD_NEGATIVE.search(w):
        return False
    if HOTWORD_DIRECT_EVENT_ON and HOTWORD_DIRECT_EVENT.search(w):
        return False
    # 直采只要纯中文：混了字母/数字的九成是型号、赛事代号或乱码
    # （FM27足球经理、xg对战dk、伴奏探oo偵），AI 那边会处理带英文的真词
    if not re.fullmatch(r"[\u4e00-\u9fa5]+", w):
        return False
    # 繁体/生僻字：热榜里偶发「伴奏子別」「探oo偵」这种编码脏数据，GB2312 编不过就丢
    try:
        w.encode("gb2312")
    except UnicodeEncodeError:
        return False
    return True


def _soft_ok(w):
    """兜底用的宽松版：不套直采那套 5~10 字区间（放宽到 8 字内），但仍不许帖子体/
    媒体腔/型号代号/负面事件。AI 挂掉时用它挑热搜词，避免「临时超短趋势楼交流贴」
    这类词直接进词表。"""
    w = (w or "").strip()
    if not _word_ok(w) or len(w) > 8:
        return False
    if HOTWORD_MEDIA.search(w) or HOTWORD_DIRECT_BAD.search(w):
        return False
    if HOTWORD_NEGATIVE.search(w):
        return False
    if not re.fullmatch(r"[\u4e00-\u9fa5]+", w):
        return False
    try:
        w.encode("gb2312")
    except UnicodeEncodeError:
        return False
    return True


def _pick_direct(clean_pool, pool, want):
    """挑 want 条可直接搜的词：实体词平台优先，按前 4 字跨话题打散（同话题只留一条），
    不够再用全量池里同样过筛的词补。返回顺序已打乱。"""
    out, topics = [], set()
    for w in clean_pool:
        if not _direct_ok(w):
            continue
        k = w[:4]
        if k in topics:
            continue
        topics.add(k)
        out.append(w)
    if len(out) < want:
        have = set(out)
        for w in pool:
            if w in have or not _direct_ok(w):
                continue
            out.append(w)
    random.shuffle(out)
    return out[:max(want, 1)]


def _build_word_mapping(names, per, pool=None, clean_pool=None, use_ai=True):
    """抓词 → 直采 + AI → 按账号分发。纯内存、不写任何文件：
    面板的 generate_hotwords 和 tools/hotwords_probe.py 共用这一份逻辑，避免两边跑偏。

    返回 (mapping, meta)：
      mapping[name] = {"chains": [[词,词,..]], "words": [扁平词表]}
      meta = {source, pool, clean, direct, direct_cand, ai_words, chains, usage, error}
    """
    meta = {"source": "", "pool": 0, "clean": 0, "direct": 0, "direct_cand": 0,
            "direct_used": 0, "direct_words": [], "loose_words": 0, "ai_words": 0,
            "chains": 0, "usage": {}, "error": "", "ai_dropped": 0, "want": 0}
    if pool is None or clean_pool is None:
        pool, clean_pool = _fetch_hot_pool()
    meta["pool"], meta["clean"] = len(pool), len(clean_pool)

    # 直采配额：至少给 AI 留 10 条，否则链就搭不起来了
    n_direct = int(round(per * HOTWORD_DIRECT_RATIO)) if HOTWORD_DIRECT_RATIO > 0 else 0
    n_direct = max(0, min(n_direct, per - 10))
    n_ai = per - n_direct
    # 所有账号合计要多少条 AI 词。以前各处的门槛都用 n_ai（单号配额），多账号时等于
    # 只备了一个号的量，几个号只能抢同一小撮词——现在统一按总需求算。
    total_need = max(n_ai * len(names), n_ai)
    meta["direct"] = n_direct

    chains, words, source = [], [], ""
    per_acc_direct = {}          # 每号真正补进去的直采词，收口后据此重算「实际直采」
    if not use_ai:
        meta["error"] = "已关闭 AI（--no-ai）"
    elif not any((p.get("api_key") or "").strip() for p in _ai_providers()):
        meta["error"] = "未配置 AI key（顶层 api_key 和 platforms 里都没有）"
    elif not pool:
        meta["error"] = "热搜池为空"
    else:
        # 词源池：每号配额 × 账号数 × pool_ratio —— 账号越多要得越多，每号都保底够。
        # 1.4 倍是给去重/分链损耗留的富余：4 号各 24 条 → 要 135 条，而不是刚好 96 条
        # （刚好够时任何一次「整链装不下」都会让某个号少几条）。
        # 下限 n_ai+15 保证单账号也有挥洒空间，不至于「要 24 条只给 24 条、一条都挑不了」。
        # 上限保护在 _ai_one_provider 里，别让 want×26 顶破 8192 吃 HTTP 400。
        pool_want = int(round(total_need * AI_POOL_RATIO))
        want = max(n_ai + 15, pool_want)
        if AI_POOL_WORDS > 0:                 # 老配置的绝对下限；0 = 不启用，纯自适应
            want = max(want, AI_POOL_WORDS)
        meta["want"] = want
        diag = {}
        meta["ai_diag"] = diag
        try:
            # need 是「够了就别再问下一个模型」的门槛。原来给的是 n_ai（每号配额，80），
            # 模型给到 80 条就收工，可两号实际要 160 条 —— 差的那一半只能拿热搜原句补，
            # 词表就跟「AI 只出了一半」没区别。现在门槛＝want（本次真正要的量）。
            chains, usage = _ai_hotwords(pool, want, diag, need=want)
            # 模型不一定守规则 6（会写「提前退保 谣言」「云旗 郝熠然 起诉 红秀」）。
            # 整组丢而不是只删那个词：链首被挡掉后，剩下的追问会变成「红秀 怎么了」
            # 这种没头没尾的孤立词，比不写还怪。
            before = sum(len(c) for c in chains)
            chains = [c for c in chains
                      if not any(HOTWORD_AI_BAD.search(w) for w in c)]
            dropped = before - sum(len(c) for c in chains)
            meta["ai_dropped"] = dropped
            if dropped:
                logger.info(f"   🚫 AI 出词挡掉 {dropped} 条（讣告/犯罪/新闻主角体这类硬负面）")
            words = [w for c in chains for w in c]
            meta["usage"] = usage if isinstance(usage, dict) else {}
            source = "ai"
            if len(words) < total_need:
                # 0 条时别只说「AI 只给了 0 条」：把 finish_reason / content 长度 / 开头
                # 一起写进 error，否则用户只能猜是模型名错、被截断、还是格式全被过滤。
                meta["error"] = (f"AI 只给了 {len(words)} 条"
                                 f"（{len(names)} 个账号共需 {total_need} 条）{_ai_diag_brief(diag)}")
        except Exception as e:
            meta["error"] = f"AI 生成失败：{e}"
            chains, words = [], []

    meta["ai_words"] = len(words)
    meta["chains"] = len([c for c in chains if len(c) >= 2])

    # AI 不够 → 用热搜池补齐（补齐的词单条成组，脚本当独立词随机抽，不占链名额）
    # 补齐顺序也有讲究：先用筛过的短实体词 → 再用别的过筛词 → 实在不够才用全量池，
    # 否则 AI 一挂，兜底词池里就全是「XX官方回应XX」这种媒体腔，比 AI 词还假。
    if len(words) < total_need and pool:
        have = set(words)
        # AI 一条都没出来（挂了/没 key）→ 直接补满：这时是纯热榜兜底，没有「直采配额」
        # 能叠加，补到 n_ai 只会让词表平白少几条。目标按「每号 per × 号数 × 1.15」算：
        # 4 号 × 30 条只补 34 条的话，四个号还是从同一小撮里抢，词表几乎一样。
        target = int(per * max(len(names), 1) * 1.15) if not words else total_need
        need = max(0, target - len(words))
        tier1 = [w for w in clean_pool if w not in have and _direct_ok(w)]
        taken = have | set(tier1)
        tier2 = [w for w in pool if w not in taken and _direct_ok(w)]
        taken |= set(tier2)
        # 第三档：放宽到 12 字，但仍剔除帖子体/媒体腔/型号代号
        tier3 = [w for w in pool if w not in taken and _soft_ok(w)]
        taken |= set(tier3)
        extra = tier1 + tier2 + tier3
        # 第四档：干净词实在凑不够才用「未过筛但至少不脏」的热搜词。签到比词好看重要，
        # 但**不能什么都不挡**：这一档原来直接取池子原句，AI 一挂（模型名错/额度用光/
        # 推理模型把预算烧光）当天的词表就全成了新闻标题——
        # 「那威家属发布讣告」「男子假扮女童隔空猥亵获刑15年半」「男子打工感染病菌去世」。
        # 现在这一档仍要挡掉负面/灾难/犯罪、媒体腔和帖子体，挡完不够就少几条，
        # 不再往里硬塞。meta["loose_words"] 记的是这一档还剩多少条，日志里能看到。
        short = max(0, need - len(extra))
        if short:
            cand4 = [w for w in pool
                     if w not in taken and 4 <= len(w) <= 14
                     and not HOTWORD_NEGATIVE.search(w)
                     and not HOTWORD_MEDIA.search(w)
                     and not HOTWORD_DIRECT_BAD.search(w)
                     and not (HOTWORD_DIRECT_EVENT_ON and HOTWORD_DIRECT_EVENT.search(w))]
            tier4 = cand4[:short]
        else:
            tier4 = []
        meta["loose_words"] = len(tier4)
        extra = (extra + tier4)[:need]
        if extra:
            chains = chains + [[w] for w in extra]
            words = words + extra
            source = "ai+hotboard" if source == "ai" else "hotboard"
        if len(words) < target:
            # 挡完负面/媒体腔/帖子体还不够：当天热榜里能直接当搜索词的就这么多。
            # 少几条不影响签到（脚本按拿到的词搜），但要说清不是抓词接口坏了。
            logger.warning(f"   ⚠️ 可用热搜词只有 {len(words)} 条（目标 {target}）——"
                           f"负面/媒体腔/帖子体挡住后不够，词表少几条不影响签到")

    if not words:
        meta["source"] = "none"
        return {n: {"chains": [], "words": []} for n in names}, meta

    real = [c for c in chains if len(c) >= 2]
    if real and n_ai > 0:
        picked = _distribute_chains(chains, len(names), n_ai)
    else:
        # 兜底模式没有 AI 词，也就没有「AI 配额 + 直采配额」的拆分，整表按 per 分。
        # 这些词不是直采来的，要求各号互斥（disjoint=True）：一个号搜过的词，别的号不再搜。
        dist_per = n_ai if meta["ai_words"] else per
        picked = [{"chains": [], "words": ws}
                  for ws in _distribute(words, len(names), dist_per, disjoint=True)]

    mapping = {n: {"chains": picked[i]["chains"], "words": list(picked[i]["words"])}
               for i, n in enumerate(names)}

    # 直采：短实体词各号独立抽（允许重叠，集合不能完全相同）。
    # 只在 AI 真出了词时才叠加：AI 全挂时词表本身就是热榜词，再叠一遍只会同源重复、
    # 把条数从 40+ 缩水到 20 出头。
    if n_direct > 0 and meta["ai_words"] > 0:
        cand = _pick_direct(clean_pool, pool, max(n_direct * 3, n_direct + 10))
        meta["direct_cand"] = len(cand)
        if cand:
            counts, used_direct = [], set()
            # 每号多抽一些备着：热榜短词常和 AI 词重名（「空气炸锅」两边都有），
            # 按配额直接抽 12 条会被去重打到 8 条，所以抽 2 倍再逐条挑到满。
            quota = min(len(cand), max(n_direct, n_direct * 2))
            for i, ws in enumerate(_distribute(cand, len(names), quota)):
                n = names[i]
                have = set(mapping[n]["words"])
                add = []
                for w in ws:
                    if w in have:
                        continue
                    add.append(w)
                    if len(add) >= n_direct:
                        break
                mapping[n]["words"].extend(add)
                per_acc_direct[n] = add
                counts.append(len(add))
                used_direct.update(add)
            meta["direct_used"] = min(counts) if counts else 0
            meta["direct_words"] = sorted(used_direct)

    # 收口：每号必须正好 per 条。
    # 链是整组拿的（放不下就跳过），直采又要剔掉和链重复的词，两边都会留 1~6 条缺口；
    # 脚本按词表条数派搜索任务，少几条就真的少搜几次，所以这里统一补齐、裁齐。
    if meta["ai_words"] > 0 and per > 0:
        fill = [w for w in clean_pool if _direct_ok(w)]
        taken = set(fill)
        fill += [w for w in pool if w not in taken and _soft_ok(w)]
        taken = set(fill)
        fill += [w for w in pool if w not in taken]
        used_fill = set()            # 已经补给某个号的词：跨号互斥，补过的不能再补
        for n in names:
            item = mapping[n]
            chained = [w for c in item["chains"] if len(c) >= 2 for w in c]
            chained_set = set(chained)
            solo = [w for w in item["words"] if w not in chained_set]
            short = per - len(chained) - len(solo)
            if short > 0:
                have = set(item["words"])
                # 别的号已经拿走的「非直采」词，这个号也不能再补——除了直采词以外全部互斥。
                # 直采是每号从同一批热搜实体词里各抽的（用户明确放行），所以要从 others 里剔掉，
                # 否则会出现「A 的直采词挡住了 B 的补位」这种自找的缺条。
                others = set()
                for m2 in names:
                    if m2 == n:
                        continue
                    others |= (set(mapping[m2]["words"])
                               - set(per_acc_direct.get(m2, [])))
                bag = fill[:]
                random.shuffle(bag)
                add = [w for w in bag
                       if w not in have and w not in used_fill and w not in others][:short]
                solo.extend(add)
                used_fill.update(add)
            item["words"] = (chained + solo)[:per]
        # 裁过之后重新数直采（只数真正补进去、且裁完还在的），日志才不会自相矛盾：
        # 「实际直采 12 条/号」和明细里的「其中直采 8」说的是两件事——后者只数独立词。
        meta["direct_used"] = min(
            (len([w for w in per_acc_direct.get(n, []) if w in set(mapping[n]["words"])])
             for n in names), default=0)

    meta["source"] = source or "hotboard"
    return mapping, meta


def _hotwords_state_path():
    return os.path.join(HOTWORDS_DIR, "state.json")


def _read_hotwords_state():
    try:
        with open(_hotwords_state_path(), "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _acc_words(v):
    """账号条目里的扁平词表（兼容旧格式：直接是一个 list）"""
    if isinstance(v, dict):
        return list(v.get("words") or [])
    return list(v or [])


def _acc_chains(v):
    """账号条目里的「真话题链」（≥2 条）。补齐时产生的单条组不算链，
    脚本会当独立词随机抽，不会占用每轮 2 条链的名额。"""
    if isinstance(v, dict):
        return [list(c) for c in (v.get("chains") or []) if c and len(c) >= 2]
    return []


def _save_hotwords_state(day, source, mapping):
    try:
        Path(HOTWORDS_DIR).mkdir(parents=True, exist_ok=True)
        with open(_hotwords_state_path(), "w", encoding="utf-8") as f:
            json.dump({"date": day, "source": source,
                       "names": {k: len(_acc_words(v)) for k, v in mapping.items()},
                       "chains": {k: len(_acc_chains(v)) for k, v in mapping.items()},
                       "at": int(time.time() * 1000)}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"⚠️ 写搜索词状态失败：{e}")


def _write_hotwords(mapping, source, day, emails=None):
    """每账号一个文件（+ noVNC 静态目录双写），并写进内存供 47831 接口应答。
    `data[].title` 保持扁平（脚本兜底 / 旧版都能读）；
    `chains` 是话题链分组，脚本靠它把一组词连着搜。
    `emails` = {账号名: 邮箱}，写进 payload 并建「邮箱 → 词文件」索引，
    脚本改用邮箱取词，不再依赖目录名。"""
    emails = emails or {}
    for name, item in mapping.items():
        chains = _acc_chains(item)          # 只写 ≥2 条的组（单条从 data 里随机抽）
        words = list(item.get("words") or [w for c in chains for w in c])
        email = str(emails.get(name) or "").strip().lower()
        payload = {
            "name": name,
            "email": email,
            "date": day,
            "source": source,
            "count": len(words),
            "chains": chains,
            "accounts": len(mapping),          # 账号总数：脚本据此判断「兜底池是不是就是自己的」
            "generatedAt": int(time.time() * 1000),
            "data": [{"title": w} for w in words],
        }
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        _HOTWORDS_TEXT[name] = text
        if email:
            _HOTWORDS_EMAIL[email] = name
        for p in (os.path.join(HOTWORDS_DIR, f"{name}.json"),
                  os.path.join(HOTWORDS_SERVED_DIR, f"zy-hotwords-{name}.json")):
            try:
                Path(p).parent.mkdir(parents=True, exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
            except Exception as e:
                logger.warning(f"⚠️ 写搜索词文件失败 {p}: {e}")
    if mapping:
        # 兜底池 = 第一个账号的那份。**要打标记**：否则 `/zy-hotwords.json?name=X`
        # 没命中时，脚本拿到的是「名字写着 long 的内容」，会以为拿错了别人的词。
        # 单账号时兜底池其实就是本账号的词，脚本看到 fallback+accounts=1 就不报警。
        first = next(iter(mapping))
        src = _HOTWORDS_TEXT.get(first, "")
        if src:
            try:
                d = json.loads(src)
                d["fallback"] = True
                d["fallbackFrom"] = first
                _HOTWORDS_TEXT["_default"] = json.dumps(d, ensure_ascii=False, indent=2)
            except Exception:
                _HOTWORDS_TEXT["_default"] = src


def _load_hotwords_into_memory(names):
    """复用当天结果时把磁盘文件灌回内存（zy.py 重启后内存是空的）。
    同时从 payload 里的 email 重建「邮箱 → 账号名」索引，重启后按邮箱取词照样命中。"""
    for n in names:
        try:
            text = Path(os.path.join(HOTWORDS_DIR, f"{n}.json")).read_text(encoding="utf-8")
            if text.strip():
                _HOTWORDS_TEXT[n] = text
                try:
                    em = str((json.loads(text).get("email") or "")).strip().lower()
                    if em:
                        _HOTWORDS_EMAIL[em] = n
                except Exception:
                    pass
        except Exception:
            pass
    if not _HOTWORDS_TEXT.get("_default"):
        # 兜底池同样要打标记：否则脚本拿到的是「名字写着 long 的内容」，
        # 会以为拿错了别人的词（单账号时兜底池其实就是自己的）。
        for n in names:
            if _HOTWORDS_TEXT.get(n):
                try:
                    d = json.loads(_HOTWORDS_TEXT[n])
                    d["fallback"] = True
                    d["fallbackFrom"] = n
                    _HOTWORDS_TEXT["_default"] = json.dumps(d, ensure_ascii=False, indent=2)
                except Exception:
                    _HOTWORDS_TEXT["_default"] = _HOTWORDS_TEXT[n]
                break


def generate_hotwords(accounts):
    """启动前生成每账号的当日搜索词：热搜抓取 → AI 改写 → 分发。
    AI 未配置/失败/额度不足/超时 → 一律用热搜词兜底，任何异常都不阻断签到。"""
    if not AI_HOTWORDS_ENABLE:
        logger.info("· 每日搜索词：已关闭（AI_HOTWORDS_ENABLE=0）")
        return
    names = [str(a.get("name") or "").strip() for a in accounts if a.get("name")]
    if not names:
        return
    # 账号名 → 邮箱：脚本按邮箱取词（目录名会变、本地可能记错，邮箱不会）
    emails = {}
    for a in accounts:
        n = str(a.get("name") or "").strip()
        em = str(a.get("email") or "").strip().lower()
        if n and em:
            emails[n] = em
    day = time.strftime("%Y-%m-%d")
    per = AI_WORDS_PER_ACCOUNT

    # 同一天多次拉起：直接复用，别重复烧 token
    if HOTWORDS_REUSE_DAY:
        st = _read_hotwords_state()
        got = st.get("names") or {}
        if st.get("date") == day and all(got.get(n, 0) >= max(20, per // 2) for n in names):
            _load_hotwords_into_memory(names)
            # 旧文件里可能没有 email 字段（1.2.29 之前生成的），用配置里的邮箱补索引，
            # 否则脚本按邮箱请求会落到兜底池。
            for n, em in emails.items():
                if _HOTWORDS_TEXT.get(n):
                    _HOTWORDS_EMAIL[em] = n
            logger.info(f"🔤 复用今日搜索词：{len(names)} 个账号（{day}，{st.get('source')}），不再重复生成")
            return

    n_direct = max(0, min(int(round(per * HOTWORD_DIRECT_RATIO)), per - 10))
    logger.info(f"🔤 每日搜索词：每账号 {per} 条（AI {per - n_direct} + 直采 {n_direct}），"
                f"共 {len(names)} 个账号"
                f"（{('模型 ' + AI_MODEL_LABEL) if _ai_has_key() else '未配 AI_API_KEY，走热搜'}）")

    t0 = time.time()
    mapping, meta = _build_word_mapping(names, per)
    if meta["error"]:
        logger.warning(f"   ⚠️ {meta['error']} → 这部分改用热搜词兜底")
    if meta["ai_words"]:
        u = meta["usage"] or {}
        logger.info(f"   🤖 AI 生成 {meta['ai_words']} 条 / {meta['chains']} 组链"
                    f"（词源目标 {meta['want']} 条，{AI_MODEL_LABEL}，"
                    f"{time.time()-t0:.1f}s，token 入 {u.get('prompt_tokens', '?')}"
                    f" / 出 {u.get('completion_tokens', '?')}）")
    if meta["direct_used"]:
        logger.info(f"   📌 直采 {meta['direct_used']} 条/号（候选 {meta['direct_cand']} 条，"
                    f"已剔媒体腔 / 不在 {HOTWORD_DIRECT_MINLEN}~{HOTWORD_DIRECT_MAXLEN} 字的标题）")
    elif meta["direct"]:
        logger.info(f"   📌 想直采 {meta['direct']} 条/号，可用候选只有 {meta['direct_cand']} 条"
                    f" → 差额由热搜词补")
    if meta.get("loose_words"):
        logger.warning(f"   ⚠️ 其中 {meta['loose_words']} 条是未过滤的热搜词"
                       f"（干净词不够凑满 {per} 条，AI 正常时不会出现）")
    if meta["source"] == "none":
        logger.warning("   ⚠️ 既没拿到 AI 词也没拿到热搜词 → 脚本会用自带词池，不影响签到")
        return

    source = meta["source"]
    _write_hotwords(mapping, source, day, emails)
    _save_hotwords_state(day, source, mapping)
    for n in names:
        cw, cc = len(_acc_words(mapping[n])), len(_acc_chains(mapping[n]))
        tag = emails.get(n) or f"name={n}"
        logger.info(f"   ✅ {n:<10} {cw:>3} 条 / {cc:>2} 组链 → {HOTWORDS_DIR}/{n}.json"
                    f"（接口 /zy-hotwords.json?email={tag}）")
    if len(names) > 1:
        sets = [set(_acc_words(v)) for v in mapping.values()]
        dup = len(names) - len({frozenset(s) for s in sets})
        if dup:
            logger.warning(f"   ⚠️ 有 {dup} 个账号的词表完全相同（词池太小），建议调大 AI_WORDS_PER_ACCOUNT")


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
_ACCOUNT_DONE = {}        # name -> True（含「已完成」与「零输出被关」两种）
_ACCOUNT_FAILED = set()   # name（因长时间零输出被关掉的账号，收尾要如实说明）
_ACCOUNT_LOCK = threading.Lock()
_ALL_DONE = threading.Event()

# 「脚本在跑」脚印：任一该账号的用户脚本日志（含 QLREPORT）都算数。
# 只要有一条，就说明脚本确实运行了，不再触发「完全没跑」告警。
_WATCH_START = {}          # name -> 开始监视时刻（浏览器启动完成时登记）
_SCRIPT_FOOTPRINT = {}     # name -> True（采集到该账号任意用户脚本日志）
_LAST_LOG_TS = {}          # name -> 最近一条用户脚本日志的时刻（用于「跑到一半停摆」判断）
_FIRST_LOG_TS = {}         # name -> 首条用户脚本日志的时刻（脚本已加载好的信号，用于校准时机）
_CALIBRATED = threading.Event()   # 本次运行是否已做过「开跑前版本校准」
# 扩展包「本地固定目录」的预检结果（全进程一份，与账号无关）。
# 两段式（2026-11-22 定的口径）：
#   ① 进程一启动就去 GitHub（走加速站）把最新脚本猫扩展下载 + 解包到本地固定目录，
#      这一步不读浏览器、也不跟浏览器比对；
#   ② 浏览器起来后，每个账号只比「浏览器里已装版本 vs 本地目录版本」，
#      一致 → 继续校准用户脚本 → 放行任务。
# 以前是「部署完一个账号就去 GitHub 比一次」，4 个账号各查一遍、5MB 包挤在开跑前后下，
# 日志里「提示升级」要 100 秒后才出现。
_EXT_BUNDLE = {}
_EXT_BUNDLE_AT = 0.0
_EXT_BUNDLE_LOCK = threading.Lock()
# 启动预检的间隔：同一进程内重复调用（启动一次 + 开跑前复核一次）不重查、不重下
SC_EXT_PREP_MIN_GAP = int(os.getenv("SC_EXT_PREP_MIN_GAP", "300") or 300)
_NORUN_ALERTED = set()     # 已告警过的账号，避免每轮检查都重复弹
_NORUN_WAKE = threading.Event()   # 采集侧发现沙箱报错 → 立刻叫醒守护，不等轮询
_SANDBOX_ERR = {}          # name -> (ts, msg) 脚本猫后台沙箱握手失败等内部错误
_NORUN_FIX = {}            # name -> {"stage", "next"} 零脚印分阶段自愈进度
_STALL_ALERTED = {}        # name -> 上次「停摆」告警时刻（隔一段时间才重复告警/重试修复）
_STALL_TRIES = {}          # name -> 已经尝试过几次自动修复（第 2 次起改成 reload 扩展）
_NORUN_LOCK = threading.Lock()
# name -> 这一轮「真正在执行」的起始时刻（0 = 当前没有在跑）
# 用途：开跑前版本校准会重建脚本猫后台上下文，正在跑的那一轮会被直接掐断，
# 所以校准必须等所有账号都处于「轮次之间」的空窗。
_ROUND_BUSY = {}

# 脚本「跑到一半彻底停摆」判定：某账号最近一条脚本日志已经过去多少分钟
# （STALL_ALERT_MIN 统一在文件上方常量区定义，默认 50，按 30 分钟节拍定）
# 停摆后是否尝试自动修复（重新确认脚本已启用 → 必要时 reload 扩展），默认开
SC_STALL_REPAIR = os.getenv("SC_STALL_REPAIR", "1") in ("1", "true", "yes", "on")
# 同一账号两次停摆告警/修复之间的最小间隔（分钟），避免把 CDP 打爆
STALL_ALERT_EVERY_MIN = int(os.getenv("STALL_ALERT_EVERY_MIN", "60"))


def mark_script_footprint(name):
    """采集到该账号任意用户脚本日志时调用：记下脚本确实在跑"""
    with _NORUN_LOCK:
        _SCRIPT_FOOTPRINT[name] = True
        _FIRST_LOG_TS.setdefault(name, time.time())
        _LAST_LOG_TS[name] = time.time()


def _rounds_busy():
    with _NORUN_LOCK:
        return {n: t for n, t in _ROUND_BUSY.items() if t}


def _wait_rounds_idle(timeout: float) -> bool:
    """等所有账号的「这一轮」跑完 —— 轮次之间才是安全的校准窗口。

    为什么要等：校准里的 reload 扩展 / 更新脚本会重建脚本猫的后台上下文，
    正在跑的那一轮会当场断掉，剩下的任务只能等下一个执行点（线上 20:45 那次
    long 就是这样白丢了一轮）。返回 True=都空闲；False=等到超时还有人在跑。
    """
    end = time.time() + max(0, timeout)
    logged = False
    while True:
        busy = _rounds_busy()
        if not busy:
            return True
        if time.time() >= end:
            return False
        if not logged:
            logged = True
            logger.info(f"⏳ 账号 {'、'.join(sorted(busy))} 正在执行本轮任务，"
                        f"等这一轮跑完再校准（最多等 {int(timeout)} 秒："
                        f"校准会重建后台上下文，中途插进去会把这一轮掐断）")
        if _TERMINATED or _ALL_DONE.is_set():
            return False
        time.sleep(3)


def _on_account_done(name, data, reason="任务全部完成", ok=True):
    """账号收尾：关闭该浏览器 → 全部收尾则汇总通知并停止

    reason 只影响日志用词（达标 / 今日无待办休眠 / 零输出被关），关闭逻辑一致。
    ok=False 表示「不是真的做完」（长时间零输出，关掉省资源）：
    不发明「今日任务已完成」的通知，收尾汇总里也会单独列出来。
    """
    with _ACCOUNT_LOCK:
        if _ACCOUNT_DONE.get(name):
            return
        _ACCOUNT_DONE[name] = True
        _ACCOUNT_END_DATA[name] = data
        if not ok:
            _ACCOUNT_FAILED.add(name)
        info = _ACCOUNT_BROWSERS.get(name)
    if info and (info.get("port") or info.get("pid")):
        delay = max(0, SC_CLOSE_DELAY)
        # v1.1.7 修复：这里以前只从 _ACCOUNT_BROWSERS 取 pid/port，没存 user_dir，
        # 于是 close_browser(None, port) 在 CDP 可用时侥幸能关，CDP 一连不上就
        # 连 profile 进程都找不到 —— 用户看到的是「任务完成了浏览器还开着」。
        # 先取登记值，再按账号名兜底拼出 profile 路径，确保 100% 有关闭目标。
        user_dir = info.get("user_dir") or os.path.join(
            CHROME_USER_DATA_BASE, f"user-{name}")
        port = info.get("port") or 0

        def _close_later():
            logger.info(f"✅ 账号 {name} {reason} → 关闭它的浏览器"
                        + (f"（先等 {delay} 秒让脚本收尾）" if delay else ""))
            try:
                close_browser(user_dir, port)
                # close_browser 内部已按 profile 精确清理；这里再查一次，
                # 防止 CDP 只关掉了页面而浏览器主进程还赖着不走。
                if user_dir and get_running_pid(user_dir):
                    logger.warning(f"  ⚠️ 账号 {name} 浏览器仍未退出，补做 profile 精确清理")
                    kill_all_for_profile(user_dir)
            except Exception as e:
                logger.debug(f"  关闭 {name} 浏览器异常: {e}")

        if not SC_CLOSE_ON_DONE and ok:
            logger.info(f"ℹ️ 账号 {name} {reason}，但 SC_CLOSE_ON_DONE=0 → 暂不关它的浏览器")
        elif delay:
            # QLREPORT-END 打在每轮汇总里，紧接着还有 finish()/状态落盘/「本轮结束」日志。
            # 立刻关浏览器会把这段尾巴切掉，还会让轮次忙标记永远停在「忙」。
            t = threading.Timer(delay, _close_later)
            t.daemon = True
            t.start()
        else:
            _close_later()
    if data is None and ok:
        # 休眠场景（任务早已完成、本次只是复检）→ 关闭浏览器并通知，节省资源
        send("【账号完成】", f"✅ 账号 {name} 今日任务已完成，浏览器已关闭（休眠节省资源）。")
    with _ACCOUNT_LOCK:
        remaining = [n for n, _ in _ACCOUNT_BROWSERS.items() if not _ACCOUNT_DONE.get(n)]
        all_names = list(_ACCOUNT_BROWSERS.keys())
    if not remaining and all_names:
        with _ACCOUNT_LOCK:
            failed = set(_ACCOUNT_FAILED)
        parts = []
        for n in all_names:
            d = _ACCOUNT_END_DATA.get(n)
            if d:
                parts.append(f"【{n}】\n" + _fmt_end_report(d))
            elif n in failed:
                parts.append(f"【{n}】\n⚠️ 长时间没有脚本日志，已关闭浏览器（未确认完成）")
            else:
                parts.append(f"【{n}】\n已完成")
        if failed:
            if len(failed) >= len(all_names):
                head_line = f"⚠️ 全部 {len(all_names)} 个账号长时间没有输出，已关闭浏览器（今日任务未完成）。"
            else:
                head_line = (f"⚠️ {len(failed)}/{len(all_names)} 个账号长时间没有输出，"
                             f"已关闭浏览器；其余已完成。")
            send("【任务结束】全部账号已收尾", head_line + "\n\n" + "\n\n".join(parts))
        else:
            send("【任务完成】全部账号已完成", "✅ 全部账号任务已完成！\n\n" + "\n\n".join(parts))
        _ALL_DONE.set()


# ==============================================
# 📈 每轮进度读数：判断「跑着但没动」用
# ==============================================
# 脚本每轮结束会打一条汇总（非达标时走 Utils.log("📊", …)）：
#   本轮结果 · 还差 2 项 ↵ 📋 阅读 · ⏳ 12/30 ↵ 🔍 PC 搜索 · ⏳ 18/30
#   ↵ 💰 今日获取 +45 · 总积分 4098 ↵ ✅ 达标 5/7 · ⏱️ 用时 320 秒
# 这几个数字就是最可靠的「进度指纹」：变了说明还在干活，连续几轮不变说明卡住了。
_RE_PC = re.compile(r"PC\s*搜索[^0-9]*(\d+)\s*/\s*(\d+)")
_RE_MOB = re.compile(r"手机搜索[^0-9]*(\d+)\s*/\s*(\d+)")
_RE_READ = re.compile(r"阅读[^0-9]*(\d+)\s*/\s*(\d+)")
_RE_GOAL = re.compile(r"达标\s*(\d+)\s*/\s*(\d+)")
_RE_TOTAL = re.compile(r"总积分\s*(\d+)")
_RE_GAIN = re.compile(r"今日获取\s*\+\s*(\d+)")
_RE_LEFT = re.compile(r"还差\s*(\d+)\s*项")

_PROGRESS = {}   # name -> {"sig": tuple, "same": int, "at": ts, "text": str}
# 空转轮标记：本轮「份额掷到 0」就记一笔，等这轮的汇总行到了把停滞计数清零。
# 脚本 v1.3.2 起每轮份额是随机掷的、允许 0（searchShare()/readShare()），
# 掷到 0 的那一轮脚本自己就不碰这项 —— 读数当然不动，那是「没机会变」，不是「卡住」。
# 不认这个标记，就会把「PC 已满 + 阅读份额掷 0」的正常空转轮当成停滞关掉浏览器。
_IDLE = {}       # name -> True（只在本轮内有效，汇总行或新一轮开始时清掉）
_RE_IDLE = re.compile(r"本轮(阅读|搜索)份额掷到 0")
# zy.py 1.2.45（配脚本 1.3.39）：配额满 60 分后还要随机「额外多搜」几次，那几轮分/积分本来就不会动
# （配额已满服务端不再计分），汇总行会带「额外多搜 a/b，还差 n 次」——同样不算停滞证据。
_RE_EXTRA_SEARCH = re.compile(r"额外多搜\s*\d+\s*/\s*\d+[^↵\n]*还差\s*\d+\s*次")

# 汇总行里「只能等时间/服务端、脚本自己推不动」的缺口项。
# 实测：账号全部实质任务达标后只剩 Edge 连签待服务端确认（达标 5/6、Edge 0/30），
# 这种读数连续几轮不变是正常的，若当成停滞会把还在重试的浏览器误关掉（11-24 joe/marvin-1）。
_WAIT_GAP_KEYS = ("Edge", "月度计划")
# 这些是「脚本本该能推进」的实质任务；只要其中一个还是 ⏳，就仍是真·停滞候选。
_ACTIVE_GAP_KEYS = ("阅读", "搜索", "活动卡片", "每日活动", "桌面", "签到", "领取积分")


def _waiting_only_gap(line):
    """本轮汇总的 ⏳ 缺口是否全是「等待型」项（Edge 确认 / 月度按天解锁）。

    脚本用 ↵（或真实换行）分隔各项、项内用 · 连接，所以先按 ↵ 切成一项一项，
    逐项判断，避免跨项误匹配。任一实质任务还是 ⏳ → 返回 False（照旧可判停滞）；
    只有全部 ⏳ 项都落在等待型白名单里才返回 True。
    """
    items = [s for s in line.replace("\n", "↵").split("↵") if "⏳" in s]
    if not items:
        return False
    for it in items:
        if any(k in it for k in _ACTIVE_GAP_KEYS):
            return False
    return all(any(k in it for k in _WAIT_GAP_KEYS) for it in items)


def _parse_round_progress(line):
    """从一条日志里抠本轮进度；不是「本轮汇总」就返回 None。

    只认同时带「达标 x/y」或「总积分 N」的行，避免把零散日志当读数
    （否则一轮里多条日志会让「连续几轮没变」的计数失真）。
    """
    if not line or ("达标" not in line and "总积分" not in line):
        return None
    vals, bits = {}, []
    m = _RE_GOAL.search(line)
    if m:
        vals["goal"] = (int(m.group(1)), int(m.group(2)))
        bits.append(f"达标 {m.group(1)}/{m.group(2)}")
    m = _RE_READ.search(line)
    if m:
        vals["read"] = (int(m.group(1)), int(m.group(2)))
        bits.append(f"阅读 {m.group(1)}/{m.group(2)}")
    m = _RE_PC.search(line)
    if m:
        vals["pc"] = (int(m.group(1)), int(m.group(2)))
        bits.append(f"PC {m.group(1)}/{m.group(2)}")
    m = _RE_MOB.search(line)
    if m:
        vals["mob"] = (int(m.group(1)), int(m.group(2)))
        bits.append(f"手机 {m.group(1)}/{m.group(2)}")
    m = _RE_TOTAL.search(line)
    if m:
        vals["total"] = int(m.group(1))
        bits.append(f"总积分 {m.group(1)}")
    m = _RE_GAIN.search(line)
    if m:
        vals["gain"] = int(m.group(1))
        bits.append(f"今日 +{m.group(1)}")
    m = _RE_LEFT.search(line)
    if m:
        bits.append(f"还差 {m.group(1)} 项")
    if "goal" not in vals and "total" not in vals:
        return None
    sig = tuple(sorted(vals.items()))
    return {"sig": sig, "text": " · ".join(bits), "waiting": _waiting_only_gap(line)}


def _note_progress(name, line):
    """记一条进度读数；同一条汇总连续几次一样就提示 / 判定停滞。

    只在「读完一轮汇总」时被调用（见 _sc_reader 的日志循环）。
    """
    parsed = _parse_round_progress(line)
    if not parsed:
        return
    now = time.time()
    with _NORUN_LOCK:
        if _ACCOUNT_DONE.get(name):
            return
        ent = _PROGRESS.get(name) or {}
        same = int(ent.get("same") or 0)
        prev_same = same
        idle = bool(_IDLE.pop(name, False))
        idle_used = False
        extra_wait = bool(_RE_EXTRA_SEARCH.search(line or ""))
        sig_next = parsed["sig"]
        if parsed["waiting"]:
            # 缺口只剩「等时间/等服务端确认」的项（Edge 连签 / 月度按天解锁）：
            # 读数不变是正常的，不是卡住。清零计数，绝不判停滞、不关浏览器。
            # 否则会把全部实质任务已达标、只差 Edge 确认的账号误伤（11-24 joe/marvin-1）。
            same = 0
        elif extra_wait:
            # 配额已满、正在做「额外多搜」（v1.3.39）：积分/进度不动是预期，不计停滞
            same = 0
            sig_next = None
        elif idle:
            # 本轮份额掷到 0：脚本按设计就没碰这项，读数不动是必然的，不能当停滞证据。
            # 计数清零，并把 sig 置空 —— 让下一轮按「第一次见」重新数，
            # 空转轮自己也不占一个计数位（否则它只是把 3 轮变成 4 轮，等于没豁免）。
            same = 0
            sig_next = None
            idle_used = True
        else:
            same = same + 1 if ent.get("sig") == parsed["sig"] else 0
        _PROGRESS[name] = {"sig": sig_next, "same": same,
                           "at": now, "text": parsed["text"]}
        text = parsed["text"]
    if idle_used and prev_same:
        # 只在「确实把计数降下来」时提一句，免得每个空转轮都刷一行
        logger.info(f"🌙 账号 {name} 本轮份额掷到 0（空转轮），停滞计数 {prev_same} → 0："
                    f"这项脚本按设计就没碰，不算没进展")
    rounds = same + 1          # 含当前这一轮：连续 rounds 轮读数相同

    if rounds <= 1:
        return
    need = SC_STUCK_READS
    if need <= 0:
        # 关掉了「按进度判停滞」：连提示也不打，免得每轮刷一行
        return
    if rounds < need:
        # 还没到判定线：给个提示，别刷屏（只在新的一轮「又没变」时打一行）
        logger.info(f"⏳ 账号 {name} 连续 {rounds} 轮进度没变化（{text}）"
                    f"，再连续 {need - rounds} 轮仍无进展就判定停滞")
        return

    # 到线：先把运行情况打出来（关掉浏览器后就再没有日志了，这是事后排查的线索），
    # 再给一句结论，最后关浏览器。
    logger.warning(f"⚠️ 账号 {name} 连续 {rounds} 轮进度没变化（{text}）"
                   f"→ 判定停滞（阈值 {need} 轮）")
    _print_run_status(focus=name, why=f"{name} 连续 {rounds} 轮进度没变化")
    send(f"【账号止损】{name} 进度停滞",
         f"账号 {name} 连续 {rounds} 轮读数完全一样，已判定停滞并关闭浏览器：\n{text}\n\n"
         f"常见原因：剩下的任务补不上（锁卡 / 国际版没下发 hash / 桌面任务缺 Chrome），"
         f"脚本每轮都在重复查同一份结果。\n"
         f"其余账号继续跑；排查完想让它在下一轮恢复：面板重新跑一次任务即可。")
    _on_account_done(name, None, ok=False, reason=f"连续 {rounds} 轮进度没变化（停滞）")


def _print_run_status(focus=None, why=""):
    """打印一次「任务运行情况」总览：每个账号的进度、最后日志、连续无变化轮数。

    关闭浏览器前调用。关掉之后这个账号就再也不会出现在日志里了，
    所以这几行是事后判断「它到底干到哪一步」的唯一依据。
    """
    now = time.time()
    focus = focus or ()
    if isinstance(focus, str):
        focus = (focus,)
    focus = set(focus)
    with _ACCOUNT_LOCK:
        names = list(_ACCOUNT_BROWSERS.keys())
        done = dict(_ACCOUNT_DONE)
        failed = set(_ACCOUNT_FAILED)
    with _NORUN_LOCK:
        prog = {n: dict(v) for n, v in _PROGRESS.items()}
        last = dict(_LAST_LOG_TS)
        watch = dict(_WATCH_START)
    started = min(watch.values()) if watch else 0
    head = "📋 任务运行情况"
    if started:
        head += f"（已跑 {_fmt_dur(now - started)}）"
    if why:
        head += f" · 触发原因：{why}"
    logger.info(head)
    if not names:
        logger.info("   （没有登记在册的浏览器）")
        return
    for n in names:
        bits = []
        if n in failed:
            bits.append("⚠️ 已止损")
        elif done.get(n):
            bits.append("✅ 已完成")
        else:
            bits.append("进行中")
        ent = prog.get(n) or {}
        if ent.get("text"):
            bits.append(ent["text"])
            if ent.get("same"):
                bits.append(f"连续 {int(ent['same']) + 1} 轮无变化")
        ts = last.get(n)
        if ts:
            bits.append(f"最后日志 {int((now - ts) / 60)} 分钟前")
        elif watch.get(n):
            bits.append(f"从未有日志（启动 {int((now - watch[n]) / 60)} 分钟）")
        line = f"   {'▶' if n in focus else ' '} {n:<10} " + " · ".join(bits)
        if n in focus:
            line += "   ← 本次关闭"
        logger.info(line)


# 脚本猫自己写进日志表的「管理动作」文案（不是用户脚本的输出）。
# 2026-12-09：两个账号全下午只留下 install success / silent update script 这两条
# 「带脚本名」的日志，被当成「脚本跑过」的脚印，于是「完全没跑」那条告警整场没触发。
_SC_OP_MSG = {
    "install success", "install script", "silent update script",
    "silent update success", "enable script", "disable script",
}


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
                                        # 无脚本名的内部日志：以前整条丢弃，于是 12-15 long 那种
                                        # 「offscreen-sandbox-handshake 超时」致命信息前台完全看不到。
                                        # 错误类（尤其沙箱/offscreen）照常打印并记下故障，立刻叫醒守护自愈。
                                        if not sname:
                                            m0 = (lg.get("m") or "").replace("\n", " ↵ ")
                                            low0 = (m0 + " " + comp).lower()
                                            if lvl == "error" or "sandbox" in low0:
                                                ts0 = lg.get("t") or 0
                                                tt0 = time.strftime("%H:%M:%S", time.localtime(ts0 / 1000)) if ts0 else "--:--:--"
                                                print(f"[{tt0}] [{name}] [内部:{comp or 'scriptcat'}] {m0}", flush=True)
                                                if "sandbox" in low0 or "offscreen" in low0:
                                                    with _NORUN_LOCK:
                                                        _SANDBOX_ERR[name] = (time.time(), m0[:200])
                                                    _NORUN_WAKE.set()
                                                if lvl == "error":
                                                    errs.append(f"ScriptCat内部: {m0}")
                                            continue
                                        # 脚印：有用户脚本日志 = 脚本确实在跑（用于「完全没跑」告警兜底）
                                        # 但脚本猫自己的安装/更新提示不算脚印：它只能证明「脚本装上了」，
                                        # 不能证明「脚本跑起来了」。2026-12-09 两个账号全下午就只留下
                                        # install success / silent update script，把「完全没跑」告警整场
                                        # 挡掉了，只剩 50 分钟后的「跑到一半停摆」误报。
                                        if comp and comp != "GM_log":
                                            tag = f"内部[{comp}]"
                                        else:
                                            tag = sname[:40]
                                        line = (lg.get("m") or "").replace("\n", " ↵ ")
                                        if line.strip().lower() not in _SC_OP_MSG:
                                            mark_script_footprint(name)
                                        # 轮次忙/闲：校准（reload 扩展 / 更新脚本）会重建后台上下文，
                                        # 正在跑的那一轮会被掐断。用脚本自己的开始/结束日志判断空窗。
                                        try:
                                            if "本轮进入执行流程" in line:
                                                with _NORUN_LOCK:
                                                    _ROUND_BUSY[name] = time.time()
                                                    _IDLE.pop(name, None)   # 新一轮：清上一轮的残留标记
                                            elif "本轮结束" in line or "本轮已释放" in line:
                                                with _NORUN_LOCK:
                                                    _ROUND_BUSY[name] = 0
                                            elif _RE_IDLE.search(line):
                                                # 本轮某项份额掷到 0：这轮的汇总行到了要给停滞计数清零
                                                with _NORUN_LOCK:
                                                    _IDLE[name] = True
                                        except Exception:
                                            pass
                                        if line.startswith("[QLREPORT-"):
                                            # QLREPORT 结构化报告：不打印，仅走通知
                                            _handle_ql_report(name, line)
                                            continue
                                        # 休眠日志 = 该账号今日任务早已完成、本次只是复检 → 直接关闭浏览器节省资源
                                        if "今日所选任务已全部完成" in line and "休眠" in line:
                                            _on_account_done(name, None, reason="今日无待办（休眠）")
                                        # 每轮汇总里的数字变化 → 判断「跑着但一点没进展」
                                        try:
                                            _note_progress(name, line)
                                        except Exception:
                                            pass
                                        ts = lg.get("t") or 0
                                        tt = time.strftime("%H:%M:%S", time.localtime(ts / 1000)) if ts else "--:--:--"
                                        # 空敲门心跳：只拦前台打印，脚印/游标/完成判定都不受影响
                                        if (SC_HIDE_HEARTBEAT
                                                and lvl == "info"
                                                and line.strip() == "exec script complete"):
                                            pass
                                        else:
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


def _stall_repair(name, port, attempt):
    """账号跑到一半停摆时的自动修复（只碰扩展/脚本启用状态，不关浏览器）。

    attempt=1：确认「脚本还在、还启用」——静默更新后脚本可能被更新成关闭状态，
               cron 就再也不敲门了（实跑日志里 marvin 15:04 更新成功后彻底静默）。
    attempt≥2：reload 一次扩展（让后台 SW 重建、cron 重新挂上）+ 主动触发一次运行。
               只 reload 是不够的：2026-12-09 dehongliu / long 各 reload 两次都没恢复，
               因为 reload 只重建后台上下文、并不发起执行；真正能把它叫醒的是
               脚本猫自己的「立即运行」通道（sc_deploy.run_script）。

    返回 (ok, detail)。任何异常都只记日志，绝不影响主任务。
    """
    sd = _load_sc_deploy()
    if not sd:
        return False, "sc_deploy.py 不可用"
    try:
        log = lambda m: logger.info("    " + str(m).strip())
        res = sd.ensure_browser(port, ext_dir=_scriptcat_ext_dir(None), user_dir=None,
                                script_id=SC_SCRIPT_ID, name_hint=SC_SCRIPT_NAME,
                                grant=False, run=False, log=log)
        if not res.get("ok"):
            return False, str(res.get("detail") or "ensure_browser 未成功")
        ext_id = res.get("ext_id")
        if attempt >= 2:
            bits = []
            if ext_id:
                ok = sd.reload_ext(port, ext_id, log=log)
                bits.append(("已 reload 扩展 %s" % ext_id) if ok else "reload 扩展失败")
                if ok:
                    time.sleep(3)      # 等后台 SW 重建完再触发，否则触发会打空
            kicked = _kick_script(name, port, why="静默止损")
            bits.append("已主动触发一次运行" if kicked else "主动触发未成功")
            return kicked, "；".join(bits)
        return True, "脚本已确认存在且启用（v%s）" % (res.get("version") or "?")
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)


def _reload_ext_for_selfheal(port, user_dir=None):
    """reload 脚本猫扩展（同路径同 ID，Cookie 授权与脚本都保留）→ 重建 SW/offscreen 宿主。
    用于沙箱握手失败：ScriptCat 一旦握手超时就会「proceeding without a verified sandbox
    channel」，之后所有 runScript 都被静默丢弃，只有重载扩展或重启浏览器才能恢复。"""
    sd = _load_sc_deploy()
    if not sd or not port:
        return False, "sc_deploy 不可用或端口为空"
    try:
        eid = sd.resolve_ext_id(port, ext_dir=_scriptcat_ext_dir(user_dir),
                                user_dir=user_dir, guess=False)
        if not eid:
            return False, "认不到脚本猫扩展 ID"
        ok = sd.reload_ext(port, eid, log=lambda m: logger.info("    " + str(m).strip()))
        if ok:
            time.sleep(3)      # 等 SW / offscreen 重建完再触发
        return bool(ok), (f"已 reload 扩展 {eid}" if ok else "reload 扩展失败")
    except Exception as e:
        return False, f"reload 扩展异常: {e}"


def _restart_browser_for_selfheal(name, port, user_dir):
    """零脚印自愈最后一步：关掉旧浏览器 → 重新拉起 → 等就绪 → 确保脚本就绪。"""
    if not user_dir:
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
    try:
        close_browser(user_dir, port)
    except Exception as e:
        logger.warning(f"    · 关闭旧浏览器异常（继续重启）: {e}")
    time.sleep(2)
    try:
        proc = launch_chrome(user_dir, port, headless=True)
        wait_browser_ready(user_dir, port, timeout=40)
        with _ACCOUNT_LOCK:
            _ACCOUNT_BROWSERS[name] = {"pid": proc.pid, "port": port, "user_dir": user_dir}
        _ensure_script_deploy(name, user_dir, port, run=False)
        return True, f"已重启浏览器（PID={proc.pid}）"
    except Exception as e:
        return False, f"重启浏览器失败: {e}"


def _no_run_selfheal_step(name, port, user_dir, action):
    """执行一步零脚印自愈，返回 (ok, detail)。"""
    if action == "kick":
        ok = _kick_script(name, port, why="零脚印自愈", force=True)
        return ok, ("已再次触发立即运行" if ok else "再次触发立即运行失败")
    if action == "reload":
        ok, detail = _reload_ext_for_selfheal(port, user_dir)
        kicked = _kick_script(name, port, why="沙箱重建", force=True) if port else False
        return kicked, detail + ("；已重新触发立即运行" if kicked else "；重新触发失败")
    if action == "restart":
        ok, detail = _restart_browser_for_selfheal(name, port, user_dir)
        kicked = _kick_script(name, port, why="重启后触发", force=True) if ok else False
        return kicked, detail + ("；已触发立即运行" if kicked else "；触发失败")
    return False, f"未知自愈动作 {action}"


def _no_run_watch():
    """🚨 脚本运行守护：两种异常各查一次。

    ① 完全没跑：浏览器已启动、过了宽限期，但从头到尾一条用户脚本日志都没有
       （连心跳都没有）→ 告警。一旦采集到任意脚印就永久跳过该账号（本次任务内）。
    ② 跑到一半停摆：本来有日志，但最近一条已经过去 STALL_ALERT_MIN 分钟，
       而账号还没报「全部完成」→ 告警 + 自动修复（见 _stall_repair）。
    ② 是实跑日志里那台 marvin 的写照：15:04 静默更新成功之后，它的浏览器一直开着，
    却再也不敲门 —— 三个多小时里 4 个账号只有 3 个在干活，光看「有没有脚印」的
    ① 号检查是发现不了的（它早就有脚印了）。

    ③ 长时间零输出：连续 SC_IDLE_CLOSE_MIN 分钟一条日志都没有（默认 0=不启用）
       → 直接关掉这个账号的浏览器。② 是「先救」，③ 是「救不活就止损」：
       脚本报不出「全部完成」的账号会一直挂到收工，5 个账号就是 5 个常驻 Chromium。
       所以 ③ 排在 ② 前面判断，止损后 ② 不会再对已收尾的账号做修复。"""
    check_every = 20     # 每 20 秒检查一次（零脚印自愈要快；采集侧报错会立刻叫醒）
    while True:
        _NORUN_WAKE.wait(check_every)
        _NORUN_WAKE.clear()
        now = time.time()
        with _ACCOUNT_LOCK:
            names = list(_ACCOUNT_BROWSERS.keys())
            infos = {n: dict(_ACCOUNT_BROWSERS.get(n) or {}) for n in names}
            ports = {n: infos[n].get("port") for n in names}
            dirs = {n: infos[n].get("user_dir") for n in names}
            done = set(_ACCOUNT_DONE.keys())
        with _NORUN_LOCK:
            starts = dict(_WATCH_START)
            feet = set(_SCRIPT_FOOTPRINT)
            alerted = set(_NORUN_ALERTED)
            last_ts = dict(_LAST_LOG_TS)
            stall_alerted = dict(_STALL_ALERTED)
            sandbox = dict(_SANDBOX_ERR)
            fixes = {k: dict(v) for k, v in _NORUN_FIX.items()}

        # ── ① 完全没跑 / 脚本猫沙箱握手失败 → 分阶段自愈（v1.2.44）──
        #    部署时已经「立即运行」踢过一脚，过了 SC_NORUN_GRACE_SEC 秒仍零脚印就开修：
        #    有沙箱握手报错 → reload 扩展（重建后台宿主）→ 重启浏览器；
        #    没这条报错 → 先补踢 → reload 扩展 → 重启浏览器；都不行才告警。
        for n in names:
            if n in done or n in alerted:
                continue
            if n in feet:
                with _NORUN_LOCK:
                    _NORUN_FIX.pop(n, None)      # 已经出日志：清掉自愈进度
                continue
            started_at = starts.get(n)
            if not started_at:
                continue
            sb = sandbox.get(n)
            plan = ["reload", "restart"] if sb else ["kick", "reload", "restart"]
            fx = fixes.get(n) or {"stage": 0, "next": started_at + SC_NORUN_GRACE_SEC}
            if now < float(fx.get("next") or 0):
                continue
            stage = int(fx.get("stage") or 0) + 1
            if stage > len(plan):
                with _NORUN_LOCK:
                    _NORUN_ALERTED.add(n)
                    _NORUN_FIX.pop(n, None)
                why0 = (f"脚本猫后台沙箱握手失败（{sb[1][:80]}）" if sb
                        else f"{NO_RUN_GRACE_MIN} 分钟零脚印")
                logger.warning(f"🚨 账号 {n} 脚本未运行（{why0}），自愈 {len(plan)} 步都无效")
                send(f"【告警】账号 {n} 脚本未运行",
                     f"账号 {n} 的浏览器已启动，但{why0}；自动修复（{' → '.join(plan)}）都试过，"
                     f"仍没有任何脚本日志。\n"
                     f"请检查脚本猫扩展是否启用、脚本是否已打开，或该账号 Cookie 是否失效。")
                continue
            action = plan[stage - 1]
            label = {"kick": "再次立即运行", "reload": "reload 扩展重建沙箱",
                     "restart": "重启该账号浏览器"}[action]
            first = (f"脚本猫后台沙箱握手失败（{sb[1][:80]}）" if sb
                     else f"{SC_NORUN_GRACE_SEC} 秒零脚印")
            if SC_NORUN_REPAIR:
                logger.warning(f"🩺 账号 {n} {first} → 第 {stage}/{len(plan)} 步自愈：{label}")
                ok, detail = _no_run_selfheal_step(n, ports.get(n) or 0,
                                                   dirs.get(n) or "", action)
                logger.info(f"    {'✅' if ok else '⚠️'} {detail}")
                wait_s = 60 if action == "restart" else 45
            else:
                logger.warning(f"🩺 账号 {n} {first}（SC_NORUN_REPAIR=0，未自动修复）")
                detail, wait_s = "已关闭自动修复（SC_NORUN_REPAIR=0）", 60
            with _NORUN_LOCK:
                _NORUN_FIX[n] = {"stage": stage, "next": now + wait_s}

        # ── ③ 长时间零输出 → 直接关掉这个账号的浏览器 ──
        #   为什么放在 ② 之前：② 是「先试着救」（reload 扩展），救了两轮还不出声，
        #   再占着内存就没意义了。只有 SC_IDLE_CLOSE_MIN>0 时才启用。
        if SC_IDLE_CLOSE_MIN > 0:
            victims = []
            for n in names:
                if n in done or _ACCOUNT_DONE.get(n) or n not in ports:
                    continue
                # 基准点：有日志就用最近一条，从没出过声就用浏览器启动时刻
                ref = last_ts.get(n) or starts.get(n)
                if not ref or (now - ref) < SC_IDLE_CLOSE_MIN * 60:
                    continue
                victims.append((n, int((now - ref) / 60)))
            if victims:
                # 关掉之后这些账号就再没有日志了：先把所有账号跑到哪一步打一遍（一次，不按账号重复）
                _print_run_status(focus=[n for n, _ in victims],
                                  why="、".join(f"{n} 已静默 {s} 分钟" for n, s in victims))
            for n, silent in victims:
                logger.warning(f"🧹 账号 {n} 已 {silent} 分钟没有任何脚本日志"
                               f"（阈值 {SC_IDLE_CLOSE_MIN} 分钟）→ 关闭它的浏览器省资源"
                               f"（今天该账号的任务算放弃，其余账号不受影响）")
                send(f"【账号止损】{n} 长时间无输出",
                     f"账号 {n} 最近 {silent} 分钟没有任何脚本日志，已关闭它的浏览器省资源。\n"
                     f"该账号今日任务按「未完成」处理；其余账号继续跑。\n"
                     f"常见原因：桌面任务缺 Chrome、国际版活动没下发、Cookie 掉登录。\n"
                     f"排查完想让它在下一轮自动恢复：面板重新跑一次任务即可。")
                _on_account_done(n, None, ok=False,
                                 reason=f"长时间无输出（{silent} 分钟）")
                done.add(n)

        # ── ② 跑到一半停摆 ──
        if STALL_ALERT_MIN <= 0:
            continue
        for n in names:
            if n in done or _ACCOUNT_DONE.get(n) or n not in feet:
                continue
            ts = last_ts.get(n)
            if not ts or (now - ts) < STALL_ALERT_MIN * 60:
                # 已经恢复敲门：修复计数清零，下次停摆从「轻修复」重新开始
                if _STALL_TRIES.get(n):
                    with _NORUN_LOCK:
                        _STALL_TRIES[n] = 0
                        _STALL_ALERTED.pop(n, None)
                continue
            prev = stall_alerted.get(n) or 0
            if prev and (now - prev) < STALL_ALERT_EVERY_MIN * 60:
                continue
            with _NORUN_LOCK:
                _STALL_ALERTED[n] = now
                # 第几次修：1=只确认脚本启用，≥2=reload 扩展
                attempt = int(_STALL_TRIES.get(n) or 0) + 1
                _STALL_TRIES[n] = attempt
            silent_min = int((now - ts) / 60)
            logger.warning(f"🚨 账号 {n} 脚本已静默 {silent_min} 分钟"
                           f"（阈值 {STALL_ALERT_MIN} 分钟）→ 第 {attempt} 次自动修复尝试")
            ok, detail = (False, "已关闭自动修复（SC_STALL_REPAIR=0）")
            if SC_STALL_REPAIR and ports.get(n):
                ok, detail = _stall_repair(n, ports[n], attempt)
            if ok:
                logger.info(f"  ✅ 账号 {n} 修复完成：{detail}")
                send(f"【告警】账号 {n} 脚本停摆已尝试修复",
                     f"账号 {n} 最近 {silent_min} 分钟没有脚本日志，已自动处理：\n{detail}\n"
                     f"请留意后续是否恢复敲门（正常情况下每 20 分钟至少一轮任务日志）。")
            else:
                logger.warning(f"  ⚠️ 账号 {n} 自动修复未成功：{detail}")
                send(f"【告警】账号 {n} 脚本停摆",
                     f"账号 {n} 最近 {silent_min} 分钟没有任何脚本日志，自动修复失败：\n{detail}\n"
                     f"建议手动打开该账号浏览器，在脚本猫里确认脚本处于「启用」状态。")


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


def _pids_for_user_dir(user_dir: str) -> list:
    """精确找出所有「启动参数里 --user-data-dir 恰好等于 user_dir」的进程 PID。

    为什么不用 pgrep -f 子串匹配：user-marvin 是 user-marvin-1 的前缀，
    `pgrep -f "user-data-dir=/data/profiles/user-marvin"` 会把 marvin-1 的
    浏览器也抓进来；取第一个就串号（marvin 沿用 marvin-1 的 PID）。
    kill_all_for_profile 用同样的子串匹配更危险——切 GUI 清理 marvin 时
    会连 marvin-1 一起杀掉。
    这里逐进程读 /proc/<pid>/cmdline，按 NUL 切分参数后做「规范化后精确相等」
    比较（容忍尾随斜杠差异），彻底避开前缀命中。
    """
    want = os.path.normpath(user_dir)
    out = []
    try:
        names = os.listdir("/proc")
    except OSError:
        return out
    for name in names:
        if not name.isdigit():
            continue
        pid = int(name)
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                raw = f.read()
        except (OSError, IOError):
            continue
        if b"user-data-dir=" not in raw:      # 快速跳过绝大多数进程
            continue
        for arg in raw.split(b"\0"):
            if not arg.startswith(b"--user-data-dir="):
                continue
            got = os.path.normpath(arg.split(b"=", 1)[1].decode("utf-8", "replace"))
            if got == want:
                out.append(pid)
                break
    return out


def get_running_pid(user_dir: str):
    """返回使用该用户目录的浏览器主进程 PID（精确匹配 profile 路径，无则 None）。"""
    pids = _pids_for_user_dir(user_dir)
    return min(pids) if pids else None


def _proc_age_sec(pid: int):
    """该进程已经运行了多少秒（读 /proc/<pid>/stat 的 starttime 换算），取不到返回 None。

    为什么不用 psutil：容器里只有标准库，读 /proc 两个文件就够。
    starttime = 自开机以来的时钟滴答数，除以 CLK_TCK 再和 /proc/uptime 相减即年龄。
    也不用 profile 目录 mtime —— 浏览器一直在写 profile，mtime 永远是「刚刚」。
    """
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            raw = f.read().decode("utf-8", "replace")
        # comm 里可能带空格和括号，从最后一个 ')' 之后再切，字段才不会错位
        rest = raw[raw.rfind(")") + 2:].split()
        start_ticks = float(rest[19])          # 第 22 个字段（跳过 pid/comm/state 后索引 19）
        with open("/proc/uptime", "r") as f:
            uptime = float(f.read().split()[0])
        try:
            hz = float(os.sysconf("SC_CLK_TCK") or 100)
        except Exception:
            hz = 100.0
        return max(0.0, uptime - start_ticks / hz)
    except Exception:
        return None


def _browser_argv(pid: int) -> list:
    """读进程 /proc/<pid>/cmdline（浏览器真实启动参数）"""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            raw = f.read()
        return [a.decode("utf-8", "replace") for a in raw.split(b"\0") if a]
    except Exception:
        return []


def _browser_launch_mode(user_dir: str):
    """该 profile 正在运行的浏览器是「带界面」还是「无头」。

    为什么需要：GUI 模式最阴的一个坑是——上一轮残留的无头实例还在跑，
    `get_running_pid` 一看就「本次沿用」，于是永远不会有窗口，noVNC 桌面
    一片空白，日志却显示一切正常（浏览器确实在运行）。只有读 cmdline 里的
    --headless 才能区分。
    返回 ("headless"|"gui"|"unknown"|None, pid)。"""
    pid = get_running_pid(user_dir)
    if not pid:
        return None, None
    argv = _browser_argv(pid)
    if not argv:
        return "unknown", pid
    if any(a.startswith("--headless") for a in argv):
        return "headless", pid
    if any(a.startswith("--ozone-platform") or a == "--start-maximized" for a in argv):
        return "gui", pid
    return "unknown", pid


def _mode_label(mode) -> str:
    return {"headless": "无头（无窗口）", "gui": "带界面", "unknown": "未知"}.get(mode, "未运行")


def kill_all_for_profile(user_dir: str):
    """强制结束所有使用该用户目录的浏览器进程（含子进程树）。
    用于切换到 GUI 模式前彻底清理残留 headless 实例，避免与 GUI 抢 profile。
    用 _pids_for_user_dir 精确匹配 profile 路径，避免 user-marvin 前缀命中
    user-marvin-1 而误杀另一个账号的浏览器。"""
    try:
        pids = _pids_for_user_dir(user_dir)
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
    不改变已初始化 profile 的 UI 语言）。
    关键：若 Preferences 尚不存在（首次启动），必须提前创建并写入中文 intl 配置，
    否则浏览器会按默认英文创建 profile 导致 UI 固化为英文。"""
    try:
        prefs_path = os.path.join(user_dir, "Default", "Preferences")
        if os.path.exists(prefs_path):
            with open(prefs_path, "r", encoding="utf-8") as f:
                prefs = json.load(f)
        else:
            # 首次启动：预先创建中文 UI 配置，避免英文 profile 固化
            os.makedirs(os.path.dirname(prefs_path), exist_ok=True)
            prefs = {}
        intl = prefs.setdefault("intl", {})
        if (intl.get("selected_languages") != "zh-CN,zh,en-US,en"
                or intl.get("app_locale") != "zh-CN"):
            intl["selected_languages"] = "zh-CN,zh,en-US,en"
            intl["app_locale"] = "zh-CN"
            prefs["intl"] = intl
            with open(prefs_path, "w", encoding="utf-8") as f:
                json.dump(prefs, f, ensure_ascii=False)
            logger.info("  🌐 已强制设置浏览器 UI 语言为中文")
    except Exception as e:
        logger.warning(f"  ⚠️ 设置浏览器 UI 语言失败: {e}")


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
    """profile 的 Preferences 是否【真实引用且已加载】脚本猫解压扩展。

    模板 _template 手动装过脚本猫，新账号克隆自模板会带上引用；但克隆过来的
    Preferences 里那条 path 可能指向模板当时的目录/已经失效——此时如果仅凭
    字符串引用就返回 True，_extension_load_arg 会跳过 --load-extension，浏览器
    启动时根本没加载扩展，而 sc_deploy 又能从 Preferences 读到残留 ID 误判"就绪"，
    于是出现 marvin-1 那种"扩展就绪却拿不到扩展页面"的假象。

    因此必须校验 path 指向的目录真实存在，才算扩展有效、才能跳过 --load-extension。
    """
    try:
        prefs = os.path.join(user_dir, "Default", "Preferences")
        if not os.path.exists(prefs):
            return False
        with open(prefs, "r", encoding="utf-8") as f:
            d = json.load(f)
        settings = d.get("extensions", {}).get("settings", {})
        for v in settings.values():
            if not isinstance(v, dict):
                continue
            p = str(v.get("path", "")).rstrip("/")
            if not p.endswith("scriptcat"):
                continue
            # 关键：引用指向的扩展目录必须真实存在，否则是克隆残留的死引用
            if os.path.isdir(p):
                return True
        return False
    except Exception:
        return False


def _extension_load_arg(user_dir: str = None):
    """返回 --load-extension 参数（逗号分隔的已解包扩展目录）——【强制加载】。

    Chromium 下加载解包扩展唯一可靠的路径就是启动参数 --load-extension
    （CDP 的 Extensions.loadUnpacked 只有 Chrome 137+ 支持，容器里的 Chromium 用不了）。
    其他账号靠这个参数都把脚本猫装上了，所以这里无条件强制传给每个账号，
    【不再因为 profile 的 Preferences 里有引用就跳过】：

    - 克隆账号（marvin-1）会带上失效的死引用（path 指向不存在的目录），
      旧逻辑据此跳过 --load-extension，浏览器启动时根本没加载扩展，
      sc_deploy 又能从 Preferences 读到残留 ID，于是出现"扩展就绪却拿不到扩展页面"的假象。
    - 对同一扩展目录重复传 --load-extension 是幂等的（扩展 ID 由目录内容决定，保持一致），
      已装好的账号不会重复加载或报错，4 个正常账号不受影响。

    无可用扩展目录时才返回 None。
    """
    dirs = []
    # zy.py 同目录下的 scriptcat/ 也允许被 --load-extension 直接加载
    sib = _scriptcat_ext_dir(user_dir)
    if sib and os.path.dirname(os.path.abspath(sib)) in (
            HERE, os.path.join(HERE, "extensions")):
        dirs.append(sib)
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


def _scriptcat_ext_dir(user_dir: str = None):
    """脚本猫解包扩展目录：优先 SC_EXT_DIR，其次 zy.py 同目录，再 /app|/data/extensions。

    支持把这几种东西放在 zy.py 旁边（面板只上传一个目录时最省事）：
      ./scriptcat/            （含 manifest.json 的解包扩展）
      ./sc-ext/               （本地测试用的目录名）
      ./extensions/*/         （任意解包扩展）
    """
    if SC_EXT_DIR and os.path.exists(os.path.join(SC_EXT_DIR, "manifest.json")):
        return SC_EXT_DIR
    bases = [HERE, os.path.join(HERE, "extensions")] + list(EXTENSION_DIRS)
    # 先按名字找 scriptcat
    for base in bases:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name)
            if (os.path.isdir(p) and os.path.exists(os.path.join(p, "manifest.json"))
                    and re.search(r"scriptcat|sc-ext", name, re.I)):
                return p
    # 兜底：任意一个可加载的解包扩展目录（老镜像里目录名可能不叫 scriptcat）
    for base in bases:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, "manifest.json")):
                return p
    return None


def _local_ext_dir(user_dir: str = None):
    """本地固定解包目录（扩展版本的唯一真相源）。

    和 _scriptcat_ext_dir 的区别：那个只在「已经有 manifest.json」时返回路径，
    用于「加载哪个目录」；这个用于「下载解压到哪里」—— 目录不存在也要给出一个
    可创建的目标，否则第一次装的时候无从下手。顺序：
      SC_EXT_DIR > 已探测到的 scriptcat 目录 > <可写扩展基目录>/scriptcat > zy.py 同目录 scriptcat
    """
    if SC_EXT_DIR:
        return SC_EXT_DIR
    found = _scriptcat_ext_dir(user_dir)
    if found:
        return found
    for base in [os.path.join(HERE, "extensions")] + list(EXTENSION_DIRS):
        try:
            if os.path.isdir(base) and os.access(base, os.W_OK):
                return os.path.join(base, "scriptcat")
        except Exception:
            continue
    return os.path.join(HERE, "scriptcat")


def _load_sc_deploy():
    """加载同目录的 sc_deploy.py（缺失/导入失败时返回 None，不影响主任务）。"""
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import sc_deploy
        return sc_deploy
    except Exception as e:
        logger.warning(f"⚠️ 未能加载 sc_deploy.py（脚本猫自动部署不可用）: {e}")
        return None


def _ensure_script_deploy(name: str, user_dir: str, port: int, run: bool = False) -> bool:
    """给某个账号的浏览器把「脚本猫扩展 + 脚本」准备到可用状态（幂等）。

    新加的用户第一次跑任务时，profile 是空的：没有扩展、没有脚本、没有 Cookie 授权，
    这里统一用同目录 sc_deploy.py 通过 CDP 装好，不需要人工在浏览器里点。
    已装过的账号只会做「确保启用 + 补授权」这类轻量检查，几秒内返回。
    """
    if not SC_AUTO_DEPLOY or not port:
        return False
    sd = _load_sc_deploy()
    if not sd:
        return False
    ext_dir = _scriptcat_ext_dir(user_dir)
    logger.info(f"🧩 检查账号 {name} 的脚本猫扩展/脚本（CDP {port}）...")
    res = None
    for attempt in range(3):
        try:
            res = sd.ensure_browser(
                port,
                ext_dir=ext_dir,
                user_dir=user_dir,
                script_id=SC_SCRIPT_ID,
                name_hint=SC_SCRIPT_NAME,
                grant=True,
                run=run,
                log=lambda m: logger.info("   " + str(m).strip()),
            )
            break
        except Exception as e:
            # CDP websocket 偶发 Broken pipe（扩展页面重载/连接抖动）。
            # 旧版一次失败就放弃，连第 ⑤ 步 grant_cookie 都走不到，v1.1.1 的授权
            # 修复永远没机会执行。这里重拿会话再试，三次都失败才放弃。
            transient = ("Broken pipe" in str(e) or "Connection reset" in str(e)
                         or "WebSocket" in str(e))
            if transient and attempt < 2:
                logger.warning(f"  ⚠️ 账号 {name} 部署 CDP 连接断开，重试 "
                               f"{attempt + 1}/2: {e}")
                time.sleep(2)
                continue
            logger.warning(f"  ⚠️ 账号 {name} 脚本猫部署异常（不影响任务继续）: {e}")
            return False

    if res.get("ok"):
        if res.get("installed"):
            logger.info(f"  ✅ 账号 {name} 已装好脚本猫扩展 + 源站脚本 v{res.get('version')}")
        else:
            logger.info(f"  ✅ 账号 {name} 脚本已就绪 v{res.get('version')}"
                        f"（{'新装' if res.get('installed') else '沿用已装'}）")
        if res.get("cookie_ok"):
            logger.info(f"  🔑 账号 {name} Cookie 授权已就绪（下次运行不再弹窗）")
        return True
    logger.warning(f"  ⚠️ 账号 {name} 脚本猫部署未完成：{res.get('detail') or '见上方日志'}")
    return False


def _deploy_align_script(name: str, port: int, user_dir: str):
    """部署完立刻把该账号的签到脚本对齐源站最新（SC_DEPLOY_UPDATE=0 时整个跳过）。

    为什么要在部署这一步就做（而不是照旧等开跑前统一校准）：
    账号 profile 里常留着上一版脚本，而脚本自带 @updateURL、部署时又开着「静默更新」，
    于是脚本猫会在任务跑着的时候自己升级 —— 升级后 cron 不重新注册，这个账号就彻底
    静默（2026-12-09 dehongliu 11:48 带 v1.3.16 起跑，12:32 脚本猫自己升到 v1.3.18，
    之后 74 分钟零日志）。部署后立刻对齐到源站最新，脚本猫就没有可升的版本，
    从源头断掉这次自更新；代价是这台浏览器多花几秒。
    版本比较本身是幂等的：已是最新时只读一次版本号，不会重复安装。
    """
    if not SC_DEPLOY_UPDATE or not port:
        return
    try:
        _ensure_script_latest(name, port, user_dir)
    except Exception as e:
        # 对齐失败不影响任务：脚本还是能跑，只是可能跑在旧版上
        logger.warning(f"  ⚠️ 账号 {name} 部署后脚本版本对齐异常（不影响任务继续）: {e}")


# 同一账号两次「立即运行」之间的最小间隔（秒）。一个唤醒槽内踢两脚等于把刚起来的
# 那轮上下文掐掉重建（12-10 15:12 现场：部署完成 + 校准后补踢，相隔 20 秒）。
_KICK_TS = {}   # name -> 上次成功触发时刻
KICK_MIN_GAP = float(os.getenv("SC_KICK_MIN_GAP", "90") or 90)
# 被「立即运行」叫醒后，多久之内不允许校准去连它（秒）。
# 踢完立刻校准 = 两次 CDP 会话撞在同一个扩展页上，会把刚启动的那一轮打断。
CALIB_AFTER_KICK_SEC = float(os.getenv("SC_CALIB_AFTER_KICK", "25") or 25)


def _calib_wait_sec(name: str, now: float = None) -> float:
    """这个账号还要等多少秒才能开始校准（0 = 立刻可以）。

    校准的第一件事是 resolve_ext_id，要连扩展页面；刚被 runScript 叫醒的账号
    正在建后台上下文，两边撞在同一个 target 上会把它打断（12-10 dehongliu 零日志）。
    """
    now = time.time() if now is None else now
    with _NORUN_LOCK:
        kicked_at = _KICK_TS.get(name, 0.0)
    if not kicked_at:
        return 0.0
    gap = now - kicked_at
    if gap < 0:      # 时钟回拨：当成刚到，不要返回一个巨大值把校准卡死
        return CALIB_AFTER_KICK_SEC
    return CALIB_AFTER_KICK_SEC - gap if gap < CALIB_AFTER_KICK_SEC else 0.0


def _kick_script(name: str, port: int, why: str = "", force: bool = False) -> bool:
    """让脚本猫立刻执行一次这个账号的签到脚本（= 脚本猫菜单「🚀 立即运行」同一通道）。

    脚本是 @crontab 脚本，正常由脚本猫每 30 分钟唤醒；这里只是把「等下一次唤醒」
    换成「现在就跑」。不改脚本自己的排期、轮次与份额记账，跑完它照旧按 @crontab 走。

    为什么会需要它：2026-12-09 实跑里，两个账号的浏览器分别从 11:47 / 13:44 起来，
    脚本装好、扩展正常、Cookie 授权正常，但 4 小时内**一次 cron 唤醒都没有**——
    logger 表里唯一的脚本名日志是脚本猫自己的 install success / silent update script。
    reload 扩展（止损 attempt=2）也救不回来，因为它只是重建后台上下文，并不发起执行。

    v1.2.38：同一账号 KICK_MIN_GAP 秒内只踢一脚。
    现场（12-10 15:11 重启）：15:12:07「部署完成」踢一次，15:12:27「校准后补踢」又踢一次。
    补踢处的注释本意是「已经有日志的账号不重复踢」，但日志采集有轮询延迟，
    20 秒内还读不到足迹，于是又踢。第二脚重建了脚本猫后台上下文 → 把刚打出
    「💤 轮间休息」的那一轮掐掉，还顺带把休息槽判定重算了一遍（脚本侧 1.3.28 才治住这点）。
    踢两脚本身无害，但每脚都重建上下文，代价是白丢一个休息槽 + 晚开一分钟。

    失败只记日志、返回 False，绝不影响主任务。
    """
    if not SC_KICK or not port:
        return False
    sd = _load_sc_deploy()
    if not sd or not hasattr(sd, "run_script"):
        return False
    tail = f"（{why}）" if why else ""
    now = time.time()
    with _NORUN_LOCK:
        last = _KICK_TS.get(name, 0.0)
    if last and (now - last) < KICK_MIN_GAP and not force:
        logger.info(f"  👟 账号 {name} {int(now - last)} 秒前刚触发过，本次不重复触发{tail}"
                    f"（KICK_MIN_GAP={int(KICK_MIN_GAP)}s，SC_KICK_MIN_GAP 可调）")
        return True
    try:
        ok = sd.run_script(port, name_hint=SC_SCRIPT_NAME, retries=1,
                           log=lambda m: logger.info("    " + str(m).strip()))
    except Exception as e:
        logger.warning(f"  ⚠️ 账号 {name} 主动触发脚本异常{tail}（不影响任务继续）: {e}")
        return False
    if ok:
        with _NORUN_LOCK:
            _KICK_TS[name] = now
        logger.info(f"  👟 账号 {name} 已主动触发脚本运行{tail}")
    else:
        logger.warning(f"  ⚠️ 账号 {name} 主动触发脚本失败{tail}，仍按 @crontab 定时唤醒等"
                       f"（SC_KICK=0 可关掉这个主动触发）")
    return bool(ok)


# ── 启动前校准脚本版本：落后于源站（Gitea raw）就更新 ───────────────────────
# 源站版本只在进程内取一次（10 分钟缓存）：4 个账号串行启动时不该拉 4 次 600KB。
_SRC_VER = {"ver": None, "ts": 0.0}
_SRC_LOCK = threading.Lock()


def _ver_tuple(v):
    """把 "0.72" / "v1.2.3" 解析成可比较的元组；解析不出来返回 None。"""
    nums = re.findall(r"\d+", str(v or ""))
    return tuple(int(x) for x in nums) if nums else None


def _source_script_version(sd):
    """源站（Gitea raw）上脚本的最新版本号（带 10 分钟进程内缓存）。取不到返回 None。"""
    now = time.time()
    with _SRC_LOCK:
        if _SRC_VER["ver"] and (now - _SRC_VER["ts"]) < 600:
            return _SRC_VER["ver"]
    try:
        _code, ver, _meta = sd.fetch_store_script(SC_SCRIPT_ID)
    except Exception as e:
        logger.info(f"   [!] 取源站版本失败，本次跳过版本校准: {e}")
        return None
    with _SRC_LOCK:
        _SRC_VER["ver"] = ver
        _SRC_VER["ts"] = now
    return ver


def _ensure_script_latest(name: str, port: int, user_dir: str = None,
                          ext_id: str = None) -> bool:
    """校准签到脚本版本：比源站（Gitea raw）旧就更新到最新（幂等，失败不影响任务）。

    调用时机由调用方决定：正常任务里只在「脚本猫首轮心跳到了、任务还没开跑」时
    统一做一次（见 _pre_task_calibrate），不在浏览器刚拉起时做。
    ext_id 已由调用方认好时直接传进来，省一次 chrome://extensions 探测。
    返回 True = 已是最新（或已成功更新）；False = 检查/更新没成功（只记日志）。
    """
    if not SC_AUTO_UPDATE or not port:
        return False
    sd = _load_sc_deploy()
    if not sd:
        return False
    log = lambda m: logger.info("   " + str(m).strip())
    try:
        # 扩展 ID 只认一次：读版本、更新都要它，重复去 chrome://extensions 认太慢。
        # guess=False：路径哈希只是猜的，猜错会让后面误判「扩展没加载」。
        eid = ext_id or sd.resolve_ext_id(port, ext_dir=_scriptcat_ext_dir(user_dir),
                                          user_dir=user_dir, guess=False) or None
        st = sd.get_status(port, name_hint=SC_SCRIPT_NAME, ext_id=eid)
        if not st.get("ok"):
            detail = st.get("detail") or ""
            # 「已装脚本: （无）」= 扩展页面能读到、只是目标脚本没装（全新 profile，
            # 或首次无头部署 installByCode 撞上 Broken pipe 没装上）。这种情况绝不能
            # 只打日志放行 —— 否则浏览器空跑到收工，一整天零产出。这里主动补装一次：
            # 校准发生在登录完成后的稳定无头环境，补装成功率远高于首次启动那一刻。
            # 「拿不到扩展页面」「读不到脚本列表」属于 CDP/时序问题，补装只会徒增失败，
            # 交给外层 3 次重试即可，不在这里补。
            if "已装脚本" in detail and user_dir:
                logger.info(f"  📦 账号 {name} 未装签到脚本（{detail}），从源站补装…")
                if not _ensure_script_deploy(name, user_dir, port, run=False):
                    logger.warning(f"  ⚠️ 账号 {name} 补装未完成，本轮可能空跑"
                                   f"（详见上方「脚本猫部署」日志）")
                    return False
                st = sd.get_status(port, name_hint=SC_SCRIPT_NAME, ext_id=eid)
                if not st.get("ok"):
                    logger.warning(f"  ⚠️ 账号 {name} 补装后仍读不到脚本："
                                   f"{st.get('detail') or '未知'}")
                    return False
                logger.info(f"  ✅ 账号 {name} 补装后已识别脚本 v{st.get('version')}")
            else:
                logger.warning(f"  ⚠️ 账号 {name} 读不到已装脚本版本：{detail or '未知'}")
                return False
        cur = st.get("version")
        store = _source_script_version(sd)
        if not store:
            return False
        cur_t, store_t = _ver_tuple(cur), _ver_tuple(store)
        if cur_t is not None and store_t is not None:
            if cur_t > store_t:
                logger.info(f"  🔎 账号 {name} 脚本 v{cur} 比源站 v{store} 新（本地开发版），保留不降级")
                return True
            if cur_t == store_t:
                logger.info(f"  🔎 账号 {name} 脚本已是最新 v{cur}"
                            f"{'（已启用）' if st.get('status') == 1 else '（注意：当前未启用）'}")
                return True

        logger.info(f"  ⬆️  账号 {name} 脚本 v{cur} 落后于源站 v{store}，开始更新…")
        r = sd.update_script(port, script_id=SC_SCRIPT_ID, name_hint=SC_SCRIPT_NAME,
                             ext_id=eid, log=log)
        if r.get("ok"):
            logger.info(f"  ✅ 账号 {name} 脚本已更新：v{r.get('before')} → v{r.get('after')}"
                        f"（源站 v{r.get('store')}）")
            return True
        logger.warning(f"  ⚠️ 账号 {name} 脚本更新未完成：{r.get('detail') or '见上方日志'}"
                       f"（当前 v{r.get('before')} / 源站 v{r.get('store')}）")
        return False
    except Exception as e:
        logger.warning(f"  ⚠️ 账号 {name} 脚本版本检查异常（不影响任务继续）: {e}")
        return False


# ── 开跑前一次性校准（先扩展、再脚本；扩展的「下载解包」在启动时就做完了）──
def _bundle_latest() -> str:
    """启动预检查到的线上最新版本（没查/没查到返回空串）。"""
    with _EXT_BUNDLE_LOCK:
        return str((_EXT_BUNDLE or {}).get("latest") or "")


def _prepare_ext_bundle(reason: str = "启动", force: bool = True) -> dict:
    """① 启动预检：把脚本猫扩展**下载并解包到本地固定目录**（全程不碰浏览器）。

    用户口径（2026-11-22）：脚本一启动就去 GitHub、走加速站把最新包解到本地固定目录，
    不跟浏览器比对。好处是那 5MB 下载从「浏览器起来之后、开跑前后」挪到最前面 ——
    等浏览器起来时目录里已经是最新版，后面只剩「比版本 + reload」，几秒就完。

    返回 {ok, before, after, latest, changed, verified, note}。
    同一进程内 SC_EXT_PREP_MIN_GAP 秒内重复调用（force=False）直接复用上次结果，
    启动一次 + 开跑前复核一次不该下两遍、也不该打两遍 GitHub。
    """
    global _EXT_BUNDLE, _EXT_BUNDLE_AT
    skip = {"ok": False, "before": "", "after": "", "latest": "", "changed": False,
            "verified": False, "note": "扩展更新已关闭（SC_EXT_UPDATE=0）"}
    if not SC_EXT_UPDATE:
        logger.info("🧩 扩展包预检：已关闭（SC_EXT_UPDATE=0），不查线上、不下载；"
                    "浏览器起来后只按本地目录对齐")
        return skip
    with _EXT_BUNDLE_LOCK:
        if _EXT_BUNDLE and not force and (time.time() - _EXT_BUNDLE_AT) < SC_EXT_PREP_MIN_GAP:
            return dict(_EXT_BUNDLE)
    sd = _load_sc_deploy()
    if not sd:
        logger.warning("⚠️ 扩展包预检跳过：找不到同目录 sc_deploy.py"
                       "（浏览器起来后只能按本地目录对齐，不会再去线上查）")
        return dict(skip, note="sc_deploy.py 不可用")
    fn = getattr(sd, "prepare_ext_dir", None)
    if not callable(fn):
        logger.warning("⚠️ 同目录 sc_deploy.py 版本过旧（缺少 prepare_ext_dir），"
                       "跳过扩展包预检 —— 请把新版 sc_deploy.py 一起上传")
        return dict(skip, note="sc_deploy.py 缺少 prepare_ext_dir")
    ext_dir = _local_ext_dir()
    logger.info(f"🧩 扩展包预检（{reason}）：{ext_dir}")
    try:
        r = fn(ext_dir, force=force, log=lambda m: logger.info("   " + str(m).strip()))
    except Exception as e:
        logger.warning(f"⚠️ 扩展包预检异常（不影响任务继续）: {e}")
        return dict(skip, note=f"异常：{e}")

    out = {"ok": bool(r.get("ok")), "before": str(r.get("before") or ""),
           "after": str(r.get("after") or ""), "latest": str(r.get("latest") or ""),
           "changed": bool(r.get("changed")), "verified": bool(r.get("verified")),
           "note": str(r.get("note") or "")}
    after, latest = out["after"], out["latest"]
    if out["changed"]:
        logger.info(f"  ✅ 已下载并解包到本地目录：v{out['before'] or '无'} → v{after}"
                    f"（线上最新 v{latest or '?'}）")
        logger.info("     · 浏览器起来后只比「已装版本 vs 这个本地目录」，一致就直接检查脚本")
    elif out["ok"] and out["verified"]:
        logger.info(f"  ✅ 本地脚本猫扩展已是最新 v{after or latest}（线上最新 v{latest}）")
    elif out["ok"]:
        logger.info(f"  ✅ 本地脚本猫扩展 v{after or '?'}（线上版本没取到，"
                    f"本次只按本地目录比对：{out['note'] or '网络不可用'}）")
    else:
        logger.warning(f"  ⚠️ 本地脚本猫扩展没能升到最新：v{out['before'] or '?'} → "
                       f"v{after or '?'}（线上最新 v{latest or '?'}；"
                       f"{out['note'] or '原因见上'}）")
        note = out["note"]
        if "不可写" in note or "只读" in note:
            logger.warning("     · 解包目录只读：chmod -R u+w /app/extensions，"
                           "或把 SC_EXT_DIR 指到可写目录后重跑（不必重建容器）")
        logger.warning("     · 浏览器起来后只按本地目录对齐，不会因此卡住任务")
    with _EXT_BUNDLE_LOCK:
        _EXT_BUNDLE, _EXT_BUNDLE_AT = dict(out), time.time()
    return out


def _ext_sync_local(name: str, port: int, user_dir: str, ext_id: str = None) -> dict:
    """② 浏览器侧对齐：只比「浏览器已装版本 vs 本地固定目录版本」，**不查 GitHub**。

    顺序就是用户要的那条：扩展版本和本地目录一致 → 继续检查脚本更新 → 开始任务。
    不一致（已装落后本地 / 本地刚换过文件）就 reload 一次让 Chrome 读新文件 ——
    同路径同 ID，脚本与 Cookie 授权都保留，不重启浏览器、不重开 profile。

    返回 {ok, installed, local, changed, after, note}
    """
    out = {"ok": False, "installed": "", "local": "", "changed": False,
           "after": "", "note": ""}
    if not SC_EXT_UPDATE or not port:
        out["note"] = "扩展检查已关闭（SC_EXT_UPDATE=0）或无 CDP"
        return out
    sd = _load_sc_deploy()
    if not sd:
        out["note"] = "sc_deploy.py 不可用"
        return out
    ext_dir = _local_ext_dir(user_dir)
    local = ""
    try:
        local = str(sd.disk_ext_version(ext_dir) or "")
    except Exception as e:
        out["note"] = f"读本地目录版本失败：{e}"
    out["local"] = local

    eid = ext_id
    if not eid:
        try:
            eid = sd.resolve_ext_id(port, ext_dir=ext_dir, user_dir=user_dir,
                                    guess=False) or None
        except Exception:
            eid = None
    if not eid:
        out["note"] = "认不到扩展 ID"
        logger.info(f"  🔎 账号 {name} 认不到脚本猫扩展 ID，跳过扩展比对（任务照旧继续）")
        return out

    try:
        info = sd.ext_info(port, eid) or {}
    except Exception as e:
        out["note"] = f"读已装版本失败：{e}"
        logger.warning(f"  ⚠️ 账号 {name} 读扩展版本失败（不影响任务继续）: {e}")
        return out
    installed = str(info.get("version") or "")
    out["installed"] = out["after"] = installed
    loc = str(info.get("location") or "")
    lv = _bundle_latest()

    if not local:
        out["note"] = "本地扩展目录没有 manifest.json（预检没成功？）"
        logger.warning(f"  ⚠️ 账号 {name} 扩展 v{installed or '?'}：{out['note']}，"
                       f"本次没有标尺可比，直接继续检查脚本")
        return out
    if not installed:
        out["note"] = "浏览器里读不到扩展版本"
        logger.warning(f"  ⚠️ 账号 {name} 浏览器里读不到脚本猫扩展版本（本地 v{local}），"
                       f"直接继续检查脚本")
        return out

    try:
        cmp = sd._ver_cmp(installed, local)
    except Exception:
        cmp = None
    if cmp == 0:
        out["ok"] = True
        logger.info(f"  ✅ 账号 {name} 扩展 v{installed} 与本地目录一致"
                    + (f"（线上最新 v{lv}）" if lv else "") + "，继续检查脚本")
        return out
    if cmp == 1:
        out["ok"] = True
        logger.info(f"  🔎 账号 {name} 浏览器里 v{installed} 比本地目录 v{local} 新"
                    f"（本地开发版），保留不降级")
        return out

    logger.info(f"  🔄 账号 {name} 扩展 v{installed} < 本地目录 v{local}"
                f" → 重载扩展让浏览器读新文件…")
    try:
        sd.reload_ext(port, eid, log=lambda m: logger.info("     " + str(m).strip()))
        after = str(sd._wait_ext_version(port, eid, want=local,
                                         log=lambda m: logger.info("     " + str(m).strip()))
                    or installed)
    except Exception as e:
        after = installed
        out["note"] = f"reload 失败：{e}"
    out["after"] = after
    try:
        ok_after = bool(after) and sd._ver_cmp(after, local) in (0, 1)
        changed = ok_after and bool(sd._ver_cmp(after, installed) == 1)
    except Exception:
        ok_after = changed = False
    if ok_after:
        out["ok"] = True
        out["changed"] = changed
        logger.info(f"  ✅ 账号 {name} 扩展已对齐本地 v{local}"
                    + (f"（{installed} → {after}）" if changed else ""))
    else:
        out["note"] = out["note"] or f"重载后仍是 v{after or '?'}"
        extra = (f"（location={loc}，不是解包安装，目录覆盖不到它）"
                 if loc and loc != "UNPACKED" else "")
        logger.warning(f"  ⚠️ 账号 {name} 重载后扩展仍是 v{after or '?'}，"
                       f"本地目录是 v{local}{extra}；继续执行任务，不影响本轮")
    return out


def _calibrate_one(name: str, port: int, user_dir: str, only_ext: bool = False):
    """单个账号的开跑前校准：先「扩展版本 == 本地目录版本」，再签到脚本。

    就是用户要的那条链：扩展和本地一致 → 检查脚本更新 → 放出任务。
    扩展不一致只 reload（同路径同 ID，脚本与 Cookie 授权都保留），不重启浏览器。
    only_ext=True 只做扩展那半段（给维护命令用）；正常任务一律做全套。
    """
    sd = _load_sc_deploy()
    if not sd:
        return
    # 刚被「立即运行」叫醒的账号，先让它把后台上下文建起来（v1.2.39）。
    # 现场（12-10 15:12）：dehongliu 15:12:25.880 被踢，0.23 秒后校准就上来，
    # 第一次 CDP 调用 resolve_ext_id 直连同一个扩展页 —— 之后 30 多分钟一条脚本日志都没有。
    # 同一批里 long 的踢与校准隔了 19 秒，一切正常。两次「零日志」都是**最后部署完的那个账号**，
    # 也就是唯一会撞上校准的账号，所以这里按「踢后至少等 N 秒」把两者错开。
    wait = _calib_wait_sec(name)
    if wait > 0:
        logger.info(f"   · 账号 {name} 刚被叫醒，先等 {int(wait)} 秒再校准"
                    f"（避免打断它建上下文；SC_CALIB_AFTER_KICK 可调）")
        time.sleep(wait)
    eid = None
    try:
        eid = sd.resolve_ext_id(port, ext_dir=_local_ext_dir(user_dir),
                                user_dir=user_dir, guess=False) or None
    except Exception:
        eid = None
    ext = {"changed": False}
    if SC_EXT_UPDATE:
        # 只比「浏览器已装 vs 本地固定目录」：线上版本在进程启动时（_prepare_ext_bundle）
        # 就已经落到本地目录了，这里绝不再去 GitHub 查 —— 4 个账号各查一遍纯属浪费。
        ext = _ext_sync_local(name, port, user_dir, ext_id=eid)
    # 旧版 sc_deploy 或异常路径可能返回 bool，不能直接当 dict 用
    if not isinstance(ext, dict):
        ext = {"changed": False}
    if only_ext:
        return
    if not SC_AUTO_UPDATE:
        return
    if ext.get("changed"):
        # 扩展换了新版本，Chrome 侧的「允许用户脚本」开关与扩展内配置可能被重置；
        # 脚本猫 SW 也在重建，脚本列表一时读不到 → 先补开关，再等几秒读脚本。
        logger.info(f"   · 账号 {name} 扩展刚换版"
                    f"（v{ext.get('installed')} → v{ext.get('after')}），"
                    f"重新确认「允许用户脚本」与静默更新…")
        for fn, args, kw in (
            ("allow_userscripts", (port,), {}),
            ("set_silent_update", (port,), {"ext_id": eid}),
        ):
            f = getattr(sd, fn, None)
            if not callable(f):
                continue
            try:
                f(*args, log=lambda m: logger.info("     " + str(m).strip()), **kw)
            except Exception as e:
                logger.warning(f"   · 账号 {name} {fn} 失败（不影响任务继续）: {e}")
        logger.info(f"   · 账号 {name} 等 4 秒让脚本猫重新注册脚本…")
        time.sleep(4)
    for attempt in range(3):
        try:
            # 扩展 ID 已认好，传进去省一次 chrome://extensions 探测
            if _ensure_script_latest(name, port, user_dir, ext_id=eid):
                return
        except Exception as e:
            logger.warning(f"  ⚠️ 账号 {name} 脚本版本校准异常: {e}")
            return
        if attempt < 2:
            logger.info(f"   · 账号 {name} 脚本版本暂未读到，5 秒后重试（{attempt + 1}/2）")
            time.sleep(5)


def _pre_task_calibrate(browsers, plan=None, max_wait=None):
    """任务正式开跑前的一次性校准：扩展对齐本地 → 检查脚本更新 → 放行任务。

    流程（2026-11-22 用户口径）：
      ① 扩展包的「查询 + 下载 + 解包」早在进程启动时就做完了（_prepare_ext_bundle），
         本地固定目录里已经是最新版；
      ② 四个账号浏览器起来后，这里逐个比「已装版本 vs 本地目录版本」，不一致就
         reload（同路径同 ID，脚本与 Cookie 授权都保留，不重启浏览器、不重开 profile）；
      ③ 扩展一致后继续校准用户脚本版本。
    所以这里既不查 GitHub、也不下 5MB 包 —— 4 个账号只剩「读版本 + 可能 reload」。
    v1.0.0 起脚本按自己的 @crontab 每 30 分钟唤醒，不读计划，所以没有任何「先拦住、
    再放行」的手段；只能靠看脚本的「本轮进入执行流程 / 本轮结束」日志判轮次空窗，
    最多等 60 秒，等不到就照做（最多掐断一轮，20 分钟后 cron 自然重来，任务幂等）。
    max_wait 保留仅为兼容旧调用。
    """
    targets = [(n, p, u) for n, u, _pid, p, _r in browsers
               if p and not _ACCOUNT_DONE.get(n)]
    if not targets:
        return
    if _CALIBRATED.is_set():
        return
    with _EXT_BUNDLE_LOCK:
        bundle = dict(_EXT_BUNDLE or {})
    local_ver = bundle.get("after") or bundle.get("before") or ""
    lv = bundle.get("latest") or ""
    if local_ver:
        logger.info(f"🧩 开跑前校准：本地扩展包 v{local_ver}"
                    + (f"（线上最新 v{lv}）" if lv else "")
                    + " → 逐账号比对浏览器扩展 → 检查脚本更新")
    else:
        logger.info("🧩 开跑前校准：扩展包预检没有结果（见上方日志）→ "
                    "仍按本地目录比对 → 检查脚本更新")
    try:
        # reload 扩展 / reload 用户脚本都会重建脚本猫后台上下文，正有一轮在跑就等它跑完。
        # 没有 hold 可等，只能靠轮次空窗；最多等 60 秒，等不到照做（任务幂等）。
        wait_sec = min(SC_CALIB_ROUND_WAIT, 60)
        if not _wait_rounds_idle(wait_sec):
            logger.warning(f"⚠️ 有账号正在执行本轮任务（等了 {int(wait_sec)} 秒）："
                           f"照旧校准，最多掐断当前这一轮（任务幂等，下一轮会重做）")

        ths = []
        for n, p, u in targets:
            t = threading.Thread(target=_calibrate_one, args=(n, p, u),
                                 name=f"calib-{n}", daemon=True)
            t.start()
            ths.append(t)
        for t in ths:
            t.join(timeout=300)
        logger.info("🧩 开跑前校准结束（本次运行不再重复检查）")
        # 校准里可能 reload 过扩展 / 更新过脚本 → 后台上下文被重建，校准前踢的那一轮就断了；
        # 而 @crontab 未必马上再来一次（12-09 整场都没来过）。给「到现在还没出过声」的账号
        # 补踢一脚，保证校准结束后一定有一轮在跑。已经有日志的账号不重复踢，免得刷重复轮。
        if SC_KICK:
            with _NORUN_LOCK:
                silent = [n for n, _p, _u in targets if n not in _SCRIPT_FOOTPRINT]
            for n, p, _u in targets:
                if n in silent and p:
                    _kick_script(n, p, why="校准后补踢")
    finally:
        _CALIBRATED.set()


def launch_chrome(user_dir: str, port: int = 0, headless: bool = True):
    """后台启动 Chromium（不阻塞，浏览器常驻）。
    headless=True  → --headless=new 无头模式（默认，省资源，CDP 自动化）；
    headless=False → 带界面（需 Wayland 桌面已运行，用于手动登录）。"""
    chrome = find_chrome()
    cmd = [
        chrome,
        "--no-sandbox",
        f"--user-data-dir={user_dir}",
        # 新用户首次运行要经 CDP 装「脚本猫」未打包扩展（Chrome 137+ 必须开这个开关；
        # 老版 Chromium 不认识该参数会忽略，不影响 --load-extension）
        "--enable-unsafe-extension-debugging",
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
    # ungoogled-chromium 忽略 --lang 参数，需靠环境变量 LANGUAGE/LANG 让 UI 与网页为中文。
    # 注意必须强制覆盖（而非 setdefault）：宿主/面板若已设置 LANG=en_US 等，
    # setdefault 不会覆盖，浏览器 UI 会退化为英文。
    env = dict(os.environ)
    env["LANG"] = "zh_CN.UTF-8"
    env["LANGUAGE"] = "zh_CN:zh"

    # 起不来就重试：profile 锁残留、上一次的 SingletonLock、磁盘/内存瞬时压力都会让
    # chromium 秒退。以前这里是「拉起就算成功」，秒退也当成功，结果一次运行白开一趟。
    last_err = ""
    for attempt in range(1, LAUNCH_ATTEMPTS + 1):
        _prep_profile(user_dir)
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=env, start_new_session=True)
        # 观察几秒：还在跑就认为起来了（chromium 崩溃基本都在 1~2 秒内）
        alive = True
        waited = 0.0
        while waited < LAUNCH_CHECK_SECONDS:
            if proc.poll() is not None:
                alive = False
                break
            time.sleep(0.5)
            waited += 0.5
        if alive:
            return proc
        last_err = f"exit={proc.returncode}"
        logger.warning(f"⚠️ Chromium 启动后立即退出（{last_err}，{user_dir}）"
                       f"→ 第 {attempt}/{LAUNCH_ATTEMPTS} 次尝试失败")
        try:
            close_browser(user_dir, port)      # 清掉这棵残留进程树，避免下次抢 profile 锁
        except Exception:
            pass
        if attempt < LAUNCH_ATTEMPTS:
            time.sleep(3)
    raise RuntimeError(f"Chromium 连续 {LAUNCH_ATTEMPTS} 次启动失败（{last_err}，{user_dir}）")


def _launch_fail(name: str, email: str, err: Exception):
    """单个账号启动失败：记日志 + 通知，但**不中断其它账号**（一个账号烂掉不该毁掉整轮）"""
    logger.error(f"❌ 账号 {name} 浏览器启动失败，跳过该账号继续其它账号：{err}")
    try:
        send("【账号启动失败】",
             f"账号 {name} ({email})\n{err}\n已跳过该账号，其余账号继续执行")
    except Exception:
        pass


def prelaunch_accounts(accounts) -> dict:
    """并发拉起所有账号的浏览器，让四账号几乎同时上线。

    以前是「启动 A → 等就绪 → 查登录 → 再启动 B…」的串行流程，四个账号前后差几分钟；
    而执行点是四账号共用的（同一分钟命中、同时开跑），后启动的账号容易错过第一个
    执行点、整天少跑一轮，搜索就做不完。
    这里只负责同时把进程拉起来；就绪等待、登录检查仍由主循环做（那时
    get_running_pid 已经命中，直接沿用，不会重复启动）。GUI 模式不走这里：
    桌面 autostart 本来就是一次把四个窗口全写好、一起打开的。
    """
    items = []
    for i, acc in enumerate(accounts):
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{acc['name']}")
        Path(user_dir).mkdir(parents=True, exist_ok=True)
        items.append((acc["name"], user_dir, CDP_BASE_PORT + i if CDP_BASE_PORT else 0))
    if len(items) <= 1:
        return {}
    logger.info(f"🚀 并发拉起 {len(items)} 个账号的浏览器（同时上线，不再一个个排队）...")

    def _one(item):
        name, user_dir, port = item
        try:
            if get_running_pid(user_dir):
                return name, "kept", None
            proc = launch_chrome(user_dir, port, headless=True)
            return name, "ok", proc.pid
        except Exception as e:
            return name, "fail", e

    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(items)) as ex:
        for name, state, info in ex.map(_one, items):
            out[name] = state
            if state == "ok":
                logger.info(f"  🟢 {name} 浏览器已拉起（PID={info}）")
            elif state == "kept":
                logger.info(f"  🟡 {name} 浏览器已在运行，沿用")
            else:
                logger.warning(f"  🔴 {name} 拉起失败（{info}），主循环会再试一次")
    return out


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


def wait_browser_ready(user_dir: str, port: int, timeout: int = 30) -> bool:
    """等待浏览器就绪：OS 进程存活，且 CDP 开启时页面 target 可查。
    只等 OS 进程会在启动瞬间放行，紧随其后的登录检查会因
    「未找到页面 target」误判为未登录（GUI 路径已有同样等待，此处补齐）。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if get_running_pid(user_dir) and (not port or _find_page_target(port)):
            return True
        time.sleep(1)
    return bool(get_running_pid(user_dir))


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


def _write_port_marker(sess, port):
    """把本浏览器的调试端口写进 rewards 页的 localStorage（键 __mp_cdp_port）。

    为什么必须由 zy.py 写：
      zy.js 的多账号端口识别**完全依赖这个键**（读不到就回退 9222），
      而 9222 永远是第一个账号的浏览器。以前注释里写「llq.py 会用 CDP 写入」，
      但 zy.py 里从来没有这段代码 —— 于是四个账号的 CDP 全部连到 9222（第一个账号）。

    实测后果（2026-11-20 日志）：
      · 14:38 起 long / marvin / joe 都打印「CDP 已连接：当前已完成 0/8」，
        三个账号看到的是同一个浏览器（long 的）；
      · 16:55 long 任务完成被关闭，17:12 joe 立刻报
        「CDP 未连接：本地调试端口 9222 上没有 CDP 服务」，
        那轮的「应用内搜索型卡片」直接跳过。

    localStorage 按 origin 隔离，所以只在 bing.com 页面上写；
    页面还没导航到 bing 时返回 SKIP，交给下一轮/下一次检查再写。
    失败不影响登录判断，只记一行日志。
    """
    try:
        got = sess.evaluate(
            "(()=>{"
            "const h=location.hostname||'';"
            "if(!/(^|\\.)bing\\.com$/.test(h))return 'SKIP:'+h;"
            "try{localStorage.setItem('__mp_cdp_port','%d');}"
            "catch(e){return 'ERR:'+(e&&e.message||e);}"
            "return String(localStorage.getItem('__mp_cdp_port')||'');"
            "})()" % int(port), timeout=8)
        ok = str(got) == str(port)
        if ok:
            logger.info(f"  🎯 已写入端口标记 __mp_cdp_port={port}（脚本猫据此连本账号浏览器，不再串号）")
        elif got:
            logger.warning(f"  端口标记写入未生效（返回 {got}），脚本猫可能回退默认端口")
        return ok
    except Exception as e:
        logger.warning(f"  端口标记写入失败: {e}（不影响本轮登录判断）")
        return False


def _read_bing_muid(sess):
    """读这台浏览器的 MUID（bing 域）。

    不能用 sqlite 从 profile 里读：Chrome 的 cookie value 是加密的，
    虽然本地能解（Linux 固定 key），但没必要 —— 浏览器自己经 CDP 给的是明文。
    MUID 每个 profile 独立，正好当「这台浏览器是哪个账号」的指纹。"""
    for url in ("https://rewards.bing.com/", "https://www.bing.com/", "https://cn.bing.com/"):
        try:
            res = sess.call("Network.getCookies", {"urls": [url]}, timeout=8)
        except Exception:
            continue
        for c in (res.get("cookies") or []):
            if c.get("name") == "MUID" and c.get("value"):
                return str(c["value"])
    return ""


def _publish_port_map(account, port, muid="", email=""):
    """把「账号 → 端口 → MUID」写进端口表，由本进程的只读接口吐给脚本猫。

    脚本猫在后台用 GM_cookie 读自己的 MUID，比对端口表就能认领自己的端口，
    完全不需要页面上下文注入 —— 这是当前最稳的一条通道。"""
    global _PORT_MAP_TEXT
    if not account:
        return
    now = int(time.time() * 1000)
    with _PORT_MAP_LOCK:
        _PORT_MAP[account] = {
            "port": int(port), "muid": muid or "",
            "email": (email or "").strip().lower(), "at": now,
        }
        _PORT_MAP_TEXT = json.dumps({"ts": now, "runUntil": _RUN_UNTIL_MS,
                                     "tasks": TASK_SWITCHES,
                                     "accounts": _PORT_MAP}, ensure_ascii=False)
        text = _PORT_MAP_TEXT
    try:
        for path in PORT_MAP_FILES:
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, path)
    except Exception as e:
        logger.debug(f"  端口表写盘失败: {e}")
    short = (muid[:8] + "…") if muid else "未取到"
    logger.info(f"  🗺️ 端口表已发布：{account} → CDP {port}（MUID {short}）")


def _prepublish_port_map(accounts, timeout: float = 30.0, quiet: bool = False,
                         ports=None):
    """浏览器都拉起来后，**一次性把全部账号**的「端口 + MUID」发布进端口表。

    quiet=True：账号独立启动时每账号单独调用，不打印批量汇总那行（各账号自己会打）。

    ports={账号名: 端口}：账号独立启动时按【单个账号】调用，传进来的列表只有 1 项，
    若还按列表下标算端口就永远是 CDP_BASE_PORT（9222）——那是第一个账号的浏览器，
    发布出去等于把本账号的 MUID 写成别人的、端口写成别人的 → 脚本猫认领失败回退
    9222 → 串号（1.2.30 实测：user-dehongliu → CDP 9222（MUID 084D0959…），而它自己
    是 9223/263C9B09）。所以逐账号调用必须由调用方把真实端口传进来。

    为什么要批量预发布：以前端口表是夹在 check_login 里的 —— 页面导航到
    bing 域才发布，而且账号是串行处理的，第 4 个账号要等前 3 个各导航一次才轮到。
    v1.0.0 的脚本按 @crontab 整点/20 分敲门，第 2~4 个账号常常在「自己还没被发布」
    时就被唤醒，于是打出「端口表里没有本机 MUID」→ 回退 9222 → 多账号串号
    （线上 joe 首轮就是这样），要到下一轮才恢复正常。

    这里只做一件事：对每个已就绪的浏览器开一次 CDP、用 Network.getCookies 读 MUID
    （不导航、不读页面，几秒内出结果），把全部账号一起写进端口表。
    check_login 里那次发布保留，作为兜底刷新（MUID 变了/表被清掉时补回来）。
    """
    targets = []
    for i, acc in enumerate(accounts):
        # 端口优先取调用方给的真实端口（逐账号调用时必须），否则按配置下标算（批量模式）
        port = (ports or {}).get(acc["name"]) or (CDP_BASE_PORT + i if CDP_BASE_PORT else 0)
        if not port:
            continue
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{acc['name']}")
        # 账号键统一用 profile 目录名（user-xxx），跟 check_login 里的发布保持一致，
        # 免得同一台浏览器在端口表里出现两个名字，排查时对不上。
        targets.append((os.path.basename(user_dir.rstrip("/")) or acc["name"],
                        user_dir, port, acc.get("email") or ""))
    if len(targets) < 2 and not quiet:
        return 0        # 全量模式单账号没有串号风险，省掉这一次 CDP 往返；
                        # quiet=账号独立启动逐账号调用，必须发（否则端口表一直是空的）

    def _one(item):
        name, user_dir, port, email = item
        try:
            if not wait_browser_ready(user_dir, port, timeout=int(timeout)):
                return None
            target = _find_page_target(port)
            if not target:
                return None
            sess = _CdpSession(target["webSocketDebuggerUrl"])
            try:
                muid = _read_bing_muid(sess)
            finally:
                sess.close()
            _publish_port_map(name, port, muid, email)
            return muid
        except Exception as e:
            logger.debug(f"  端口表预发布失败（{name}）: {e}")
            return None

    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(targets)) as ex:
        for muid in ex.map(_one, targets):
            if muid:
                ok += 1
    # 成功也打一行汇总：这是「四账号端口有没有一次发全」的唯一判据
    if not quiet:
        logger.info(f"  🗺️ 端口表批量预发布完成：{ok}/{len(targets)} 个账号"
                    + ("" if ok == len(targets) else "（其余由登录检查兜底补发）"))
    return ok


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
        marker_done = False
        map_done = False
        acc_name = os.path.basename((user_dir or "").rstrip("/")) or (expected_email or "")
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
                # 页面已在 bing 域：顺手把本浏览器的端口写进 localStorage，
                # 让脚本猫知道该连哪个端口（否则多账号全串到 9222）。
                if not marker_done and "bing.com" in (host or ""):
                    marker_done = _write_port_marker(sess, port)
                # 端口表：页面一到 bing 域就把「账号 → 端口 → MUID → 邮箱」发布出去。
                # 主通道（脚本猫按 MUID 认领端口）靠它，比 localStorage 稳。
                # 邮箱**以面板配置为准**：页面提取到的可能是切换账号时的残留，
                # 一旦写错，脚本按邮箱取词就会拿到别人的词（这正是要根除的串号）。
                if not map_done and "bing.com" in (host or ""):
                    map_done = True
                    _publish_port_map(acc_name, port, _read_bing_muid(sess),
                                      (expected_email or "")
                                      or (emails[0] if emails else ""))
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

def _ensure_xdg_runtime() -> str:
    """确保 XDG_RUNTIME_DIR 存在、是绝对路径、权限 0700。

    容器里最常见的坑：面板注入的 XDG_RUNTIME_DIR 指向一个**不存在的目录**
    （如 /tmp/runtime-zhuque 在容器重启后没了）。后果是连锁的：
      · chromium 直接报 `XDG_RUNTIME_DIR is invalid or not set` 并退出；
      · labwc/wayvnc 同样依赖它，起不来 → 根本没有 wayland socket；
      · websockify 却能照常起来（它只用 TCP）→ noVNC 页面打得开，
        但它转发到 localhost:5900 时无人应答 → **页面一片空白**。
    这正是「日志说桌面已启动、窗口一个没有、noVNC 空白」的完整链条。
    """
    d = (os.environ.get("XDG_RUNTIME_DIR") or "").strip()
    if not d or not os.path.isabs(d):
        d = f"/tmp/runtime-{os.getuid()}"
        os.environ["XDG_RUNTIME_DIR"] = d
    try:
        existed = os.path.isdir(d)
        os.makedirs(d, mode=0o700, exist_ok=True)
        os.chmod(d, 0o700)
        if not existed:
            logger.info(f"  🧰 已创建 XDG_RUNTIME_DIR: {d}（容器重启后常见缺失，"
                        f"缺了 labwc/wayvnc/chromium 都起不来）")
    except Exception as e:
        logger.warning(f"⚠️ 准备 XDG_RUNTIME_DIR 失败（{d}）: {e}")
    return d


def _run_desktop(*args):
    """调用桌面启停脚本（desktop.sh），返回 (ok, output)"""
    try:
        ret = subprocess.run([DESKTOP_SCRIPT] + list(args),
                             capture_output=True, text=True, timeout=60)
        return ret.returncode == 0, ret.stdout.strip() or ret.stderr.strip()
    except Exception as e:
        return False, str(e)


_NOVNC_LAST_CHECK = 0.0     # desktop_healthcheck 上次自检时间（60 秒内不重复查）


def _novnc_port() -> int:
    """noVNC(websockify) 端口：优先从 LUMEN_URL 里取，取不到按 8080"""
    try:
        m = re.search(r"https?://[^/\s]*?:(\d{2,5})", LUMEN_URL or "")
        if m:
            return int(m.group(1))
    except Exception:
        pass
    return 8080


def _release_plan_http_for_desktop():
    """拉起 noVNC 桌面前，若自建计划接口占着 noVNC 端口就主动关掉让位。

    冲突链条（实测 2026-11-21 16:39）：
      无头启动 → write_run_plan → ensure_plan_http 在 8080 起迷你接口
      → 检测未登录 → desktop.sh start 想让 websockify 绑 8080，端口被占
      → websockify 起不来 → 8080 上只有迷你接口（/vnc.html 返回 404）
      → 用户打不开 GUI 页面。
    此时 labwc/wayvnc/chromium 都在，唯独没有 websockify 进程 —— 与现场一致。
    计划/端口映射文件已由 write_run_plan / _publish_port_map 写进 websockify 的
    静态目录（/usr/share/novnc），关掉自建接口后脚本猫仍能经 websockify 读到。
    """
    global _PLAN_HTTP_PORT, _PLAN_HTTP_SERVER, _PLAN_HTTP_YIELDED
    novnc_port = _novnc_port()
    # 只关「本进程自己起的、且正好占着 noVNC 端口」的接口；
    # 若 _PLAN_HTTP_PORT == novnc_port 但 server 对象是 None，说明是复用了
    # 别的服务（websockify 本身），不能误关。
    if _PLAN_HTTP_PORT != novnc_port or _PLAN_HTTP_SERVER is None:
        return
    try:
        _PLAN_HTTP_SERVER.shutdown()      # 停 serve_forever
        _PLAN_HTTP_SERVER.server_close()  # 释放 8080 监听
        logger.info(f"  🧹 已关闭占用 noVNC 端口 {novnc_port} 的自建计划接口，"
                    f"让位给 websockify（计划文件已在静态目录，脚本猫照常可读）")
    except Exception as e:
        logger.warning(f"  ⚠️ 关闭自建计划接口失败（{novnc_port}）: {e}")
    _PLAN_HTTP_SERVER = None
    _PLAN_HTTP_PORT = 0
    _PLAN_HTTP_YIELDED = True


def desktop_healthcheck(force: bool = False):
    """桌面拉起后自检 noVNC 到底能不能用，把结论写进日志。

    为什么需要：desktop.sh 打印的「桌面已启动（labwc+wayvnc+websockify）」只是它
    自己的说辞。实测（容器内）出现过这样一种形态：
        websockify 起来了（0.0.0.0:8080）→ noVNC 页面打得开
        labwc / wayvnc 没起来           → localhost:5900 没人应答 → **页面空白**
        chromium 报 XDG_RUNTIME_DIR is invalid or not set → 窗口也没有
    也就是说「页面能访问」和「能看到桌面」是两件事，必须分别验证：
      ① 8080（websockify，提供页面）② 5900（wayvnc，提供画面）
      ③ compositor（labwc/sway/weston 任一）+ wayvnc + websockify 进程
      ④ /vnc.html 真的能返回内容
    60 秒内只查一次；force=True 强制重查。"""
    global _NOVNC_LAST_CHECK
    if not force and time.time() - _NOVNC_LAST_CHECK < 60:
        return True
    _NOVNC_LAST_CHECK = time.time()
    port = _novnc_port()
    problems = []

    def _conn(p):
        try:
            s = socket.create_connection(("127.0.0.1", p), timeout=2)
            s.close()
            return True
        except Exception:
            return False

    # ① 页面端口（websockify）
    listening = _conn(port)
    if not listening:
        problems.append(f"端口 {port}（websockify）无法连接")
    # ② VNC 端口（wayvnc）：websockify 只是转发，5900 没人听 → 页面空白
    vnc_ok = _conn(5900)
    if not vnc_ok:
        problems.append("端口 5900（wayvnc）无人监听 —— noVNC 页面会是空白")

    # ③ 关键进程：compositor 不限 labwc（镜像里也可能是 sway/weston）
    compositors = [n for n in ("labwc", "sway", "weston") if _pids_by_comm((n,))]
    missing = []
    if not compositors:
        missing.append("labwc/sway（合成器）")
    if not _pids_by_comm(("wayvnc",)):
        missing.append("wayvnc")
    # websockify 的进程名是 python3（ps 里显示 python3 /usr/bin/websockify），
    # 按 comm 匹配不到很正常 → 上面用「8080 能否连上」判断它是否活着
    if missing:
        problems.append(f"进程缺失: {', '.join(missing)}")

    # ④ 页面内容
    code, size = None, 0
    if listening:
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/vnc.html", method="GET")
            with urllib.request.urlopen(req, timeout=3) as r:
                code, size = r.status, len(r.read() or b"")
        except Exception as e:
            problems.append(f"/vnc.html 请求失败（{e}）")

    if problems:
        logger.warning(f"  🩺 noVNC 自检未通过：{'；'.join(problems)}")
        try:
            ret = subprocess.run(["ss", "-lntp"], capture_output=True, text=True, timeout=5)
            for p in (port, 5900):
                hit = [ln.strip() for ln in ret.stdout.splitlines() if f":{p} " in ln + " "]
                logger.warning(f"     :{p} → {hit[0][:160] if hit else '无人监听'}")
        except Exception:
            pass
        try:
            ret = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True,
                                 text=True, timeout=5)
            alive = [ln.strip()[:140] for ln in ret.stdout.splitlines()
                     if any(k in ln for k in ("labwc", "sway", "weston", "wayvnc",
                                              "websockify"))]
            for ln in alive[:8]:
                logger.warning(f"     进程: {ln}")
            if not alive:
                logger.warning("     进程: 没有找到任何 labwc/sway/wayvnc/websockify")
        except Exception:
            pass
    else:
        logger.info(f"  🩺 noVNC 自检通过：{port} 可连、5900 有 wayvnc、"
                    f"/vnc.html {code}（{size} 字节），合成器 {compositors[0]} 在运行")
    return not problems


def desktop_status() -> bool:
    """桌面（labwc）是否在运行"""
    ok, out = _run_desktop("status")
    return ok and "running" in out


def _desktop_running() -> bool:
    """桌面到底起没起：desktop.sh status 说 running，或有真的能连上的 wayland socket。

    为什么要加后半句：desktop.sh status 会误报（实测桌面明明起着、长账号的窗口都
    已经显示了，status 仍返回非 running）。此时若按 status 判断就会再调一次
    `desktop.sh start`，可能重建 rc.xml、干扰已经在显示的多账号窗口。
    有活的 wayland socket = 合成器在跑，这个判据比 status 可靠。"""
    if desktop_status():
        return True
    return bool(_wayland_socket_target()[1])


def _build_gui_cmd(user_dir: str, port: int, platform: str = "wayland", prep: bool = True):
    """构造 GUI chromium 启动命令列表（带界面，供 labwc 桌面显示）。
    platform=wayland（默认）走 --ozone-platform=wayland；x11 为兜底重试用。
    不使用 --start-maximized：窗口以普通大小映射，由 labwc rc.xml 的 windowRule
    按标题【账号名】平铺到各自位置，多账号窗口同时在桌面显示。
    起始页为本地 HTML（title 即【账号名】，立即跳转 rewards），确保窗口映射时
    labwc 就能按标题匹配到平铺规则。"""
    chrome = find_chrome()
    if prep:
        # 清 profile（杀旧实例 + 删 Singleton 锁）比较贵（每个账号约 1 秒），
        # 只在真正要拉起窗口前做一次；单纯重写命令文本时传 prep=False。
        _prep_profile(user_dir)
    # 账号名取自 user 目录后缀 user-<name>
    name = os.path.basename(user_dir).replace("user-", "")
    start_page = write_login_start_page(name)
    cmd = [
        chrome,
        "--no-sandbox",
        f"--user-data-dir={user_dir}",
        # 新用户首次运行要经 CDP 装「脚本猫」未打包扩展（Chrome 137+ 必须开这个开关；
        # 老版 Chromium 不认识该参数会忽略，不影响 --load-extension）
        "--enable-unsafe-extension-debugging",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
        "--disable-dev-shm-usage",
        f"--ozone-platform={platform}",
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


def _proc_environ(pid: int) -> dict:
    """读 /proc/<pid>/environ（进程启动时的真实环境）"""
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            raw = f.read()
    except Exception:
        return {}
    env = {}
    for item in raw.split(b"\0"):
        if b"=" in item:
            k, v = item.split(b"=", 1)
            env[k.decode("utf-8", "replace")] = v.decode("utf-8", "replace")
    return env


def _pids_by_comm(names) -> list:
    """按 /proc/<pid>/comm（进程名）找 PID"""
    wanted = set(names)
    pids = []
    try:
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            try:
                with open(f"/proc/{entry}/comm", "r") as f:
                    comm = f.read().strip()
            except Exception:
                continue
            if comm in wanted:
                pids.append(int(entry))
    except Exception:
        pass
    return pids


def _unix_alive(path: str) -> bool:
    """Unix socket 是否真的能连上（只有文件残留、没人监听的会被排除）"""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(1.0)
        try:
            s.connect(path)
        finally:
            s.close()
        return True
    except Exception:
        return False


def _unix_sockets_from_proc(path: str = "/proc/net/unix") -> list:
    """从 /proc/net/unix 读出所有 wayland socket 的文件路径。

    这是最可靠的来源：内核直接告诉你「哪些 socket 真的被 bind 了」，
    不依赖进程环境变量、不依赖目录猜测（面板进程和 labwc 的
    XDG_RUNTIME_DIR 不同、甚至 connect 被权限挡住时都还能看到路径）。

    注意 socket 名：标准的 `$XDG_RUNTIME_DIR/wayland-0` **不带 .sock 后缀**
    （labwc/sway 都是这种），有的合成器（如 niri）才叫 `wayland-1.xxx.sock`。
    所以这里只按 `wayland-` 前缀匹配，不要求后缀。"""
    out = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            next(f, None)          # 跳过表头
            for line in f:
                parts = line.split()
                if len(parts) < 8:
                    continue
                p = parts[-1]
                if p.startswith("/") and os.path.basename(p).startswith("wayland-"):
                    out.append(p)
    except Exception:
        pass
    return out


def _list_wayland_socks(d: str) -> list:
    """目录下的 wayland socket 名（标准命名 `wayland-0` 不带 .sock 后缀，也要认
    `wayland-1.xxx.sock` 这种 niri 风格）；wayland-0 排最前，其余按名字排序。"""
    try:
        names = [n for n in os.listdir(d) if n.startswith("wayland-")]
    except Exception:
        return []
    names.sort(key=lambda n: (n != "wayland-0", n))
    return names


def _compositor_runtime_dirs() -> list:
    """从 compositor 进程（labwc/wayvnc/sway/weston）的 /proc/<pid>/environ 取
    XDG_RUNTIME_DIR。这是「窗口该连哪个 socket」的唯一权威来源：panel 进程自己的
    XDG_RUNTIME_DIR 可能和 compositor 完全不同（实测就是这个坑）。"""
    dirs = []
    for pid in _pids_by_comm(("labwc", "wayvnc", "sway", "weston", "Xwayland")):
        d = _proc_environ(pid).get("XDG_RUNTIME_DIR")
        if d and d not in dirs:
            dirs.append(d)
    return dirs


def _wayland_socket_target():
    """返回真实可用的 (XDG_RUNTIME_DIR, WAYLAND_DISPLAY)；找不到返回 (None, None)。

    为什么不能用 os.environ 里的值：面板进程的 XDG_RUNTIME_DIR 和 desktop.sh 起的
    compositor（labwc）不一定在同一个目录。旧实现把面板的 XDG_RUNTIME_DIR 硬写进
    窗口命令，desktop.sh 的 autostart 执行它时反而覆盖掉了 labwc 的真实环境，于是
    chromium 报「Failed to connect to Wayland display: No such file or directory」
    当场退出——桌面明明起着，窗口一个都不出来。

    探测顺序（越靠前越可信）：
    ① compositor 进程环境目录里的 socket（最权威，能排除系统里别的 wayland 会话）；
    ② /proc/net/unix 里真的 bind 了、并且能连上的 wayland socket；
    ③ 面板 env + 常见 runtime 目录 + socket 所在目录里的 wayland-*（都要 connect 成功）；
    ④ 仍没有可连的，但 /proc/net/unix 有记录（可能只是权限连不上）→ 用它。"""
    comp_dirs = _compositor_runtime_dirs()
    net_paths = _unix_sockets_from_proc()

    # ① compositor 自己的 runtime 目录
    for p in net_paths:
        d, n = os.path.split(p)
        if d in comp_dirs and _unix_alive(p):
            return d, n
    for d in comp_dirs:
        for n in _list_wayland_socks(d):
            if _unix_alive(os.path.join(d, n)):
                return d, n

    # ② 任意可连的 wayland socket
    for p in net_paths:
        if _unix_alive(p):
            d, n = os.path.split(p)
            return d, n

    # ③ 面板 env / 常见目录
    dirs = list(comp_dirs)
    for d in (os.environ.get("XDG_RUNTIME_DIR"), "/tmp/runtime-zhuque",
              f"/run/user/{os.getuid()}"):
        if d and d not in dirs:
            dirs.append(d)
    for d in glob.glob("/tmp/runtime-*"):
        if d not in dirs:
            dirs.append(d)
    for p in net_paths:                      # socket 所在目录也加进来（不必猜）
        d = os.path.dirname(p)
        if d and d not in dirs:
            dirs.append(d)
    for d in dirs:
        for n in _list_wayland_socks(d):
            if _unix_alive(os.path.join(d, n)):
                return d, n

    # ④ 有监听记录但连不上（权限）→ 仍用它
    if net_paths:
        d, n = os.path.split(net_paths[0])
        return d, n
    return None, None


def _wait_wayland_socket(timeout: float = 5.0):
    """等 Wayland socket 出现（桌面刚拉起时可能晚几十毫秒~几秒）"""
    deadline = time.time() + max(0, timeout)
    while True:
        xdg, disp = _wayland_socket_target()
        if disp:
            return xdg, disp
        if time.time() >= deadline:
            return None, None
        time.sleep(0.5)


def _x11_target():
    """可用的 X11 DISPLAY（Xwayland/Xvfb）；没有返回 None"""
    d = (os.environ.get("DISPLAY") or "").strip()
    if d:
        return d
    socks = sorted(glob.glob("/tmp/.X11-unix/X*"))
    if socks:
        return ":" + os.path.basename(socks[0])[1:]
    return None


def _gui_wayland_display():
    """当前真实可用的 WAYLAND_DISPLAY 名；探测不到返回 None（不再瞎猜 wayland-0）"""
    return _wayland_socket_target()[1]


def _gui_log_path(name: str) -> str:
    """每个账号 GUI 浏览器（窗口命令）的输出日志路径"""
    return f"/tmp/gui-browser-{name}.log"


def write_gui_cmds(entries, platform: str = "wayland", prep: bool = True):
    """写入待登录账号的 GUI 浏览器启动命令文件到 /tmp/gui-browser-cmds/。
    entries: [(name, user_dir, port), ...]
    只覆盖本次 entries 对应的账号文件，保留目录中其它账号（支持多次调用累积窗口）。
    labwc autostart / desktop.sh launch_windows 会遍历执行目录下每个 .sh；
    脚本自己也会直接执行它们（见 launch_gui_window），不把成败全押在桌面脚本上。
    WAYLAND_DISPLAY/XDG_RUNTIME_DIR 只在「真的能连上」时才写死，探测不到就留空
    让桌面 autostart 继承 labwc 自己的环境（写错必然 100% 起不来）。
    命令行的 stdout/stderr 重定向到 /tmp/gui-browser-<账号>.log：浏览器起不来时
    能直接看到它为什么退出（以前输出被丢弃，只能看到「未检测到」这一句）。"""
    try:
        os.makedirs(GUI_CMD_DIR, exist_ok=True)
    except Exception as e:
        logger.warning(f"⚠️ 初始化 GUI 命令目录失败: {e}")
        return False
    ok = True
    xdg, display = _wayland_socket_target()
    x11_display = _x11_target() or ":0"
    if platform != "x11" and not display:
        # 桌面还没起来时探测不到 socket 属正常（命令交给 autostart 继承环境）；
        # 桌面已经在跑还找不到，才是真问题。
        if desktop_status():
            logger.warning("  ⚠️ 桌面在跑但未探测到可连接的 Wayland socket：窗口命令不覆盖 "
                           "WAYLAND_DISPLAY/XDG_RUNTIME_DIR")
        else:
            logger.info("  🖥️ 桌面尚未启动：窗口命令不写死 WAYLAND_DISPLAY/XDG_RUNTIME_DIR"
                        "（由桌面 autostart 继承 compositor 环境）")
    for name, user_dir, port in entries:
        cmd = _build_gui_cmd(user_dir, port, platform=platform, prep=prep)
        # 转义为 shell 单行命令（labwc autostart / desktop.sh 用 sh 执行）。
        # 显式指定 WAYLAND_DISPLAY/XDG_RUNTIME_DIR：复用桌面时经 docker exec
        # 启动窗口命令会继承面板进程的 wayland-0（正确，与 labwc socket 一致）。
        # 此 chromium 忽略 --lang 参数，必须同时给 LANG/LANGUAGE 环境变量 UI 才是中文。
        if platform == "x11":
            env_prefix = f"LANG=zh_CN.UTF-8 LANGUAGE=zh_CN:zh DISPLAY={x11_display}"
        elif display:
            env_prefix = (f"LANG=zh_CN.UTF-8 LANGUAGE=zh_CN:zh "
                          f"WAYLAND_DISPLAY={display} XDG_RUNTIME_DIR={xdg}")
        else:
            env_prefix = "LANG=zh_CN.UTF-8 LANGUAGE=zh_CN:zh"
        log = _gui_log_path(name)
        line = (f"{env_prefix} " + " ".join(shlex.quote(c) for c in cmd)
                + f" >> {shlex.quote(log)} 2>&1")
        path = os.path.join(GUI_CMD_DIR, f"{name}.sh")
        try:
            with open(path, "w", encoding="utf-8") as f:
                # 第二行写日志分隔与启动时刻，便于区分多轮启动
                f.write(f"echo \"===== $(date '+%F %T') GUI 浏览器启动（{platform}）=====\""
                        f" >> {shlex.quote(log)}\n")
                f.write(line + "\n")
            logger.info(f"  📝 已写入 GUI 窗口命令: {path}（日志 {log}）")
        except Exception as e:
            logger.warning(f"⚠️ 写入 {name} 的 GUI 命令失败: {e}")
            ok = False
    return ok


def launch_gui_window(name: str, platform: str = "wayland"):
    """直接执行自己写的窗口命令（不依赖 labwc autostart / desktop.sh start-windows）。

    桌面起来了但一个浏览器都没有，最常见的两种情形是「autostart 没执行这些 .sh」
    和「desktop.sh 没有 start-windows / 它执行失败」——这两种在脚本这边都是黑盒，
    原实现只能干等 GUI_READY_TIMEOUT 秒然后静默回退无头。命令是我们自己写的、
    环境变量也是我们自己算的，直接交给 sh 跑，成败立刻可见（输出已重定向到
    /tmp/gui-browser-<账号>.log）。
    返回 Popen 对象（用于判断进程是否已经退出退出）；命令文件缺失返回 None。"""
    sh = os.path.join(GUI_CMD_DIR, f"{name}.sh")
    if not os.path.exists(sh):
        logger.warning(f"  ⚠️ 窗口命令缺失（{sh}），无法直接拉起 {name}")
        return None
    try:
        # 面板进程自身的 XDG_RUNTIME_DIR 可能和 compositor 不同：这里显式喂
        # 探测到的真实值；.sh 里若已写死则以后者为准（两者现在一致）。
        env = dict(os.environ)
        display = None
        if platform != "x11":
            xdg, display = _wayland_socket_target()
            if xdg and display:
                env["XDG_RUNTIME_DIR"] = xdg
                env["WAYLAND_DISPLAY"] = display
        proc = subprocess.Popen(["sh", sh], stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=env, start_new_session=True)
        logger.info(f"  ▶️  已直接执行窗口命令 {sh}（PID={proc.pid}，"
                    f"{'X11' if platform == 'x11' else 'WAYLAND_DISPLAY=' + (display or '继承')}）")
        return proc
    except Exception as e:
        logger.warning(f"  ⚠️ 直接执行窗口命令失败（{e}）")
        return None


def _wait_gui_cdp(port: int, timeout: float, proc=None) -> bool:
    """在 timeout 秒内轮询该端口的 CDP 页面是否就绪。
    传了 proc 时顺带盯着拉起的 sh 进程：chromium 一报错退出就立刻返回，
    不用干等满超时（用 poll() 而不是 /proc：子进程退出后是僵尸，/proc 还在）。"""
    deadline = time.time() + max(1, timeout)
    while time.time() < deadline:
        if port and _find_page_target(port):
            return True
        if proc is not None and proc.poll() is not None:
            return False     # 进程已退出（chromium 直接报错退出），别等了
        time.sleep(0.5)
    return False


def dump_gui_log(name: str, tail: int = 15):
    """GUI 浏览器起不来时，把它自己的报错打出来（不用再靠猜）"""
    path = _gui_log_path(name)
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()[-tail:]
    except FileNotFoundError:
        logger.warning(f"  📄 GUI 日志不存在（{path}）：窗口命令根本没被执行过")
        return
    except Exception as e:
        logger.warning(f"  📄 读取 GUI 日志失败（{path}）: {e}")
        return
    if not lines:
        logger.warning(f"  📄 GUI 日志为空（{path}）：.sh 被执行了但没有任何输出")
        return
    logger.warning(f"  📄 GUI 浏览器日志尾部（{path}）：")
    for ln in lines:
        logger.warning(f"     {ln}")


def ensure_gui_window(name: str, user_dir: str, port: int, autostart: bool = True) -> bool:
    """确保单个账号的 GUI 浏览器真的起来（先等桌面自动拉，再自己拉，最后换 X11）。
    autostart=False 表示桌面本来就在跑（autostart 只在合成器启动那一刻执行过一次，
    不会因为新写一个 .sh 就自动拉起）——此时不必干等，直接自己拉起窗口。
    返回 CDP 是否就绪。"""
    if not port:
        # CDP 已关闭（CDP_BASE_PORT=0）：只能靠进程判断，没有端口可等
        if get_running_pid(user_dir):
            return True
        spawn = launch_gui_window(name)
        deadline = time.time() + max(5, GUI_AUTOSTART_WAIT)
        while time.time() < deadline:
            if get_running_pid(user_dir):
                return True
            if spawn is not None and spawn.poll() is not None:
                break
            time.sleep(0.5)
        dump_gui_log(name)
        return False

    if autostart and _wait_gui_cdp(port, GUI_AUTOSTART_WAIT):
        return True
    if get_running_pid(user_dir):
        # 进程已经在了，只是 CDP 还没起来 → 继续等，别重复启动抢同一个 profile
        logger.info(f"  ⏳ {name} 的 GUI 浏览器进程已存在，继续等待 CDP 就绪...")
        return _wait_gui_cdp(port, max(10, GUI_READY_TIMEOUT - GUI_AUTOSTART_WAIT))

    # 自己拉起前重新写一次窗口命令：此刻桌面已起来，能探测到真实可连的 socket。
    # 探测不到 Wayland、但有 X（Xwayland/Xvfb）→ 直接按 X11 拉起，省一轮白等。
    platform = "wayland"
    xdg, wl_display = _wait_wayland_socket(10)
    if not wl_display and not _x11_target():
        # 没有任何可用的显示后端（合成器没起来 / XDG_RUNTIME_DIR 不对）。
        # 此时再自己执行窗口命令只会让 chromium 当场报错退出、把日志刷满，
        # 对结果毫无帮助 —— 保持 old 的行为：继续等桌面 autostart，等到超时为止。
        logger.warning("  ⚠️ 既无 Wayland socket 也无 X11 DISPLAY（合成器可能没起来），"
                       "不再自己拉窗口，继续等桌面 autostart")
        if _wait_gui_cdp(port, max(10, GUI_READY_TIMEOUT - GUI_AUTOSTART_WAIT)):
            return True
        dump_gui_log(name)
        return False
    if not wl_display:
        platform = "x11"
        logger.warning(f"  ⚠️ 没有可连接的 Wayland socket（{xdg or '未找到'}），改用 X11 拉起窗口")
    if autostart:
        logger.info(f"  🖥️ 桌面未在 {GUI_AUTOSTART_WAIT} 秒内拉起 {name} 的窗口，改为自己执行窗口命令")
    else:
        logger.info(f"  🖥️ 桌面已在运行，直接执行 {name} 的窗口命令")
    write_gui_cmds([(name, user_dir, port)], platform=platform, prep=False)
    spawn = launch_gui_window(name, platform=platform)
    if _wait_gui_cdp(port, max(10, GUI_READY_TIMEOUT - GUI_AUTOSTART_WAIT), proc=spawn):
        return True

    if platform != "x11" and _x11_target():
        logger.warning("  ⚠️ Wayland 下始终没有窗口，改用 X11 重试一次")
        write_gui_cmds([(name, user_dir, port)], platform="x11", prep=False)
        spawn = launch_gui_window(name, platform="x11")
        if _wait_gui_cdp(port, GUI_X11_RETRY_TIMEOUT, proc=spawn):
            return True

    dump_gui_log(name)
    return False


def ensure_gui_windows(entries, autostart: bool = True) -> set:
    """多账号：并行等桌面自动拉窗口 → 对没起来的自己执行窗口命令 → 仍不行换 X11。
    autostart=False（桌面本来就在跑）时跳过等待，直接自己拉窗口。
    entries: [(name, user_dir, port), ...]；返回已就绪的账号名集合。"""
    ready = set()

    def _await(entries_left, timeout):
        deadline = time.time() + max(1, timeout)
        while True:
            for n, u, p in entries_left:
                if n in ready:
                    continue
                if p and _find_page_target(p):
                    ready.add(n)
                elif not p and get_running_pid(u):   # CDP 关闭：只能看进程
                    ready.add(n)
            if len(ready) >= len(entries) or time.time() >= deadline:
                return
            time.sleep(0.5)

    if not entries:
        return ready
    if autostart:
        _await(entries, GUI_AUTOSTART_WAIT)
    todo = [e for e in entries if e[0] not in ready]
    if todo:
        # 桌面已起来：重新探测真实 socket 并重写窗口命令，再自己拉起
        platform = "wayland"
        _xdg, wl_display = _wait_wayland_socket(5)
        if not wl_display:
            if _x11_target():
                platform = "x11"
                logger.warning("  ⚠️ 没有可连接的 Wayland socket，改用 X11 拉起窗口")
            else:
                logger.warning("  ⚠️ 既无 Wayland socket 也无 X11 DISPLAY，GUI 窗口多半起不来")
        write_gui_cmds(todo, platform=platform, prep=False)
        for n, u, _p in todo:
            if get_running_pid(u):
                continue          # 进程在，只是 CDP 慢，不要重复启动
            if autostart:
                logger.info(f"  🖥️ 桌面未自动拉起 {n} 的窗口，改为自己执行窗口命令")
            else:
                logger.info(f"  🖥️ 桌面已在运行，直接执行 {n} 的窗口命令")
            launch_gui_window(n, platform=platform)
        _await(todo, max(10, GUI_READY_TIMEOUT - GUI_AUTOSTART_WAIT))
        todo = [e for e in todo if e[0] not in ready]
        if todo and platform != "x11" and _x11_target():
            logger.warning(f"  ⚠️ Wayland 下仍无窗口：{[e[0] for e in todo]}，改用 X11 重试一次")
            write_gui_cmds(todo, platform="x11", prep=False)
            for n, u, _p in todo:
                if not get_running_pid(u):
                    launch_gui_window(n, platform="x11")
            _await(todo, GUI_X11_RETRY_TIMEOUT)
    for n, _u, _p in todo:
        if n not in ready:
            dump_gui_log(n)
    return ready


def cleanup_gui_cmd_dir(valid_names):
    """清理 GUI 命令目录中不属于 valid_names 的窗口命令文件；
    valid_names 为空 = 全部删除（任务启动时用：上一轮的 .sh 可能带着失效的
    WAYLAND_DISPLAY/XDG_RUNTIME_DIR，被执行就会直接失败）。
    desktop.sh 的 generate_rcxml 按目录下每个 .sh 生成一条平铺规则；残留文件
    （模板测试遗留的 _template.sh、旧账号 legacy.sh）会让规则数多于账号数，
    第 5 个窗口被平铺到 y=1080 屏幕外，导致进程在跑但窗口不可见。"""
    try:
        if not os.path.isdir(GUI_CMD_DIR):
            return
        valid = {f"{n}.sh" for n in valid_names}
        for f in os.listdir(GUI_CMD_DIR):
            if not f.endswith(".sh") or f in valid:
                continue
            try:
                os.remove(os.path.join(GUI_CMD_DIR, f))
                logger.info(f"  🧹 已清理残留窗口命令: {f}")
            except Exception:
                pass
    except Exception as e:
        logger.warning(f"⚠️ 清理 GUI 窗口命令残留失败: {e}")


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
    # 关键：无头启动阶段自建的计划接口可能正占着 noVNC 端口（8080），
    # 不先让位，desktop.sh 里的 websockify 就绑不上 → /vnc.html 404 → GUI 打不开。
    _release_plan_http_for_desktop()
    # 记录待登录账号列表（供桌面提示显示）
    try:
        names = "、".join(n for n, _, _ in entries)
        with open(LUMEN_HOSTNAME_FILE, "w", encoding="utf-8") as f:
            f.write(f"待登录: {names}\n")
    except Exception:
        pass
    if not write_gui_cmds(entries):
        return False
    if _desktop_running():
        logger.info("🖥️  桌面已在运行，复用当前桌面并启动 GUI 窗口")
        # 不调 start-windows（会重复拉起目录下所有 .sh，包括已登录账号的窗口），
        # autostart 也只在合成器启动时跑过一次 → 直接自己拉窗口，不等 autostart
        autostart = False
        # 复用桌面时也体检一次：labwc 还活着但 websockify 挂了，页面同样是空白
        if not desktop_healthcheck():
            logger.warning("  ⚠️ 桌面在跑但 noVNC 不可用，尝试重启桌面（stop → start）")
            _run_desktop("stop")
            time.sleep(2)
            ok, out = _run_desktop("start")
            logger.info(f"  {out or '（无输出）'}")
            desktop_healthcheck(force=True)
    else:
        logger.info(f"🖥️  正在拉起 noVNC 桌面（{len(entries)} 个账号待手动登录）...")
        ok, out = _run_desktop("start")
        if not ok:
            logger.warning(f"⚠️ 桌面启动失败: {out}")
            return False
        logger.info(f"  {out}")
        autostart = True
        desktop_healthcheck()
    # 等所有账号 GUI 浏览器就绪（CDP 端口可连）。首次启动 profile 较慢，
    # 超时给足（默认 45 秒），避免误判未就绪而回退无头与 GUI 实例抢同一 profile。
    # 桌面脚本（autostart）没真正执行 .sh 时，这里会自己补执行，
    # 不再「桌面起来了但没有窗口」。
    ready = ensure_gui_windows(entries, autostart=autostart)
    logger.info(f"🖥️  GUI 浏览器就绪 {len(ready)}/{len(entries)} 个，请打开 {LUMEN_URL} 手动登录（窗口标题带账号名）")
    return True


def stop_desktop():
    """停止 noVNC 桌面（登录完成后调用，回到无头省资源）"""
    global _PLAN_HTTP_YIELDED
    # 用 _desktop_running 而不是 desktop_status：status 会误报「没在跑」，
    # 那样桌面就永远停不掉，白占 CPU/内存。
    if not _desktop_running():
        return
    logger.info("🖥️  登录完成，停止桌面...")
    _run_desktop("stop")
    # websockify 随桌面一起停掉后 8080 会空出来：把之前让位的自建接口挂回去，
    # 否则脚本猫在这之后的每次唤醒（每 20 分钟）就读不到端口映射。
    if _PLAN_HTTP_YIELDED:
        time.sleep(1)   # 等 websockify 释放 8080
        ensure_plan_http(_PLAN_HTTP_TEXT)
        _verify_plan_http(_PLAN_HTTP_PORT)
        _PLAN_HTTP_YIELDED = False


# ==============================
# 🧭 登录向导（BING_INIT_ACCOUNTS 默认的登录方式）
#    为什么按站点来：Edge 分钟不涨 / 积分不结算，根因常常不是脚本，而是「某个域没登录」——
#      · login.live.com 没有 MSA 会话 → 后面每个站都要重新登一次；
#      · rewards.bing.com 没有 _RwBf → 连签页 SSR 给的是未登录版本（脚本 1.3.30 起能识别）；
#      · www.bing.com 没有 SRCHUID/_EDGE_S → 搜索 / 阅读 / 连签全按未登录处理。
#    以前初始化只判断「rewards dashboard 能不能打开」：登上了不等于每个域都有会话，
#    于是出现「日志显示已登录，Edge 分钟却永远不涨」。这里每个域单独判、单独开、单独等。
#    判据只认 cookie **名**（值在 Chrome 里是加密的，判断「有没有这个会话」名字就够）。
# ==============================
LOGIN_SITES = (
    # key, 名称, 打开的页面, 判据 cookie（任一存在即算这站已登录）, 人工通过标准
    ("msa", "微软账号登录", "https://login.live.com/",
     ("ESTSAUTH", "ESTSAUTHPERSISTENT", "MSPAuth", "MSPProf", "RPSSecAuth", "WLSSC"),
     "输入邮箱 → 密码 →（如有）短信 / 验证器验证"),
    ("bing", "必应搜索", "https://www.bing.com/",
     ("SRCHUID", "_EDGE_S", "NAP", "SRCHUSR"),
     "右上角出现头像 / 账号按钮（不再显示「登录」）"),
    ("rewards", "Rewards 积分页", "https://rewards.bing.com/earn",
     ("_RwBf", "RwBf", "_C_Auth"),
     "页面顶部有积分余额，且「分钟」连签卡带进度"),
    # 这一项以前打开的是 prod.rewardsplatform.microsoft.com 的根路径 —— 那里是 404，
    # 没有前端 JS 去调 dapi，服务端永远不会下发 _C_Auth/RwBf，于是每次初始化都必红、
    # 还要白等 5 分钟。真正下发这几个 cookie 的是 rewards 的页面本身（前端跑起来后调接口），
    # 所以改成打开和脚本读 Edge 分钟同一页：rewards.bing.com/earn?section=streaks。
    # 缺这些 cookie 的直接后果：连签页 SSR 给未登录版本 → Edge 分钟真值读不到、
    # 只能按「次数×5」估算，报满了也不结算。所以这一项必须能红，且红得有意义。
    # ⚠ 1.2.43：判据里必须带 **_RwBf（下划线）**。容器里 profile 实际落的是 `_RwBf`，
    #   `RwBf`（无下划线）和 `_C_Auth` 现在都不再下发 —— 12-12 实测：同一台 profile、
    #   同一个域，上一行「Rewards 积分页」判 ✅ 已有 _RwBf，这一行却判 ❌ 缺 _C_Auth / RwBf，
    #   于是每次初始化都假红 → 白等 2 分钟 → 白拉一次 noVNC 桌面让人登录 → 最后什么都对不上。
    ("dapi", "Rewards 会话（Edge 分钟）", "https://rewards.bing.com/earn?section=streaks",
     ("_RwBf", "_C_Auth", "RwBf"),
     "等到页面出来积分余额和「Edge」连签卡（不是 404 / 空白页）"),
    ("account", "账号中心", "https://account.live.com/",
     ("ESTSAUTH", "MSPAuth", "RPSSecAuth"),
     "能看到头像和姓名"),
)
LOGIN_SITE_WAIT = int(get_env("LOGIN_SITE_WAIT", "300"))   # 每个页面最多等多久（秒）
LOGIN_SITES_HINT = {s[0]: s[4] for s in LOGIN_SITES}        # key → 人工通过标准（向导里提示用）

# 每站的等待预算（秒）：{key: (静默补会话, 人工向导)}，没列的用上面两个全局值。
#   · dapi 从「prod 的 404 根路径」换成 rewards 的 SPA 页后，要等前端 JS 真去调一次接口
#     （页面加载 5~10 秒 + 接口往返），15 秒经常差一点点，给 30；
#   · 反过来人工向导那一步不用久等：页面出来就有 cookie，出不来就是真没登录，
#     让人对着一个页面干等 5 分钟毫无意义，收到 90 秒。
LOGIN_SITE_BUDGET = {
    "dapi": (int(get_env("LOGIN_DAPI_HYDRATE_WAIT", "30")),
             int(get_env("LOGIN_DAPI_TOUR_WAIT", "90"))),
}

# ==============================
# 🤖 静默补会话：把「人工只要登一页」变成真的
#    MSA（login.live.com）一旦有会话，其余四个域的 cookie 是服务端在 302 链上
#    自己 Set-Cookie 下发的（bing → rewards → dapi → account），**不需要任何人工操作**。
#    以前向导会让人把 5 个页面全点一遍，其实只有第一页真的需要人。
#    边界也说清：密码 / 短信码 / 验证器只能由人来（本项目不存密码），所以「自动」= 
#    自动补 4 页、人工只登 1 页；profile 里连 MSA 会话都没有时，第一步无论如何都要人。
# ==============================
HYDRATE_ENABLE = str(os.getenv("BING_INIT_HYDRATE", "1")).strip().lower() in ("1", "true", "yes", "on")
LOGIN_HYDRATE_WAIT = int(get_env("LOGIN_HYDRATE_WAIT", "15"))      # 每站静默等 cookie 的预算（秒）
LOGIN_HYDRATE_ROUNDS = int(get_env("LOGIN_HYDRATE_ROUNDS", "2"))   # 补不齐时再走几轮 302 链


def _read_profile_cookies(user_dir):
    """只读 profile 的 Cookies 库，返回 [(host_key, name)]；读不到返回 None。
    不碰 value：Chrome 的 value 加密，判断「这个会话在不在」看名字就够。"""
    cdb = os.path.join(user_dir, "Default", "Cookies")
    if not os.path.exists(cdb):
        return None
    tmp = cdb + ".sitecheck"
    try:
        for ext in ("", "-wal", "-shm"):
            src = cdb + ext
            if os.path.exists(src):
                shutil.copy2(src, tmp + ext)
        con = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True, timeout=3)
        try:
            rows = con.execute("select host_key, name from cookies").fetchall()
            return [(str(h or ""), str(n or "")) for h, n in rows]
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


def _online_site_plan(port):
    """在线版站点判定（浏览器活着时最准：含 HttpOnly、含还没落盘的 cookie）。
    cookie 按域存储，不导航也能读——getCookies(urls=[url]) 返回该域已有的全部 cookie。"""
    try:
        target = _find_page_target(port)
        if not target:
            return None
        sess = _CdpSession(target["webSocketDebuggerUrl"])
    except Exception:
        return None
    try:
        return _site_plan_with(lambda url: _site_probe(sess, url))
    finally:
        try:
            sess.close()
        except Exception:
            pass


def _site_plan_with(probe):
    """用给定的 cookie 取数函数算出站点计划（在线 / 离线两种来源共用同一套判据）。"""
    plan = []
    for key, label, url, required, hint in LOGIN_SITES:
        names = probe(url) or set()
        hit = [n for n in required if n in names]
        plan.append((key, label, url, required, bool(hit), hit))
    return plan


def _site_plan_best(port, user_dir):
    """优先在线判定，连不上 CDP 再退回读 profile（离线）。"""
    plan = _online_site_plan(port)
    if plan:
        return plan
    rows = _read_profile_cookies(user_dir)
    if rows is None:
        return None
    names = {n for _, n in rows}
    return _site_plan_with(lambda url: names)


def _log_site_plan(name, plan, hydrated=False):
    """把「需要登录哪些页面 / 哪些已经有了」打成一张小表（用户要的第一步就是这个）。
    同时标出：哪些页面脚本能自动补（🤖），哪些必须人来登（👤）。

    hydrated=True 表示这张表是「静默补会话已经跑过一遍之后」的复核结果：
    此时再说「不用你操作，脚本无头自动补完」就是骗人（12-12 日志：静默补了两轮没补齐，
    复核清单还在承诺自动补），改成明说「已经试过，没补上，要你手动过一下」。"""
    if not plan:
        logger.warning(f"  🧭 {name} 读不到 profile 的 cookie（浏览器数据未生成？），无法预判站点")
        return
    miss = [p for p in plan if not p[4]]
    msa_ok = any(p[0] == "msa" and p[4] for p in plan)
    logger.info(f"  🧭 {name} 登录清单（按 profile 现有 cookie 判定）：")
    for key, label, url, required, ok, hit in plan:
        if ok:
            note = f"已有 {', '.join(hit[:3])}"
        elif key == "msa" or not msa_ok:
            note = f"缺 {' / '.join(required[:3])} 👤需要你登"
        elif hydrated:
            note = f"缺 {' / '.join(required[:3])} 👤自动补没成功，要你登"
        else:
            note = f"缺 {' / '.join(required[:3])} 🤖可自动补"
        logger.info(f"     {'✅' if ok else '❌'} {label:<14} {note}")
    if miss:
        logger.info(f"     → 要打开 {len(miss)} 个页面：{'、'.join(p[1] for p in miss)}")
        human = [p for p in miss if p[0] == "msa" or not msa_ok]
        auto = [p for p in miss if p not in human]
        if auto and HYDRATE_ENABLE and not hydrated:
            logger.info(f"     → 其中 {len(auto)} 个脚本自动补（MSA 已登录，服务端会自己下发 cookie）")
        if human:
            logger.info(f"     → 你要登的只有：{'、'.join(p[1] for p in human)}")
        elif hydrated:
            logger.info(f"     → 静默补会话已经试过，没补上：{'、'.join(p[1] for p in miss)}"
                        "（页面上确实要点一下，脚本补不了）")
        elif HYDRATE_ENABLE:
            logger.info("     → 不用你操作，脚本无头自动补完")
    else:
        logger.info("     → 全部站点都已有会话，不需要打开任何页面")


def _hydrate_one(sess, url, required, budget=None):
    """静默访问一次 url，等 cookie 自己下发。返回 (ok, hit, host, ncookie)。
    判定与人工向导一致：判据 cookie 命中 **且** 页面不在登录域（否则只是「带着半份 cookie
    又跳回登录页」，那不算过）。"""
    budget = LOGIN_HYDRATE_WAIT if budget is None else budget
    _goto(sess, url)
    end = time.time() + max(1, budget)
    host, ncookie, hit = "", 0, []
    while time.time() < end:
        time.sleep(1)
        names = _site_probe(sess, url)
        if names is None:
            continue
        ncookie = len(names)
        hit = [n for n in required if n in names]
        host = (_read_page_state(sess) or {}).get("host") or ""
        if hit and not any(k in host for k in LOGIN_HOSTS):
            return True, hit, host, ncookie
    return False, hit, host, ncookie


def _wait_span(sites):
    """把这一批站点的「静默等待预算」写成一个区间（日志用）：15秒 或 15秒~30秒。"""
    waits = [(LOGIN_SITE_BUDGET.get(p[0]) or (LOGIN_HYDRATE_WAIT,))[0] for p in sites]
    lo, hi = min(waits), max(waits)
    return _fmt_dur(lo) if lo == hi else f"{_fmt_dur(lo)}~{_fmt_dur(hi)}"


def _hydrate_sites(sess, name, sites, deadline=None):
    """无头把「不用人登」的站点补上：按顺序访问，每站等 cookie 落地。
    返回**仍然缺**的站点列表（补上的就不再让人点）。"""
    left = list(sites)
    if not left:
        return left
    if not HYDRATE_ENABLE:
        logger.info(f"  🤖 {name} 静默补会话已关闭（BING_INIT_HYDRATE=0），这些页面仍要人工登")
        return left
    if any(p[0] == "msa" for p in left):
        # MSA 都没会话时，访问别的域也只会被弹回登录页，纯浪费时间和请求
        return left
    logger.info(f"  🤖 {name} 静默补会话：{len(left)} 个页面由服务端自己下发 cookie"
                f"（每站等 {_wait_span(left)}，最多 {max(1, LOGIN_HYDRATE_ROUNDS)} 轮）")
    done = set()
    for rnd in range(1, max(1, LOGIN_HYDRATE_ROUNDS) + 1):
        for key, label, url, required, _ok, _hit in left:
            if deadline and time.time() >= deadline:
                logger.info(f"     ⏰ 总等待时间用完，静默补会话停止（还剩 "
                            f"{len([p for p in left if p[0] not in done])} 个）")
                return [p for p in left if p[0] not in done]
            budget = (LOGIN_SITE_BUDGET.get(key) or (None, None))[0]
            good, hit, host, n = _hydrate_one(sess, url, required, budget)
            if good:
                done.add(key)
                logger.info(f"     ✅ 「{label}」自动补齐（命中 {', '.join(hit[:3])}，共 {n} 个 cookie）")
            else:
                logger.info(f"     🟡 第 {rnd} 轮「{label}」还没拿到"
                            f"（host={host or '未知'}，{n} 个 cookie）")
        left = [p for p in left if p[0] not in done]
        if not left:
            logger.info(f"  🤖 {name} 静默补会话完成：{len(sites)} 个页面全部自动补齐")
            return []
        if deadline and time.time() >= deadline:
            break
        if rnd < max(1, LOGIN_HYDRATE_ROUNDS):
            logger.info(f"     ↻ 还剩 {len(left)} 个，再走一轮 302 链"
                        f"（{'、'.join(p[1] for p in left)}）")
    logger.info(f"  🤖 {name} 静默补会话结束，仍有 {len(left)} 个要人工：{'、'.join(p[1] for p in left)}")
    return left


def _site_probe(sess, url):
    """读浏览器访问 url 时会带的 cookie 名集合（就是服务端实际收到的那份）。"""
    try:
        res = sess.call("Network.getCookies", {"urls": [url]}, timeout=8)
        return {str(c.get("name") or "") for c in (res.get("cookies") or [])}
    except Exception:
        return None


def run_login_tour(it, misses, deadline=None, hydrate=True):
    """逐站登录向导：能自动补的不打扰人，只有必须人登的那一页才停下来等。

    misses: [(key, label, url, required, ok, hit)]，只放还缺会话的站点。
    deadline: 总截止时间戳（time.time()），到点就把剩下的页面跳过。
    hydrate: 进来前是否还要再跑一次「静默补会话」。初始化模式里无头阶段已经补过
             LOGIN_HYDRATE_ROUNDS 轮并明确打印「仍有 N 个要人工」，切到桌面后再跑一遍
             等于自己打自己脸（12-12：11:21:09 说「仍有 1 个要人工」，11:21:09 又重新
             「静默补会话」，白等 62 秒才真正让人操作），所以那边传 False。
    返回最后一次在线探测结果 {"ok":bool,"sites":[...]}。"""
    name, port, user_dir = it["name"], it["port"], it["user_dir"]
    email = it["acc"].get("email") or ""
    logger.info("=" * 64)
    logger.info(f"🧭 {name} 登录向导：{len(misses)} 个页面待处理（能自动补的不打扰你）")
    try:
        target = _find_page_target(port)
        if not target:
            logger.warning(f"  ⚠️ {name} 没有可用的页面 target，跳过向导")
            return {"ok": False, "sites": []}
        sess = _CdpSession(target["webSocketDebuggerUrl"])
    except Exception as e:
        logger.warning(f"  ⚠️ {name} 连不上 CDP（{e}），跳过向导")
        return {"ok": False, "sites": []}

    results = []
    total = len(misses)
    pending = list(misses)
    try:
        # ① 先静默补一轮：MSA 已在会话时，其余域的服务端会自己下发 cookie —— 人不用点
        if pending and not hydrate:
            logger.info(f"  🤖 {name} 静默补会话这次跳过（前面已经补过 "
                        f"{max(1, LOGIN_HYDRATE_ROUNDS)} 轮没补齐，直接请你手动过）")
        if hydrate and pending and not any(p[0] == "msa" for p in pending):
            before = list(pending)
            pending = _hydrate_sites(sess, name, pending, deadline)
            gone = {p[0] for p in before} - {p[0] for p in pending}
            results += [{"key": p[0], "label": p[1], "ok": True} for p in before if p[0] in gone]

        # ② 剩下的是真的得人来（最典型：login.live.com 输入密码 / 短信码）
        asked = 0
        while pending:
            if deadline and time.time() >= deadline:
                logger.warning(f"  ⏰ {name} 总等待时间用完，剩下 {len(pending)} 个页面不再处理")
                break
            key, label, url, required = pending[0][:4]
            site_wait = (LOGIN_SITE_BUDGET.get(key) or (None, None))[1] or LOGIN_SITE_WAIT
            asked += 1
            logger.info(f"  ▶️ [{asked}/{total}] 打开「{label}」→ {url}")
            logger.info(f"     在 {LUMEN_URL} 里操作（窗口标题带账号名），直到：{LOGIN_SITES_HINT[key]}"
                        f"（本站最多等 {_fmt_dur(site_wait)}）")
            try:
                _goto(sess, url)
            except Exception as e:
                logger.warning(f"     ⚠️ 导航失败：{e}")

            end = time.time() + site_wait
            if deadline:
                end = min(end, deadline)
            passed = False
            host, ncookie = "", 0
            while time.time() < end:
                time.sleep(2)
                names = _site_probe(sess, url)
                if names is None:
                    continue
                ncookie = len(names)
                hit = [n for n in required if n in names]
                st = _read_page_state(sess) or {}
                host = st.get("host") or ""
                if hit and not any(k in host for k in LOGIN_HOSTS):
                    passed = True
                    logger.info(f"     ✅ 「{label}」通过（命中 {', '.join(hit[:3])}）")
                    break
            if not passed:
                logger.warning(f"     ⏭ 「{label}」超时未通过"
                               f"（当前 host={host or '未知'}，cookie {ncookie} 个）"
                               f"—— 先跳到下一个页面，最后再复核一次")
            results.append({"key": key, "label": label, "ok": passed})
            pending = pending[1:]
            # ③ 人只登了这一页的话，紧接着把剩下几页自动补掉（以前要人一页页点，纯浪费）
            if key == "msa" and passed and pending:
                before = list(pending)
                pending = _hydrate_sites(sess, name, pending, deadline)
                left = {p[0] for p in pending}
                fixed = [p for p in before if p[0] not in left]
                if fixed:
                    results += [{"key": p[0], "label": p[1], "ok": True} for p in fixed]
                    logger.info(f"     🤖 登录完成后，其余 {len(fixed)} 个页面已自动补齐"
                                f"（{'、'.join(p[1] for p in fixed)}，不用你操作）")
            # ④ 顺手提醒「保持登录」：没这个 cookie，浏览器重建后还得再登一次
            if key == "msa" and passed:
                live = _site_probe(sess, "https://login.live.com/") or set()
                if live and "ESTSAUTHPERSISTENT" not in live:
                    logger.info("     💡 没看到 ESTSAUTHPERSISTENT：登录时没勾「保持登录」，"
                                "下次浏览器重建还要再登一次（建议勾上）")
    finally:
        try:
            sess.close()
        except Exception:
            pass

    # 收尾复核：用当前真实 cookie 再过一遍（用户在别处登录过 / 后面的页面顺手补齐的情况）
    plan = _site_plan_best(port, user_dir) or []
    ok_keys = {p[0] for p in plan if p[4]}
    for r in results:
        if not r["ok"] and r["key"] in ok_keys:
            r["ok"] = True
            logger.info(f"     ✅ 「{r['label']}」向导超时，但复核时会话已在（cookie 补齐）")
    all_ok = bool(plan) and all(p[4] for p in plan)
    logger.info("  🧭 " + (f"{name} 全部站点会话齐了"
                          if all_ok else
                          f"{name} 仍有站点没有会话："
                          + "、".join(p[1] for p in plan if not p[4])))
    return {"ok": all_ok, "sites": results}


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


# ── 运行时段（把「脚本猫」里的时间段配置搬到这里）──────────────────────────────
# 为什么搬过来：脚本猫里的时间段是「浏览器已经跑起来之后」才判断要不要干活，
# 空转几十分钟到几小时白占内存/CPU。放到 zy.py 启动阶段判断，
# 没进时段就压根不启动浏览器（也不拉 noVNC 桌面），到点再启动。
_RUN_WINDOW_PRESETS = {
    "morning":   ("06:00", "12:00"),
    "forenoon":  ("06:00", "12:00"),
    "afternoon": ("12:00", "18:00"),
    "evening":   ("18:00", "23:59"),
    "night":     ("23:00", "06:00"),
    "allday":    ("00:00", "24:00"),
    "all":       ("00:00", "24:00"),
    "全天":      ("00:00", "24:00"),
    "上午":      ("06:00", "12:00"),
    "下午":      ("12:00", "18:00"),
    "晚上":      ("18:00", "23:59"),
    "夜间":      ("23:00", "06:00"),
}


def _hhmm_to_min(s: str):
    """'08:30' → 510；'24:00' → 1440；非法返回 None"""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})\s*$", s or "")
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if not (0 <= h <= 24 and 0 <= mi < 60):
        return None
    if h == 24 and mi != 0:
        return None
    return h * 60 + mi


def parse_run_windows(spec: str):
    """把 RUN_WINDOW 解析成 [(start_min, end_min), ...]（跨零点时 end<start）；解析不了返回 []"""
    out = []
    for part in re.split(r"[,，;；、\s]+", (spec or "").strip()):
        if not part:
            continue
        p = part.lower()
        s = e = None
        if p in _RUN_WINDOW_PRESETS:
            a, b = _RUN_WINDOW_PRESETS[p]
            s, e = _hhmm_to_min(a), _hhmm_to_min(b)
        elif re.search(r"[-~至]", part):
            seg = re.split(r"[-~至]", part)
            if len(seg) == 2:
                s, e = _hhmm_to_min(seg[0]), _hhmm_to_min(seg[1])
        else:
            logger.warning(f"⚠️ RUN_WINDOW 里无法识别的段：{part!r}"
                           f"（支持 08:00-11:00，或 morning/afternoon/evening/night/allday）")
            continue
        if s is None or e is None:
            logger.warning(f"⚠️ RUN_WINDOW 时间段格式不对：{part!r}（应形如 08:00-11:00）")
            continue
        if s == e:
            logger.warning(f"⚠️ RUN_WINDOW 起止相同（{part!r}），按全天处理")
            s, e = 0, 1440
        out.append((s, e))
    return out


def _window_contains(now_min: int, s: int, e: int) -> bool:
    if e > s:
        return s <= now_min < e
    return now_min >= s or now_min < e        # 跨零点，如 23:00-06:00


def _fmt_dur(sec) -> str:
    sec = int(max(0, sec))
    d, rem = divmod(sec, 86400)
    h, rem = divmod(rem, 3600)
    m, s2 = divmod(rem, 60)
    if d:
        return f"{d}天{h}小时{m}分"
    if h:
        return f"{h}小时{m}分"
    if m:
        return f"{m}分{s2}秒" if s2 else f"{m}分"
    return f"{s2}秒"


def _window_label(wins) -> str:
    return "、".join(f"{s // 60:02d}:{s % 60:02d}-{e // 60:02d}:{e % 60:02d}" for s, e in wins)


def _window_bounds(now: datetime, s: int, e: int):
    """包含 now 或紧随 now 的那一段窗口 (start, end)"""
    base = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = base + timedelta(minutes=s)
    end = base + timedelta(minutes=e)
    if e <= s:                       # 跨零点
        end += timedelta(days=1)
    if end <= now:                   # 今天的已经过完 → 明天这一段
        start += timedelta(days=1)
        end += timedelta(days=1)
    return start, end


def _window_end_min():
    """RUN_WINDOW 最后一段的结束分钟（0~1440）；留空/解析不出 → None"""
    wins = parse_run_windows(RUN_WINDOW)
    if not wins:
        return None
    return max(int(e) for _, e in wins)


def _hm(mins: int) -> str:
    if mins >= 1440:
        return "24:00"
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _run_deadline(now: datetime):
    """今天的收工时刻：优先 RUN_DEADLINE，没配就用运行时段末点（09:00-23:00 → 23:00）。

    为什么默认改成「时段末点」：以前写死 18:00，而默认时段是 09:00-15:00，
    两个数字各说各话；日志里「已过运行时段 09:00-15:00，收工时刻 18:00」就是这么来的。
    现在运行时长一律由收工时间决定（BING_RUN_SECONDS 只在没有时段/收工时兜底）。
    两者都没有（RUN_WINDOW 留空且没配 RUN_DEADLINE）才返回 None = 不按时间收工。
    """
    mins = _hhmm_to_min(RUN_DEADLINE)
    if mins is None:
        if RUN_DEADLINE:
            logger.warning(f"⚠️ RUN_DEADLINE={RUN_DEADLINE!r} 格式不对（应形如 18:00），忽略")
        mins = _window_end_min()
        if mins is not None:
            logger.info(f"⏰ 未配 RUN_DEADLINE → 收工时刻取运行时段末点 {_hm(mins)}，运行时长由它决定")
    if mins is None:
        return None
    base = now.replace(hour=0, minute=0, second=0, microsecond=0)
    dl = base + timedelta(minutes=mins)
    while dl <= now:
        dl += timedelta(days=1)
    return dl


def _load_start_state() -> dict:
    try:
        with open(RUN_START_STATE, encoding="utf-8") as f:
            st = json.load(f)
        return st if isinstance(st, dict) else {}
    except Exception:
        return {}


def _save_start_state(st: dict):
    try:
        Path(RUN_START_STATE).parent.mkdir(parents=True, exist_ok=True)
        # 只留最近 7 天
        for k in sorted(st.keys())[:-7]:
            st.pop(k, None)
        with open(RUN_START_STATE, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"  ⚠️ 写入随机开机时刻失败（{RUN_START_STATE}）: {e}")


def _pick_start_at(lo: datetime, hi: datetime, account: str = "") -> datetime:
    """在 [lo, hi] 里随机挑开机时刻；同一天、同一账号摇过就沿用落盘的那个。

    account 留空 = 旧的「全账号共用一个开机时刻」，存在 rec["startAt"]（向后兼容）；
    传账号名 = 账号独立启动，存在 rec["accounts"][account]，各账号互不影响。
    落盘格式：{日期: {"startAt": 全局时刻, "accounts": {账号: 各自时刻}, "picked": ...}}
    """
    dkey = f"{lo:%Y-%m-%d}"
    st = _load_start_state()
    rec = st.get(dkey)
    if not isinstance(rec, dict):
        rec = {}
    if account:
        key_path = rec.get("accounts")
        saved = key_path.get(account) if isinstance(key_path, dict) else None
    else:
        saved = rec.get("startAt")
    if saved:
        try:
            t = datetime.fromisoformat(saved)
            if lo <= t <= hi:                     # 仍在今天的可用区间内
                who = f"账号 {account} " if account else ""
                logger.info(f"⏰ 沿用今天已摇出的{who}开机时刻 {t:%H:%M}（面板重启不会重新摇号）")
                return t
        except Exception:
            pass
    span = max(0, int((hi - lo).total_seconds()))
    t = lo + timedelta(seconds=random.randint(0, span))
    if account:
        accounts_map = dict(rec.get("accounts") or {})
        accounts_map[account] = t.isoformat(timespec="seconds")
        rec["accounts"] = accounts_map
    else:
        rec["startAt"] = t.isoformat(timespec="seconds")
    rec["picked"] = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    st[dkey] = rec
    _save_start_state(st)
    return t


def _plan_stagger_starts(raw: dict, order, lo: datetime, hi: datetime, gap_sec: int):
    """把各账号摇出来的开机时刻整理成「相邻间隔 ≥ gap_sec」的时刻表。

    为什么必须拉开间隔：启动流程是**串行**的（等本账号时刻 → 启浏览器 → 部署脚本猫
    → 查登录），一台账号从开机到处理完实测 40~70 秒（登录检查超时 90 秒）。两台账号
    的时刻若落在这段时间里，后一台只能等前一台整条流水线跑完才启动 —— 它的计划时刻
    等于作废。1.2.30 实测就是：dehongliu 12:27、long 12:31，long 排在配置第一位，
    主线程从 11:43 一直等到 12:31，dehongliu 的 12:27 被整段跳过，实际 12:31:40 才起。

    所以：摇号之后按时间升序排好，逐个保证「不早于前一个 + gap_sec」；整段超出 hi 时
    整体往前挪（不早于 lo），保证每台都还有自己的时刻可用。

    raw: {账号名: 摇出的时刻}；order: 按 raw 升序排好的账号 dict 列表。
    返回 (acct_starts, gap_used, pushed, tight)：
      acct_starts  name -> datetime（已拉开间隔）
      gap_used     实际采用的间隔秒数（窗口装不下时会自动压小）
      pushed       [(name, 原时刻, 新时刻)]，供日志标出被调整过的账号
      tight        True = 窗口太窄，间隔已被压到理论极限，仍可能挤在一起
    """
    names = [a["name"] for a in order]
    n = len(names)
    if n < 2 or gap_sec <= 0:
        return {a["name"]: raw[a["name"]] for a in order}, 0, [], False

    span = max(0.0, (hi - lo).total_seconds())
    gap_used = float(gap_sec)
    tight = False
    if span and gap_used * (n - 1) > span:
        gap_used = span / (n - 1)     # 窗口装不下：压到能装下的最大间隔
        tight = True

    out = {}
    prev = None
    for nm in names:
        t = raw[nm]
        if prev is not None and (t - prev).total_seconds() < gap_used:
            t = prev + timedelta(seconds=gap_used)
        out[nm] = t
        prev = t

    # 整段被推得超过 hi：整体往前挪，但不早于 lo（保留每台账号的时刻）
    overflow = (out[names[-1]] - hi).total_seconds()
    if overflow > 0:
        shift = min(overflow, max(0.0, (out[names[0]] - lo).total_seconds()))
        if shift > 0:
            out = {k: v - timedelta(seconds=shift) for k, v in out.items()}
        if shift < overflow:
            tight = True              # 挪不动了：最后几台会挤在 hi 附近

    pushed = [(nm, raw[nm], out[nm]) for nm in names if out[nm] != raw[nm]]
    return out, gap_used, pushed, tight


def _wait_until_dt(target: datetime, label: str = ""):
    """阻塞等到 target 时刻；分段睡以便面板 SIGTERM 能及时中断，等待期间打心跳。

    账号独立启动时用它把每个账号「卡」到自己的开机时刻再启动浏览器。
    """
    last_log = 0.0
    while True:
        remain = (target - datetime.now()).total_seconds()
        if remain <= 0:
            return
        now_ts = time.time()
        if now_ts - last_log >= RUN_WAIT_LOG_SECONDS:
            logger.info(f"  ⏳ {label} 计划 {target:%H:%M} 启动，还有 {_fmt_dur(remain)}")
            last_log = now_ts
        time.sleep(min(remain, 30))


def wait_for_run_window(run_seconds: int = 0):
    """确认「可以开机」，返回计划 dict；不该跑时返回 None。

    两层随机的分工（面板 + 脚本猫）：
      ① 朱雀面板每天 9:00 只拉起本脚本一次（Cron `0 0 9 * * *`），开机时刻由这里在
         RUN_WINDOW（09:00-15:00）内随机挑，到点才启动浏览器；等待期间只占一个空闲进程。
         RUN_START_RANDOM=0 时进程一起来就开浏览器（不随机）。
      ② 计划文件写出去后，脚本猫在 [开机时刻, RUN_DEADLINE] 之间再随机决定执行时刻。

    时段语义（RUN_WINDOW_MISSED）：
      auto（默认）只要「现在 → 收工」还够最短运行时长（RUN_MIN_SECONDS）就启动——
                  窗口内照常在窗口内摇号；窗口已过/未开窗也直接跑，绝不跨天死等
      wait        不在窗口内就等到下一段（含跨天），旧行为
      skip        不在窗口内就直接结束

    返回 {"window": 标签, "start_at": datetime, "deadline": datetime|None}
    RUN_WINDOW 留空 = 不限制，立刻开始（等价于原来的行为）。"""
    now = datetime.now()
    deadline = _run_deadline(now)
    min_secs = max(0, RUN_MIN_SECONDS)

    def _finish(start_at: datetime, label: str, extended: bool = False, bounds=None):
        """统一收尾：等到开机时刻；再保证「开机 → 收工」不少于最短运行时长。

        bounds=(lo, hi) 是账号独立启动时要用的摇号区间，回带给主流程。

        这一步是「任务启动后能跑完」的关键：不管因为什么原因（面板起晚了、
        手动重启、摇号摇到窗口末尾）导致开机时刻很晚，都不会出现
        「浏览器刚起来就到收工、脚本猫还没跑就关掉」。
        """
        log_gap = RUN_WAIT_LOG_SECONDS
        last_log = 0.0        # 0 = 立刻打第一条，让面板上马上能看到「在等、等多久」
        # 等待本来就很短（≤10 分钟）时不必再补「就开机」那条，首条心跳已经说清楚了
        near_logged = (start_at - datetime.now()).total_seconds() <= 600
        while True:
            remain = (start_at - datetime.now()).total_seconds()
            if remain <= 0:
                break
            now_ts = time.time()
            if now_ts - last_log >= log_gap:
                logger.info(f"  ⏳ 距开机时刻还有 {_fmt_dur(remain)}"
                            f"（{start_at:%H:%M} 开机，浏览器未启动）")
                last_log = now_ts
            elif not near_logged and remain <= 600:
                # 快到点了单独提示一条，避免「最后一次心跳是一小时前」看着像卡死
                near_logged = True
                logger.info(f"  ⏳ 还有 {_fmt_dur(remain)} 就开机（{start_at:%H:%M}）")
            time.sleep(min(remain, 30))     # 分段睡，面板发 SIGTERM 能及时响应
        dl = deadline
        if dl and min_secs:
            left = (dl - datetime.now()).total_seconds()
            if left < min_secs and not extended:
                # 收工时间是硬的：到点就关浏览器，绝不为「凑够最短时长」往后拖。
                # 能走到这里说明开机被拖晚了（面板起晚 / 中途重启 / 窗口特别窄），
                # 那就跑多少算多少，剩下的明天继续 —— 但收工线不动。
                # （extended=True 表示上面已经顺延过了，这里再喊「不做顺延」就是自相矛盾）
                logger.warning(f"⏰ 距收工 {deadline:%H:%M} 只剩 {_fmt_dur(left)}，"
                               f"不足期望的 {_fmt_dur(min_secs)}；按「{deadline:%H:%M} 准点收工」"
                               f"不做顺延，能跑多少算多少")
        # bounds=(lo, hi) 回带给主流程：账号独立启动时要用同一段区间给每个账号分别摇号。
        return {"window": label, "start_at": start_at, "deadline": dl, "bounds": bounds}

    wins = parse_run_windows(RUN_WINDOW)
    if not wins:
        if RUN_WINDOW:
            logger.warning(f"⚠️ RUN_WINDOW={RUN_WINDOW!r} 解析不出有效时段，按「不限制」处理")
        return _finish(now, "")

    label = _window_label(wins)
    now_min = now.hour * 60 + now.minute
    missed = (RUN_WINDOW_MISSED or "auto").lower()

    # ① 当前就在某个窗口段里 → 用这一段（不开随机时立刻开机）
    cur = None
    for s, e in wins:
        if _window_contains(now_min, s, e):
            cur = _window_bounds(now, s, e)
            break

    if cur is None:
        # ② 不在窗口内：先看「今天还有没有没开始的窗口」
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        later_today = []
        for s, e in wins:
            start_today = today + timedelta(minutes=s)
            if start_today > now:
                end_today = today + timedelta(minutes=e)
                if e <= s:
                    end_today += timedelta(days=1)
                later_today.append((start_today, end_today))

        if missed in ("skip", "exit", "none", "no", "0"):
            logger.warning(f"⏰ 当前 {now:%H:%M} 不在运行时段 {label} 内，"
                           f"RUN_WINDOW_MISSED=skip → 本次不启动浏览器，直接结束")
            return None

        if missed in ("auto", "smart") and not later_today:
            # 今天的窗口过完了：关键是「还能不能跑完」——够最短运行时长就立刻开工。
            # ⚠️ _run_deadline() 在今天收工点已过时，会把 deadline 顶到「次日」同一时刻
            # （如 18:41 启动时 deadline=次日18:00）。此时 left 会算出 ~23 小时的假象，
            # 绕过下面的「偏晚顺延」判断，把运行时长写成到次日收工（浏览器一开 23 小时）。
            # 「跨天 deadline」等价于「今天收工点已过」，强制按偏晚启动走顺延一整轮。
            deadline_rolled = bool(deadline and deadline.date() > now.date())
            left = (deadline - now).total_seconds() if deadline else 0
            if deadline_rolled:
                left = 0
            extended = False
            if min_secs and left < min_secs:
                # 启动偏晚，距原收工不足一整轮。默认（RUN_LATE_EXTEND=1）不再放弃启动，
                # 而是把收工时刻从「现在」顺延一整轮：脚本猫按计划文件的 runUntil
                # 铺排执行点，这样它有足够时间把今天该跑的跑完；全部账号完成后会提前
                # 结束，不必真等满顺延时长。只有显式设 0 才恢复「来不及就不启动」。
                if RUN_LATE_EXTEND:
                    # 顺延一整轮，再多留 2 分钟收尾余量：既避开 _finish() 里
                    # 「距收工不足最短时长」的误报，也给脚本猫末轮搜索留出收尾时间。
                    # ⚠ 但绝不跨过 0 点（用户要求 2026-11-22）：任务只能排到今天之内。
                    # 以前 20:58 启动会顺延到次日 00:00，脚本那边虽然按 23:59 截止，
                    # 浏览器却白开到 0 点后，计划里的 runUntil 也是跨天日期。
                    old_deadline = deadline
                    deadline = now + timedelta(seconds=min_secs + 120)
                    day_end = now.replace(hour=23, minute=59, second=0, microsecond=0)
                    capped = deadline > day_end
                    if capped:
                        deadline = day_end
                    # 截断后连 10 分钟都不到：跑也跑不出结果，不如不启动
                    if (deadline - now).total_seconds() < 600:
                        logger.warning(f"⏰ 当前 {now:%H:%M} 距 0 点不足 10 分钟"
                                       f"（收工上限 {day_end:%H:%M}）→ 今天来不及跑，"
                                       f"本次不启动浏览器")
                        return None
                    extended = True
                    tail = f"，但今天最多到 {deadline:%H:%M}、不跨 0 点" if capped else ""
                    if deadline_rolled:
                        logger.warning(f"⏰ 当前 {now:%H:%M} 启动偏晚，今天收工点 {old_deadline:%H:%M} 已过，"
                                       f"不足一轮最短运行时长 {_fmt_dur(min_secs)}。"
                                       f"按「跑完再结束」处理：收工顺延到 {deadline:%H:%M}"
                                       f"（现在起算一整轮{tail}），立即启动浏览器")
                    else:
                        logger.warning(f"⏰ 当前 {now:%H:%M} 启动偏晚，距原收工只剩 {_fmt_dur(left)}，"
                                       f"不足一轮最短运行时长 {_fmt_dur(min_secs)}。"
                                       f"按「跑完再结束」处理：收工顺延到 {deadline:%H:%M}"
                                       f"（现在起算一整轮{tail}），立即启动浏览器")
                    # 顺延完也救不回来时把话说明白：脚本一轮的硬上限是
                    # 30 分钟预算 + 20 分钟收尾 = 50 分钟，剩余时间不够就必被掐断
                    # （2026-11-23 23:33 启动那次只剩 25 分钟，实测就是空转）。
                    left_after = (deadline - now).total_seconds() if deadline else 0
                    if left_after and left_after < SCRIPT_ROUND_MIN_SECONDS:
                        logger.warning(f"⏰ 实际可用仅 {_fmt_dur(left_after)}，不足脚本一轮的硬上限 "
                                       f"{_fmt_dur(SCRIPT_ROUND_MIN_SECONDS)}（30 分钟预算 + 20 分钟收尾）："
                                       f"即使开跑也大概率跑不完。想稳定跑完请把面板 Cron 调到白天，"
                                       f"或把收工时间往后延")
                else:
                    logger.warning(f"⏰ 当前 {now:%H:%M} 不在运行时段 {label} 内，且距收工 "
                                   f"{deadline:%H:%M} 只剩 {_fmt_dur(left)}"
                                   f"（< 最短运行时长 {_fmt_dur(min_secs)}）→ 今天来不及跑完，"
                                   f"本次不启动浏览器（RUN_LATE_EXTEND=0）")
                    return None
            if deadline:
                logger.info(f"⏰ 当前 {now:%H:%M} 已过运行时段 {label}，收工时刻 {deadline:%H:%M} "
                            f"→ 立即启动浏览器，把今天该跑的跑完")
            else:
                logger.info(f"⏰ 当前 {now:%H:%M} 不在运行时段 {label} 内，未配收工时间"
                            f"→ 立即启动浏览器")
            return _finish(now, label, extended=extended)

        pool = later_today if (missed in ("auto", "smart") and later_today) \
            else [_window_bounds(now, s, e) for s, e in wins]
        cur = min(pool, key=lambda b: b[0])
    win_start, win_end = cur

    # 开机时刻的可用区间：窗口内，给任务留至少 10 分钟，且必须给「开机 → 收工」
    # 留够最短运行时长（否则摇到窗口末尾就等于自己砍掉运行时间）。
    lo = max(win_start, now)
    hi = win_end - timedelta(minutes=10)
    if deadline and min_secs:
        hi = min(hi, deadline - timedelta(seconds=min_secs))
    if deadline and hi > deadline:
        hi = deadline
    # 账号独立启动的门控：按「面板拉起本脚本的时刻」(now) 判断，而不是摇出的开机时刻。
    #   拉起 < ACCOUNT_STAGGER_BEFORE_HHMM（默认 14:00）→ 账号独立启动；
    #   拉起 ≥ 该点 → 回退为全账号共用一个开机时刻、一起启动。
    stagger_cut = _hhmm_to_min(ACCOUNT_STAGGER_BEFORE_HHMM)
    now_min_local = now.hour * 60 + now.minute
    stagger_allowed = (ACCOUNT_STAGGER_START and hi > lo and
                       (stagger_cut is None or now_min_local < stagger_cut))
    if stagger_allowed:
        # 账号独立启动：这里不摇全局开机时刻，把 [lo, hi] 区间回带给主流程，
        # 由主流程给每个账号「一把摇好」各自的开机时刻、到点单独启动该账号的浏览器。
        # lo 已经保证「现在/窗口起点」，最晚账号也不会晚于 hi（已扣掉最短运行时长）。
        spread_hi = (min(hi, lo + timedelta(minutes=ACCOUNT_STAGGER_SPREAD_MIN))
                     if ACCOUNT_STAGGER_SPREAD_MIN > 0 else hi)
        when = "全天启用账号独立启动" if stagger_cut is None \
            else f"拉起 {now:%H:%M} 早于 {ACCOUNT_STAGGER_BEFORE_HHMM}"
        logger.info(f"⏰ 运行时段 {label}，{when} → 账号独立启动：各账号开机时刻一把摇好，"
                    f"集中在 {lo:%H:%M}~{spread_hi:%H:%M} 内分别随机（到点各启各的浏览器）")
        return _finish(lo, label, bounds=(lo, hi))
    if ACCOUNT_STAGGER_START and hi > lo and stagger_cut is not None \
            and now_min_local >= stagger_cut:
        logger.info(f"⏰ 运行时段 {label}，拉起 {now:%H:%M} 已到/晚于 {ACCOUNT_STAGGER_BEFORE_HHMM}"
                    f" → 各账号一起启动（任务顺序仍由脚本 🎲 随机，本脚本不干预）")
    if not RUN_START_RANDOM or hi <= lo:
        start_at = lo
        if start_at > now:
            logger.info(f"⏰ 未到运行时段 {label}，等 {start_at:%m-%d %H:%M} 再启动浏览器")
        else:
            logger.info(f"⏰ 当前 {now:%H:%M} 在运行时段 {label} 内，立即启动浏览器")
    else:
        start_at = _pick_start_at(lo, hi)
        if start_at > now:
            # 实际可用时长按「这次摇到的开机时刻 → 收工」算并打印出来，
            # 避免把「最短保证」误读成「今天只有这么久」。
            real_left = int((deadline - start_at).total_seconds()) if deadline else 0
            logger.info(f"⏰ 运行时段 {label}，随机开机时刻 {start_at:%m-%d %H:%M}"
                        f"（可选区间 {lo:%H:%M}~{hi:%H:%M}；"
                        + (f"本次实际可用 {_fmt_dur(real_left)}，最短保证 {_fmt_dur(min_secs)}"
                           if real_left > 0 else f"已给任务留出 {_fmt_dur(min_secs)} 运行时长")
                        + "），浏览器暂不启动")
        else:
            logger.info(f"⏰ 运行时段 {label}，今日已摇出的开机时刻 {start_at:%H:%M} 已过，立即启动浏览器")
    return _finish(start_at, label)


def _clamp_run_seconds(run_seconds: int, plan: dict) -> int:
    """运行时长：配了 RUN_DEADLINE 就以「到收工时间」为准；返回 -1 表示已过收工时间"""
    dl = plan.get("deadline")
    if not dl:
        if run_seconds <= 0:
            logger.info("⏰ 未配收工时刻（RUN_WINDOW 留空且没配 RUN_DEADLINE）"
                        "→ 常驻模式：全部账号报完成才结束，不按时间收工")
        return run_seconds
    left = int((dl - datetime.now()).total_seconds())
    if left <= 0:
        logger.warning(f"⏰ 已过收工时间 {dl:%H:%M}，本次不启动浏览器")
        return -1
    if run_seconds != left:
        tail = f"（原 BING_RUN_SECONDS={run_seconds}）" if run_seconds > 0 else ""
        logger.info(f"⏰ 运行时长由收工时间 {dl:%H:%M} 决定：{_fmt_dur(left)}{tail}")
    return left


def _websockify_web_dirs():
    """找出 websockify 实际以 --web 提供的目录。

    计划文件只有落在 websockify 的 web 根下，脚本猫才能经 8080 读到。
    镜像里默认 --web=/usr/share/novnc，但换过启动方式/换过镜像时可能不同，
    所以这里从进程参数里读，读到就多写一份，避免「文件写了但读不到」。"""
    dirs = []
    try:
        out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True,
                             timeout=5).stdout
    except Exception:
        return dirs
    for line in out.splitlines():
        if "websockify" not in line:
            continue
        for m in re.finditer(r"--web(?:=|\s+)(\S+)", line):
            d = m.group(1).strip().strip("'\"")
            if d and os.path.isdir(d) and d not in dirs:
                dirs.append(d)
    return dirs


def _probe_plan(port: int, timeout: float = 2.0) -> bool:
    """某个端口上能不能读到今日计划（内容里得有 startAt）"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/zy-run-plan.json",
                                    timeout=timeout) as r:
            return '"startAt"' in r.read(500).decode("utf-8", "replace")
    except Exception:
        return False


def ensure_plan_http(text: str) -> int:
    """保证「脚本猫能经 127.0.0.1 读到计划」，返回可用端口（0=全都不可用）。

    为什么必须自己起服务：脚本猫没有读文件的权限，只能走 HTTP。而计划文件
    平时是靠 noVNC 的 websockify（--web=/usr/share/novnc）提供的 ——
    **无头模式（HEADLESS_MODE != gui）根本不启动桌面，8080 上没有 websockify，
    文件写得再对也读不到**，脚本猫于是整天回退成「全天唤醒分布」，
    执行点撒在已经过去的时刻上（实测就是这么丢掉大半天任务的）。

    所以这里挂一个只读迷你接口：只回 /zy-run-plan.json 和 /zy-ports.json，
    其它路径一律 404，不暴露目录。接口固定在独立端口（默认 47831），与 GUI 的
    noVNC 端口（8080）彻底隔离 —— 既不会抢 websockify 的页面端口（GUI 打不开的
    老根因），也不依赖桌面是否启动。独立端口全不可用时才回退复用 websockify
    静态目录（GUI 模式）那份。"""
    global _PLAN_HTTP_TEXT, _PLAN_HTTP_PORT, _PLAN_HTTP_SERVER
    _PLAN_HTTP_TEXT = text

    # 已有自建接口在独立端口跑着 → 复用（内容由 _PLAN_HTTP_TEXT 每次刷新）
    if _PLAN_HTTP_PORT and _PLAN_HTTP_PORT != _novnc_port() and _probe_plan(_PLAN_HTTP_PORT):
        return _PLAN_HTTP_PORT

    # 在独立端口列表里起自建接口，显式跳过 noVNC 端口，绝不和 websockify 抢
    novnc_port = _novnc_port()
    for port in PLAN_HTTP_PORTS:
        if port == novnc_port:
            continue
        try:
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), _PlanHandler)
        except OSError:
            continue                      # 端口被占，试下一个
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever,
                         name=f"plan-http-{port}", daemon=True).start()
        _PLAN_HTTP_PORT = port
        _PLAN_HTTP_SERVER = srv   # 保存引用（让位逻辑兜底用；正常独立端口不会触发）
        logger.info(f"🌐 已自建计划读取接口：http://127.0.0.1:{port}/zy-run-plan.json"
                    f"（独立端口，不与 GUI 的 {novnc_port} 冲突，脚本猫从这里取计划）")
        return port
    # 兜底：独立端口全失败时，若 websockify 已在 noVNC 端口提供计划就复用它
    if _probe_plan(novnc_port):
        _PLAN_HTTP_PORT = novnc_port
        return novnc_port
    logger.warning(f"⚠️ 计划接口启动失败：独立端口 {PLAN_HTTP_PORTS} 全被占用，"
                   f"且 noVNC 端口 {novnc_port} 也读不到计划 → 脚本猫会回退成全天唤醒分布")
    return 0


def _verify_plan_http(port: int = 0):
    """写完计划后自检「脚本猫到底能不能读到」，把结论写进日志。

    以前的形态：文件写成功、日志一切正常，但无头模式下没有任何进程提供它，
    脚本猫整天读不到 → 回退成全天唤醒分布 → 执行点撒在已经过去的时刻上。
    这种失败必须当场喊出来，不能等用户去看日志猜。

    2026-11-22 又补一条：只验「能读到 JSON」不够。端口上可能是**上一轮残留的实例**
    在应答（bind 失败换端口时，脚本仍优先访问 47831），读到的计划内容不是这次写的 ——
    自检却照样打勾，脚本那边按旧开机时刻排程。所以要比对内容里的 startAt。"""
    port = port or _PLAN_HTTP_PORT or _novnc_port()
    url = f"http://127.0.0.1:{port}/zy-run-plan.json"
    got = ""
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            got = r.read(2000).decode("utf-8", "replace")
    except Exception:
        got = ""
    if not got:
        logger.warning(f"⚠️ 计划自检失败：{url} 读不到")
        tried = "、".join(f"{p}" for p in PLAN_HTTP_PORTS)
        logger.warning(f"   → 已尝试端口 {tried}，脚本猫会退回「全天唤醒分布」，"
                       f"执行点可能撒在已过去的时刻")
        return False
    want = ""
    try:
        want = str((json.loads(_PLAN_HTTP_TEXT or "{}") or {}).get("startAt") or "")
    except Exception:
        want = ""
    try:
        actual = str((json.loads(got) or {}).get("startAt") or "")
    except Exception:
        actual = ""
    if want and actual and actual != want:
        logger.warning(f"⚠️ 计划自检内容不符：{url} 返回的开机时刻是 {actual}，"
                       f"本次写入的是 {want} —— 端口上可能是上一轮残留的实例在应答，"
                       f"脚本猫会按旧计划排程")
        return False
    logger.info(f"✅ 计划自检通过：脚本猫可从 {url} 读取")
    return True


def _write_plan_text(text: str) -> list:
    """把计划体写到所有出口（/app/data、noVNC 静态目录、websockify 目录）"""
    dests = list(RUN_PLAN_FILES)
    for d in _websockify_web_dirs():
        p = os.path.join(d, "zy-run-plan.json")
        if p not in dests:
            dests.append(p)
    ok = []
    for p in dests:
        try:
            Path(p).parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            ok.append(p)
        except Exception as e:
            logger.warning(f"  ⚠️ 计划文件写入失败 {p}: {e}")
    return ok


def write_run_plan(plan: dict, run_seconds: int):
    """写出本次计划，供「脚本猫」在 [开机时刻, 收工时刻] 之间二次随机执行。

    计划里不再有「暂缓开跑」（hold）字段：v1.0.0 起脚本按自己的 @crontab 唤醒、
    不读计划，写了也没人看。校准与开跑的先后全靠 `_wait_rounds_idle` 看轮次空窗，
    等不到就照做（任务幂等，最坏掐断一轮，下个 cron 自己重来）。
    """
    dl = plan.get("deadline")
    # 收工时刻同时写进端口表（浏览器一开就发），脚本据此接管运行时段 ——
    # 否则它只认面板 Config.winTime，顺延到 23:59 的那些轮全被它自己拦掉。
    global _RUN_UNTIL_MS, _PORT_MAP_TEXT
    _RUN_UNTIL_MS = int(dl.timestamp() * 1000) if dl else 0
    if _PORT_MAP:
        with _PORT_MAP_LOCK:
            _PORT_MAP_TEXT = json.dumps({"ts": int(time.time() * 1000),
                                         "runUntil": _RUN_UNTIL_MS,
                                         "tasks": TASK_SWITCHES,
                                         "accounts": _PORT_MAP}, ensure_ascii=False)
    data = {
        "date": f"{datetime.now():%Y-%m-%d}",
        "window": plan.get("window") or "",
        "startAt": plan["start_at"].isoformat(timespec="seconds"),
        "runUntil": dl.isoformat(timespec="seconds") if dl else None,
        "runSeconds": run_seconds,
        "tasks": TASK_SWITCHES,
        "ts": int(time.time() * 1000),
    }
    text = json.dumps(data, ensure_ascii=False, indent=2)
    ok = _write_plan_text(text)
    logger.info(f"📋 任务计划：开机 {plan['start_at']:%H:%M}"
                + (f"，收工 {dl:%H:%M}" if dl else "")
                + f"；已写入 {len(ok)} 处（{('、'.join(ok)) or '无'}）"
                + (f"；🕘 已同步给脚本（端口表 runUntil={dl:%H:%M}，脚本不再看面板 winTime）" if dl else ""))
    # 关键一步：自己挂独立端口的只读接口（不占 GUI 的 8080），脚本猫从这里读
    port = ensure_plan_http(text)
    _verify_plan_http(port)


# ==============================
# 🧪 账号初始化模式（BING_INIT_ACCOUNTS）
#    新机 / 新账号第一次上线用：只把「浏览器 + 脚本猫扩展 + 签到脚本 + Cookie 授权 +
#    微软账号登录」这一套准备好，**不写任务计划、不生成搜索词、不跑签到**。
#    处理完浏览器保持运行，方便接着去 noVNC 里核对；任务到此结束。
#      BING_INIT_ACCOUNTS=all                 全部账号
#      BING_INIT_ACCOUNTS=long                只处理 long
#      BING_INIT_ACCOUNTS=long,dehongliu      指定几个（目录名或邮箱都行，逗号/空格分隔）
#    不设这个变量 = 原来的正常签到流程，行为完全不变。
# ==============================
INIT_LOGIN_WAIT_DEFAULT = 1800   # 等手动登录的默认上限（秒）；DESKTOP_LOGIN_WAIT>0 时以它为准
# 保留分支要挂住多久（分钟）：0 = 一直挂着，直到面板停任务或浏览器自己没了。
INIT_KEEPALIVE_MIN = float(str(get_env("BING_INIT_KEEPALIVE_MIN", "0") or "0").strip() or "0")


def _init_keepalive(items, keep_sec, poll=30):
    """把进程挂住，让「浏览器保持运行」这句话成立（12-12 实测：这句话是假的）。

    为什么必须挂住：chromium / labwc / wayvnc / websockify 都是本进程的子进程。main() 一返回、
    python 一退出，面板（以及容器的进程组回收）就把整组子进程收走 —— 日志刚打完
    「浏览器保持运行」，下一秒 noVNC 就是黑屏。只把入口 finally 的清理跳过不够，
    「不主动关」和「活着」是两件事。
    退出条件：① 所有受管浏览器都没了（用户自己关了 / 崩了）；② keep_sec>0 且到点；
              ③ 面板停任务（SIGTERM 已被转成 KeyboardInterrupt，这里让它直接出去）。
    返回仍在运行的账号名列表。"""
    names = [it["name"] for it in items if it.get("pid")]
    if not names:
        return []
    deadline = time.time() + keep_sec if keep_sec > 0 else None
    nxt_beat = time.time() + 600
    try:
        while True:
            alive = [n for n in names
                     if any(it.get("name") == n and get_running_pid(it["user_dir"]) for it in items)]
            if not alive:
                logger.info("  ⚠️ 浏览器已经都不在了（被关掉或崩溃），初始化模式退出")
                return []
            now = time.time()
            if deadline and now >= deadline:
                logger.info(f"  ⏰ BING_INIT_KEEPALIVE_MIN={_fmt_dur(keep_sec)} 到点，初始化模式退出"
                            "（浏览器是否还在取决于容器/面板，不是这里关的）")
                return alive
            if now >= nxt_beat:
                nxt_beat = now + 600
                logger.info(f"  💤 初始化模式常驻中：浏览器 {'、'.join(alive)} 在线，桌面在线；"
                            "在面板点停止即收工")
            time.sleep(max(1, min(poll, deadline - now if deadline else poll)))
    except KeyboardInterrupt:
        logger.info("  🛑 面板要求停止：初始化模式退出（浏览器与桌面由面板/容器回收）")
        return names


def _parse_init_accounts():
    """读 BING_INIT_ACCOUNTS。返回 None=不启用该模式；否则返回选中的账号字符串列表。"""
    raw = str(get_env("BING_INIT_ACCOUNTS", "") or "").strip()
    if not raw:
        return None
    return [p for p in re.split(r"[,，;；\s]+", raw) if p] or ["all"]


def run_account_init(sel, accounts) -> int:
    """账号初始化：按名单拉起浏览器 → 扩展/脚本/授权 → 登录检查（未登录就停下来等人）。

    与正常任务的区别只有三点：
      1. 只处理名单里的账号，其余账号连浏览器都不起；
      2. 不写 /app/data/zy-run-plan.json、不生成搜索词、不进「等待脚本猫跑完」的循环；
      3. 结束时**不关浏览器、不停桌面**（方便人接着去 noVNC 核对）。
    """
    logger.info("=" * 64)
    logger.info("🧪 账号初始化模式（BING_INIT_ACCOUNTS）：只做准备，不跑签到")
    logger.info(f"   名单 = {', '.join(sel)}")
    logger.info("   收尾 = " + ("全部站点过完后关闭浏览器 + 拆桌面（BING_INIT_CLOSE=1，默认）"
                              if INIT_CLOSE_BROWSER else
                              "浏览器一直保持运行（BING_INIT_CLOSE=0）"))

    # 收尾兜底清理（入口 finally 里关全部浏览器 + 拆桌面）必须让开，
    # 否则「保持运行」活不过 main() 返回的那一刻。
    global _INIT_MODE_ACTIVE
    _INIT_MODE_ACTIVE = True

    want = [s.strip().lower() for s in sel if str(s).strip()]
    pick_all = any(s in ("all", "*", "1", "true", "yes") for s in want)

    def _hit(acc, key):
        return acc["name"].lower() == key or (acc.get("email") or "").lower() == key

    if pick_all:
        picked = list(enumerate(accounts))
    else:
        picked = []
        for i, acc in enumerate(accounts):
            if any(_hit(acc, s) for s in want):
                picked.append((i, acc))
        miss = [s for s in want if not any(_hit(acc, s) for acc in accounts)]
        if miss:
            avail = "、".join(f"{a['name']}（{a.get('email', '')}）" for a in accounts)
            logger.error(f"❌ BING_INIT_ACCOUNTS 里有不存在的账号：{', '.join(miss)}")
            logger.error(f"   当前配置的账号：{avail}")
            return 2
    if not picked:
        logger.error("❌ BING_INIT_ACCOUNTS 没匹配到任何账号")
        return 2
    if not CDP_BASE_PORT:
        logger.error("❌ CDP_BASE_PORT=0：初始化模式必须走 CDP，无法继续")
        return 2

    logger.info(f"👥 本次只处理 {len(picked)}/{len(accounts)} 个账号："
                + "、".join(a["name"] for _, a in picked))

    # 端口一律按账号在 BING_ACCOUNTS 里的**原始下标**算，不能按筛选后的下标重排
    items = []
    for i, acc in picked:
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        Path(user_dir).mkdir(parents=True, exist_ok=True)
        items.append({"acc": acc, "name": name, "user_dir": user_dir,
                      "port": CDP_BASE_PORT + i, "pid": None, "deploy": False, "login": None})

    # ① 并发拉起浏览器（无头；要人工登录时下面再换 GUI）
    def _launch(it):
        try:
            pid = get_running_pid(it["user_dir"])
            if pid:
                it["pid"] = pid
                it["kept"] = True
                return
            it["pid"] = launch_chrome(it["user_dir"], it["port"], headless=True).pid
        except Exception as e:
            it["error"] = str(e)

    logger.info(f"🚀 拉起 {len(items)} 个账号的浏览器（并发）...")
    ths = [threading.Thread(target=_launch, args=(it,), daemon=True) for it in items]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    for it in items:
        if not it["pid"]:
            logger.error(f"  ❌ {it['name']} 浏览器启动失败：{it.get('error') or '未知原因'}")
            continue
        wait_browser_ready(it["user_dir"], it["port"])
        logger.info(f"  ✅ {it['name']} 浏览器就绪（PID={it['pid']}，CDP {it['port']}"
                    f"{'，沿用已在运行的' if it.get('kept') else ''}）")

    # ② 逐账号：扩展 + 脚本（装/更新/启用/静默更新）+ Cookie 授权 + 登录检查
    for it in items:
        if not it["pid"]:
            continue
        name, user_dir, port, email = it["name"], it["user_dir"], it["port"], it["acc"].get("email") or ""
        try:
            it["deploy"] = _ensure_script_deploy(name, user_dir, port)
        except Exception as e:
            logger.warning(f"  ⚠️ {name} 脚本猫部署异常：{e}")
        if it["deploy"]:
            try:
                _ensure_script_latest(name, port, user_dir)
            except Exception as e:
                logger.warning(f"  ⚠️ {name} 脚本版本校准异常：{e}")
        try:
            _prepublish_port_map([it["acc"]], quiet=True, ports={name: port})
        except Exception as e:
            logger.warning(f"  ⚠️ {name} 端口表发布失败：{e}")
        logger.info(f"🔐 检查账号 {name} ({email}) 的登录状态...")
        res = check_login(port, email, user_dir=user_dir)
        it["login"] = res
        if res.get("ok") and res.get("matched") is not False:
            logger.info(f"  ✅ {res.get('reason')}")
        else:
            logger.warning(f"  ⚠️ {res.get('reason')}")
        # 逐站点判断：dashboard 能打开 ≠ 每个域都有会话（Edge 分钟不涨就是这么来的）
        try:
            it["sites"] = _site_plan_best(port, user_dir)
            _log_site_plan(name, it["sites"])
        except Exception as e:
            it["sites"] = None
            logger.warning(f"  ⚠️ {name} 站点判定失败：{e}")
        # ②b 静默补会话：MSA 已在、别的域缺 → 无头就能让服务端自己下发，连桌面都不必切
        miss_now = [p for p in (it.get("sites") or []) if not p[4]]
        if miss_now and HYDRATE_ENABLE and not any(p[0] == "msa" for p in miss_now):
            try:
                target = _find_page_target(port)
                if target:
                    hsess = _CdpSession(target["webSocketDebuggerUrl"])
                    try:
                        left = _hydrate_sites(hsess, name, miss_now)
                    finally:
                        hsess.close()
                    if len(left) < len(miss_now):
                        it["sites"] = _site_plan_best(port, user_dir) or it["sites"]
                        _log_site_plan(name, it["sites"], hydrated=True)
            except Exception as e:
                logger.warning(f"  ⚠️ {name} 静默补会话异常：{e}")

    # ③ 登录向导：缺哪个域就开哪个页面，一个一个来；全部过完才收尾
    pend = []
    for it in items:
        if not it["pid"]:
            continue
        miss = [p for p in (it.get("sites") or []) if not p[4]]
        login_ok = (bool((it["login"] or {}).get("ok"))
                    and (it["login"] or {}).get("matched") is not False)
        if miss or not login_ok:
            pend.append((it, miss))

    if not pend:
        logger.info("🧭 全部账号的站点会话都齐了，不打开任何登录页面")
    elif not DESKTOP_ENABLE:
        logger.warning("⚠️ DESKTOP_ENABLE=0：没有桌面可手动登录，以下账号保持现状："
                       + "、".join(it["name"] for it, _ in pend))
    else:
        logger.info(f"🖥️ {len(pend)} 个账号要登录，切到桌面（noVNC）："
                    + "、".join(f"{it['name']}（缺 {len(m)} 个页面）" for it, m in pend))
        for it, _miss in pend:
            try:
                close_browser(it["user_dir"], it["port"])
                # 说清「关的是无头实例、cookie 不丢」，否则日志看上去像「关完了」
                logger.info(f"  🔄 {it['name']} 无头实例已关，马上用同一个 profile 在桌面重开"
                            f"（cookie 在磁盘上，不会掉登录）")
            except Exception as e:
                logger.warning(f"  ⚠️ 关闭 {it['name']} 无头实例失败（继续）: {e}")
            time.sleep(1)
        if start_multi_desktop_for_login([(it["name"], it["user_dir"], it["port"]) for it, _ in pend]):
            for it, _miss in pend:
                threading.Thread(target=_gui_title_watch, args=(it["name"], it["port"]),
                                 name=f"title-{it['name']}", daemon=True).start()
            wait_sec = DESKTOP_LOGIN_WAIT if DESKTOP_LOGIN_WAIT > 0 else INIT_LOGIN_WAIT_DEFAULT
            deadline = time.time() + wait_sec
            # 每个页面等多久要按「这批实际缺的站点」报，不能一律写 LOGIN_SITE_WAIT=5分：
            # dapi 的预算是 1分30秒，写 5分就是自相矛盾（12-12：这里说 5分，下一页说 1分30秒）
            site_max = max([(LOGIN_SITE_BUDGET.get(p[0]) or (None, None))[1] or LOGIN_SITE_WAIT
                            for _it, m in pend for p in m] or [LOGIN_SITE_WAIT])
            logger.info(f"⏳ 向导总上限 {_fmt_dur(wait_sec)}（这批页面单个最多 {_fmt_dur(site_max)}）；"
                        f"账号是一个一个来的，先别管另一个窗口")
            # 串行：一次只引导一个账号，两个窗口同时等会互相抢操作
            for it, miss in pend:
                if miss:
                    # hydrate=False：无头阶段已经补过两轮并明确说「要人工」，
                    # 切到桌面再补一遍只会白等 1 分钟（12-12 实测好了 62 秒）
                    it["tour"] = run_login_tour(it, miss, deadline=deadline, hydrate=False)
                else:
                    logger.info(f"🧭 {it['name']} 没有要补的页面（站点会话都在），只复核一次登录")
                # 向导停了在最后一站（account.live.com 之类），复核要回 dashboard 才算准
                it["login"] = check_login(it["port"], it["acc"].get("email") or "",
                                          navigate=True, user_dir=it["user_dir"])
                it["sites"] = _site_plan_best(it["port"], it["user_dir"])
                if it["login"].get("ok") and it["login"].get("matched") is not False:
                    logger.info(f"  ✅ {it['name']} 登录复核：{it['login'].get('reason')}")
                else:
                    logger.warning(f"  ⚠️ {it['name']} 登录复核：{it['login'].get('reason')}")
                _log_site_plan(it["name"], it["sites"], hydrated=True)
        else:
            logger.warning("⚠️ 桌面拉起失败，无法进行登录向导；请检查 DESKTOP_ENABLE / 镜像桌面组件")

    # ④ 汇总
    logger.info("=" * 64)
    logger.info("📋 账号初始化结果：")
    all_ok = True
    for it in items:
        lg = it["login"] or {}
        logged = bool(lg.get("ok")) and lg.get("matched") is not False
        sites = it.get("sites") or []
        miss_sites = [p[1] for p in sites if not p[4]]
        site_ok = bool(sites) and not miss_sites
        ok = bool(it["pid"]) and bool(it["deploy"]) and logged and site_ok
        all_ok = all_ok and ok
        detail = (f"✅ {lg.get('current_email') or it['acc'].get('email')}" if logged
                  else f"❌ {str(lg.get('reason') or ('浏览器未启动' if not it['pid'] else '未登录'))[:60]}")
        site_txt = (f"✅ {len(sites)}/{len(sites)} 个站点" if site_ok
                    else (f"❌ 缺 {'、'.join(miss_sites)}" if miss_sites else "— 未判定"))
        logger.info(f"   {it['name']:<12} CDP {it['port']:<5}"
                    f"浏览器{'✅' if it['pid'] else '❌'}"
                    f"  扩展/脚本{'✅' if it['deploy'] else '❌'}"
                    f"  登录 {detail}")
        logger.info(f"   {'':<12} 站点 {site_txt}")
    logger.info("=" * 64)
    if INIT_CLOSE_BROWSER and all_ok:
        # 全部站点都过了才关：这时候 cookie 已经落盘，关掉再开会话还在；留着只是占资源。
        _INIT_MODE_ACTIVE = False
        logger.info("🧹 BING_INIT_CLOSE=1 且全部过了：关闭浏览器并拆除桌面...")
        for it in items:
            if not it.get("pid"):
                continue
            try:
                close_browser(it["user_dir"], it["port"])
                logger.info(f"   🛑 已关闭 {it['name']} 的浏览器（CDP {it['port']}）")
            except Exception as e:
                logger.warning(f"   ⚠️ 关闭 {it['name']} 浏览器失败（继续）: {e}")
        try:
            stop_desktop()
        except Exception as e:
            logger.warning(f"   ⚠️ 拆除桌面失败（继续）: {e}")
        logger.info("ℹ️ 浏览器已关闭（本模式不会开始签到）。")
        logger.info("ℹ️ 要正式跑任务：删掉环境变量 BING_INIT_ACCOUNTS 后重新启动任务。")
        return 0 if all_ok else 1
    if INIT_CLOSE_BROWSER:
        logger.warning("⚠️ 还有账号/站点没过，浏览器先留着（关了还得重开重登）："
                       "在 noVNC 里补完，或再跑一次初始化")
    logger.info("ℹ️ 浏览器保持运行（本模式不会开始签到）。")
    logger.info("ℹ️ 要正式跑任务：删掉环境变量 BING_INIT_ACCOUNTS 后重新启动任务。")
    # 关键：不 return，把进程挂住 —— 不挂住的话面板一看到进程结束就会回收整组子进程，
    # 上面那句「保持运行」当场变假（12-12 实际发生：日志说留着，noVNC 已经没了）。
    if any(it.get("pid") for it in items):
        span = (f"最长 {_fmt_dur(INIT_KEEPALIVE_MIN * 60)}" if INIT_KEEPALIVE_MIN > 0
                else "不设上限，直到你在面板停任务")
        logger.info(f"♾️ 本进程保持挂起（{span}）：日志不再滚动是正常的，"
                    f"浏览器和桌面都还在；补完就删掉 BING_INIT_ACCOUNTS 重跑任务")
        _init_keepalive(items, INIT_KEEPALIVE_MIN * 60)
    return 0 if all_ok else 1


def main():
    # 默认 0 = 不指定时长：正常运行时长由收工时间（RUN_DEADLINE / 时段末点）算出来。
    # 只有「RUN_WINDOW 留空 + 没配 RUN_DEADLINE」时它才会生效（0=常驻，等全部账号完成）。
    run_seconds = int(get_env("BING_RUN_SECONDS", "0"))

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

    logger.info(f"🚀 微软积分任务 zy.py v{__version__} 启动")
    logger.info("⚙️  任务配置:")
    _rs_raw = os.getenv("BING_RUN_SECONDS", "")
    logger.info(f"  BING_RUN_SECONDS = {run_seconds}"
                f"（{'面板环境变量' if _rs_raw.strip() else '默认'}）"
                + ("：由收工时间决定实际时长" if run_seconds <= 0 else ""))
    logger.info(f"  RUN_WINDOW = {RUN_WINDOW or '不限制'}"
                f"  RUN_DEADLINE = {RUN_DEADLINE or '取时段末点'}"
                f"  RUN_MIN_SECONDS = {_fmt_dur(RUN_MIN_SECONDS)}")
    logger.info(f"  CLOSE_AFTER = {CLOSE_AFTER}（历史项，已不参与判断：任务收尾一律关浏览器）")
    if _parse_init_accounts() is not None:
        logger.info(f"  BING_INIT_CLOSE = {'1（初始化完关浏览器 + 拆桌面）' if INIT_CLOSE_BROWSER else '0（初始化完保持运行）'}")
        logger.info(f"  BING_INIT_HYDRATE = {'1（其余站点无头自动补，人工最多只登 1 页）' if HYDRATE_ENABLE else '0（每个页面都要人登）'}"
                    f"  每站等 {_fmt_dur(LOGIN_HYDRATE_WAIT)} × {max(1, LOGIN_HYDRATE_ROUNDS)} 轮")
        logger.info("  BING_INIT_KEEPALIVE_MIN = "
                    + (f"{INIT_KEEPALIVE_MIN:g} 分钟（到时进程退出，浏览器随容器收走）"
                       if INIT_KEEPALIVE_MIN > 0 else "0（有站点没过时进程一直挂着，直到面板停任务）"))
    logger.info(f"  通知通道 = {NOTIFY_SOURCE}（渠道配置在朱雀面板）")
    logger.info(f"  CDP_BASE_PORT = {CDP_BASE_PORT}")
    logger.info(f"  HEADLESS_MODE = {HEADLESS_MODE}  DESKTOP_ENABLE = {DESKTOP_ENABLE}")
    if SC_IDLE_CLOSE_MIN > 0:
        logger.info(f"  SC_IDLE_CLOSE_MIN = {SC_IDLE_CLOSE_MIN} 分钟"
                    f"（连续这么久零脚本日志就关掉该账号浏览器）")
        if SC_IDLE_CLOSE_MIN <= STALL_ALERT_MIN:
            logger.warning(f"⚠️ SC_IDLE_CLOSE_MIN({SC_IDLE_CLOSE_MIN}) ≤ STALL_ALERT_MIN({STALL_ALERT_MIN})："
                           f"自动修复还没试完就会把浏览器关掉，建议设成 {STALL_ALERT_MIN * 2} 以上")
    else:
        logger.info("  SC_IDLE_CLOSE_MIN = 0（未启用零输出止损：报不出完成的账号会挂到收工）")
    if not SC_AUTO_UPDATE:
        logger.info("  脚本版本 = 不自动更新（SC_AUTO_UPDATE=0，只在 --update-script 时手动更新）")
    elif SC_DEPLOY_UPDATE:
        logger.info("  脚本版本 = 每台浏览器起来后立即对齐源站最新"
                    "（SC_DEPLOY_UPDATE=1，脚本猫就没可自己升的版本）")
    else:
        logger.info("  脚本版本 = 部署时只装扩展/授权，版本留到开跑前统一校准"
                    "（SC_DEPLOY_UPDATE=0）")
    logger.info("  脚本唤醒 = 部署完主动触发一次「立即运行」+ 每 30 分钟 @crontab"
                if SC_KICK else
                "  脚本唤醒 = 只靠 @crontab 定时唤醒（SC_KICK=0，不主动触发）")
    logger.info(f"  搜索参数请查看「脚本猫-微软积分商城签到脚本」的 UserConfig 页面配置")
    if TASK_SWITCHES:
        on = [TASK_SWITCH_KEYS[k] for k, v in TASK_SWITCHES.items() if v]
        off = [TASK_SWITCH_KEYS[k] for k, v in TASK_SWITCHES.items() if not v]
        logger.info("  任务开关（BING_TASKS）= 面板下发，随端口表发给脚本"
                    + (f"；开：{'、'.join(on)}" if on else "")
                    + (f"；关：{'、'.join(off)}" if off else ""))
    else:
        logger.info("  任务开关 = 未配置 BING_TASKS，按脚本自己存着的开关跑"
                    "（想在面板统一控制就设一个 JSON，如 "
                    "{\"sign\":true,\"search\":true,\"edge\":true}）")
    if not AI_HOTWORDS_ENABLE:
        logger.info("  每日搜索词 = 关闭（AI_HOTWORDS_ENABLE=0，脚本走自己的热搜链路）")
    elif _ai_has_key():
        src = "AI_CONFIG 整包" if AI_CONFIG_USED else "单项环境变量"
        k = _ai_first_key()
        logger.info(f"  每日搜索词 = {AI_MODEL_LABEL} · 每账号 {AI_WORDS_PER_ACCOUNT} 条"
                    f"（失败/额度不足自动退回热搜词）")
        logger.info(f"    · 配置来源：{src}   接口 {AI_BASE_URL}   temperature={AI_TEMPERATURE}"
                    f"   timeout={AI_TIMEOUT}s   key={k[:5]}…{k[-4:]}")
    else:
        logger.info("  每日搜索词 = 未配 AI_API_KEY（直接用热搜词，不调 AI）")
        if AI_CONFIG_USED:
            logger.warning("    · AI_CONFIG 已解析，但整条链上没有 api_key → 仍然不调 AI")

    # 单实例保护：若已有同脚本的任务实例在运行，直接退出，避免两个任务
    # 并发启动同一批 profile → Chromium 报「Profile error occurred」/互相抢占。
    if _is_task_running_elsewhere():
        logger.warning("⚠️ 检测到已有「微软积分任务」在运行，本实例直接退出（避免多任务抢占浏览器 profile）")
        sys.exit(0)

    # 🧩 启动第 1 步：扩展包预检 —— 进程一起来就做，顺序上在
    #    「账号列表 / 桌面 / GUI 窗口命令 / 任何浏览器」之前。
    #    直接去 GitHub（走加速站）取最新脚本猫扩展，解包到本地固定目录，
    #    并把版本结果落到本地缓存文件；浏览器起来后只读本地目录比对。
    #    放在最前面就是因为 5MB 下载才是慢的那一段：以前挤在开跑前后，
    #    实测 100 秒后才看到「需要升级」。
    _prepare_ext_bundle("进程启动", force=True)

    # 容器重启后 XDG_RUNTIME_DIR 常常不存在：labwc/wayvnc 起不来、chromium 报
    # 「XDG_RUNTIME_DIR is invalid or not set」，最终 noVNC 页面空白。先补上。
    if DESKTOP_ENABLE:
        _ensure_xdg_runtime()

    # 清理 GUI 窗口命令残留，必须赶在「桌面起来 / desktop.sh autostart」之前：
    # 上一轮留下的 .sh 带着已经失效的 WAYLAND_DISPLAY/XDG_RUNTIME_DIR，被
    # autostart 执行会直接拉起浏览器（看起来就是「还没检查扩展就打开浏览器」），
    # 或者多出几条平铺规则把窗口排到屏幕外。
    cleanup_gui_cmd_dir([])

    accounts = load_accounts()
    logger.info(f"👥 共 {len(accounts)} 个账号")
    for acc in accounts:
        logger.info(f"  - {acc['name']} ({acc['email']})  → 用户目录: {CHROME_USER_DATA_BASE}/user-{acc['name']}")

    # 🧪 账号初始化模式：只做准备（浏览器 → 扩展/脚本/授权 → 登录），不写计划、
    #    不生成搜索词、不进签到等待；处理完浏览器保持运行，任务到此结束。
    _init_sel = _parse_init_accounts()
    if _init_sel is not None:
        return run_account_init(_init_sel, accounts)

    # 🧩 扩展包预检已在 main() 最开头做掉（见「启动第 1 步」）：账号列表、桌面、
    #    GUI 窗口命令、浏览器都在它之后。这里不再重复。

    # GUI 模式：桌面一起来就该让所有账号窗口同时显示，先把所有账号的窗口命令
    # 写好，避免「只写了第一个账号、其余还是上一轮的坏文件」。
    if HEADLESS_MODE == "gui" and DESKTOP_ENABLE:
        gui_entries = []
        for i, acc in enumerate(accounts):
            u = os.path.join(CHROME_USER_DATA_BASE, f"user-{acc['name']}")
            Path(u).mkdir(parents=True, exist_ok=True)
            gui_entries.append((acc["name"], u, CDP_BASE_PORT + i if CDP_BASE_PORT else 0))
        write_gui_cmds(gui_entries)

    # 开工判定：面板每天 9:00 只拉起本脚本一次，开机时刻由这里在 RUN_WINDOW
    # （默认 09:00-15:00）内随机挑；没到点就等，等待期间只占一个空闲进程，
    # 浏览器不启动。真正的签到执行时刻归「脚本猫」自己：v1.0.0 起它按 @crontab
    # 每 30 分钟唤醒、按 Config.winTime 判断时段，不再读这份计划的执行时刻。
    plan = wait_for_run_window(run_seconds)
    if plan is None:
        logger.info("本次不启动浏览器（原因见上方 ⏰ 日志），任务结束")
        return

    run_seconds = _clamp_run_seconds(run_seconds, plan)
    if run_seconds < 0:
        return

    # ── 账号独立启动：给每个账号摇各自的开机时刻 ──
    # plan["bounds"] 由 wait_for_run_window 在账号独立模式下回填，是已经扣掉
    # 最短运行时长、不会越过收工的区间 [lo, hi]。同一天同一账号摇过就沿用。
    acct_starts = {}       # name -> datetime；空 = 旧行为（全账号同时启动）
    if ACCOUNT_STAGGER_START and plan.get("bounds") and len(accounts) > 1:
        slo, shi = plan["bounds"]
        # 可选散布上限：把区间压到开局后的一段，避免窗口很长时末位账号拖到很晚
        if ACCOUNT_STAGGER_SPREAD_MIN > 0:
            shi = min(shi, slo + timedelta(minutes=ACCOUNT_STAGGER_SPREAD_MIN))
        raw = {acc["name"]: _pick_start_at(slo, shi, account=acc["name"]) for acc in accounts}
        order = sorted(accounts, key=lambda a: raw[a["name"]])
        acct_starts, _gap, _pushed, _tight = _plan_stagger_starts(
            raw, order, slo, shi, ACCOUNT_STAGGER_MIN_GAP_SEC)
        logger.info("🗓️ 账号独立启动时刻表（各账号到点各自启动浏览器，互不影响）：")
        _pushed_names = {p[0] for p in _pushed}
        for _n in sorted(acct_starts, key=lambda k: acct_starts[k]):
            _mark = ""
            if _n in _pushed_names:
                _old = next(p[1] for p in _pushed if p[0] == _n)
                _mark = f"   ← 与上一台撞车，从 {_old:%H:%M:%S} 拉开"
            logger.info(f"   🕘 {_n:<10} {acct_starts[_n]:%H:%M:%S}{_mark}")
        if ACCOUNT_STAGGER_MIN_GAP_SEC > 0:
            logger.info(f"   ⏱ 相邻账号间隔 ≥ {int(_gap)} 秒（{_fmt_dur(_gap)}）"
                        f"（单台启动+部署+查登录实测 40~90 秒，所以不会被前一台拖后）")
        if _tight:
            logger.warning(f"   ⚠️ 可用窗口只有 {_fmt_dur((shi - slo).total_seconds())}，"
                           f"装不下 {len(accounts)} 个账号 × {_fmt_dur(ACCOUNT_STAGGER_MIN_GAP_SEC)}，"
                           f"间隔已压到 {_fmt_dur(_gap)}：紧挨的账号可能仍会稍晚"
                           f"（可调小 ACCOUNT_STAGGER_SPREAD_MIN 或加宽 RUN_WINDOW 缓解）")
        # 计划文件里的开机时刻仍写最早账号的时刻，供排查；脚本不读它
        plan["start_at"] = min(acct_starts.values())

    # 计划文件在所有账号开机时刻都定好后一次性写出
    write_run_plan(plan, run_seconds)

    # 启动浏览器前先定好每账号的当日搜索词（热搜 → AI 改写 → 分发；失败用热搜兜底）
    try:
        generate_hotwords(accounts)
    except Exception as e:
        logger.warning(f"⚠️ 生成每日搜索词失败（不影响签到，脚本会用自带词池）：{e}")

    # 可选随机延迟，避免多个任务同时触发（已配 RUN_WINDOW 时一般用不到）
    if RANDOM_DELAY > 0:
        delay = random.randint(0, RANDOM_DELAY)
        logger.info(f"【随机延迟】等待 {delay} 秒后开始执行...")
        time.sleep(delay)

    # 🧩 开跑前复核本地扩展包：启动预检到此可能已过了几个小时（RUN_WINDOW 随机等）。
    #    SC_EXT_PREP_MIN_GAP 内直接复用启动结果、不重查不重下；超过就重查一次
    #    （ext_latest 自己有 30 分钟缓存，通常只是读一次本地 manifest）。
    #    这里仍然不碰浏览器 —— 浏览器启动时直接读这份目录。
    _prep = _prepare_ext_bundle("开跑前复核", force=False)
    if SC_EXT_UPDATE and not (_prep.get("after") or _prep.get("before")):
        # 启动那次没拿到任何版本（sc_deploy 旧版 / 异常 / 目录没写权限）→ 这里补一次。
        # 宁可晚几秒，也不要在「本地目录还没对齐」的情况下先把浏览器拉起来。
        logger.warning("⚠️ 启动预检没拿到本地扩展版本，开浏览器前同步补做一次…")
        _prep = _prepare_ext_bundle("开跑前兜底", force=True)
    if SC_EXT_UPDATE:
        logger.info(f"🧩 开浏览器前的本地扩展版本：v{_prep.get('after') or _prep.get('before') or '?'}"
                    f"（线上最新 v{_prep.get('latest') or '未取到'}）")

    # —— 上线方式：账号独立启动 vs 全部同时上线 ——
    # 账号独立模式：不能在这里一次性把所有浏览器拉起来（那就又同时上线了），
    # 改为在下面的逐个账号循环里，各账号等到自己的开机时刻再单独启动。
    # 端口表也不再批量预发布（那时其它浏览器还没起），改由每个账号启动后自己发布。
    # 旧模式仍走原来的并发预启动 + 批量端口表，行为完全不变。
    if not acct_starts and HEADLESS_MODE != "gui":
        # 先并发把所有账号的浏览器拉起来（几秒内全部就绪），再逐个做登录检查。
        # 串行「启动→就绪→查登录→下一个」会让后面的账号晚几分钟才上线，
        # 而执行点是四账号共用的，晚到的账号会错过第一个执行点、整天少跑一轮。
        try:
            prelaunch_accounts(accounts)
        except Exception as e:
            logger.warning(f"⚠️ 并发预启动失败（主循环会逐个再试）：{e}")
        # 🗺️ 端口表批量预发布：所有账号的「端口 + MUID」一次性写出去。
        # 抢在脚本猫第一次 cron 敲门（:00/:20/:40）之前完成，否则靠后的账号会在
        # 「自己还没被发布」时被唤醒 → 认领失败 → 回退 9222 → 多账号串号。
        # 只读 cookie（不导航），四个账号并发几秒出结果；失败也不影响后面逐个补发。
        try:
            _prepublish_port_map(accounts)
        except Exception as e:
            logger.warning(f"⚠️ 端口表批量预发布失败（登录检查会逐个补发）: {e}")

    # 逐个账号：启动浏览器（已预启动则沿用） → 登录检查
    browsers = []  # (name, user_dir, pid, port, login_result)
    need_login = []  # (name, user_dir, port, email) 未登录、需桌面手动登录的账号
    # 遍历顺序 = 开机时刻升序（端口仍按账号在配置里的原始下标算，排序不改端口）。
    # 为什么要排序：这里的等待是串行的 —— 排在前面的账号会把主线程一直卡到它自己的
    # 开机时刻，后面「更早到点」的账号只能排在它整条流水线之后，等于计划时刻作废。
    # 1.2.30 实测：dehongliu 12:27、long 12:31，配置里 long 在前 →
    # 主线程从 11:43 一直等到 12:31，long 跑完（12:31:40）才轮到 dehongliu，
    # 它 12:27 的计划时刻从未生效，实际晚了 4 分 40 秒。
    _iter_accs = list(enumerate(accounts))
    if acct_starts:
        _iter_accs.sort(key=lambda it: acct_starts.get(it[1]["name"]) or datetime.max)
    for i, acc in _iter_accs:
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        port = CDP_BASE_PORT + i if CDP_BASE_PORT else 0
        Path(user_dir).mkdir(parents=True, exist_ok=True)

        # 账号独立启动：等到本账号的开机时刻再启动它的浏览器。
        # 早到点的账号先起来干活，晚的继续等，彼此完全错开。
        if acct_starts.get(name):
            _wait_until_dt(acct_starts[name], f"账号 {name}")
            logger.info(f"⏰ 账号 {name} 到达独立开机时刻 {acct_starts[name]:%H:%M:%S}，开始启动浏览器")

        pid = get_running_pid(user_dir)
        if pid and HEADLESS_MODE == "gui":
            # GUI 模式下沿用了一个无头实例 → 永远不会有窗口，桌面一片空白。
            # 上一轮被 KILL / 崩溃留下的无头浏览器很常见，这里必须切回带界面。
            mode, _ = _browser_launch_mode(user_dir)
            if mode == "headless":
                logger.warning(f"⚠️ 账号 {name} 已有无头实例（PID={pid}），GUI 模式看不到窗口 → 关闭后以带界面重启")
                close_browser(user_dir, port)
                time.sleep(2)
                pid = None
        if pid:
            # 🕐 寿命校验：跨天/上次崩溃残留的浏览器不再无条件沿用。
            # 「已在运行」只说明进程活着，不说明它还能干活：登录态可能早就掉了、
            # 脚本猫后台上下文可能被 MV3 冻结弄死、cron 可能压根没挂上。线上 joe
            # 就是沿用了一个陈旧实例 —— 端口表认领得到，脚本却读不到登录态，整轮白跑。
            # 过寿命就重建，代价是这一个账号晚一轮开跑，收益是状态干净。
            age = _proc_age_sec(pid)
            if age is not None and BROWSER_MAX_AGE_HOURS > 0 and age > BROWSER_MAX_AGE_HOURS * 3600:
                logger.warning(f"⚠️ 账号 {name} 沿用的浏览器已连续运行 {age / 3600:.1f} 小时"
                               f"（上限 {BROWSER_MAX_AGE_HOURS:g} 小时）→ 关掉重建"
                               f"（陈旧实例的登录态/扩展后台/cron 挂载都可能已失效）")
                close_browser(user_dir, port)
                time.sleep(2)
                if get_running_pid(user_dir):
                    logger.warning(f"  ⚠️ 账号 {name} 旧实例未退出，改为强制清理")
                    kill_all_for_profile(user_dir)
                pid = None
        if pid:
            _age_txt = ""
            _age = _proc_age_sec(pid)
            if _age is not None:
                _age_txt = (f"，已运行 {_age / 3600:.1f} 小时" if _age >= 3600
                            else f"，已运行 {_age / 60:.0f} 分钟")
            logger.info(f"ℹ️  账号 {name} 的浏览器已在运行（PID={pid}{_age_txt}，"
                        f"{_mode_label(_browser_launch_mode(user_dir)[0])}），本次沿用")
            # 沿用的浏览器也可能是刚被拉起的，等 CDP 页面就绪再查登录（就绪时秒回）
            wait_browser_ready(user_dir, port)
        else:
            if HEADLESS_MODE == "gui":
                global _NOVNC_REPAIR_DONE
                # GUI 模式：先拉起桌面，再 GUI 启动浏览器（供测试/调试）
                logger.info(f"🖥️  HEADLESS_MODE=gui，使用带界面浏览器（需桌面）")
                # 无头计划接口若占着 8080，先让位给 websockify，否则 /vnc.html 打不开。
                # 必须放在 if/else 之前：「复用桌面」这条路同样需要让位（上一版漏了）。
                _release_plan_http_for_desktop()
                if not _desktop_running():
                    write_gui_cmds([(name, user_dir, port)], prep=False)
                    ok, out = _run_desktop("start")
                    if not ok:
                        logger.warning(f"⚠️ 桌面启动失败: {out}")
                        try:
                            proc = launch_chrome(user_dir, port, headless=True)
                            pid = proc.pid
                        except Exception as e:
                            _launch_fail(name, acc["email"], e)
                            continue
                    else:
                        logger.info(f"  {out}")
                        desktop_healthcheck()
                    # 桌面刚起：它的 autostart 会执行刚写好的 .sh，先给它一点时间
                    autostart = True
                else:
                    logger.info("🖥️  桌面已在运行，复用当前桌面")
                    # 复用 ≠ noVNC 可用：labwc/wayvnc 还在，但 websockify 可能没绑上 8080
                    # （比如之前被自建接口占过、或上次异常退出）。force 体检一次，
                    # 不行就 stop→start 让 websockify 重新绑定，GUI 页面才打得开。
                    if not _NOVNC_REPAIR_DONE and not desktop_healthcheck(force=True):
                        logger.warning("  ⚠️ 桌面在跑但 noVNC 不可用，重启桌面让 websockify 重绑 8080")
                        _NOVNC_REPAIR_DONE = True
                        _run_desktop("stop")
                        time.sleep(2)
                        _run_desktop("start")
                        desktop_healthcheck(force=True)
                    # 不再调 desktop.sh start-windows：那会遍历执行目录下所有 .sh，
                    # 把前几个账号已经登录好的窗口再拉起一遍（多出重复窗口）。
                    # autostart 也早已执行过（只在合成器启动时跑一次），直接自己拉。
                    write_gui_cmds([(name, user_dir, port)], prep=False)
                    autostart = False
                if not pid:
                    # 等 GUI 浏览器就绪：桌面刚起就先等 autostart，没起来再自己执行
                    # 窗口命令（不依赖 desktop.sh），仍不行换 X11 重试；
                    # 失败时打印 chromium 自己的报错。
                    if ensure_gui_window(name, user_dir, port, autostart=autostart):
                        pid = get_running_pid(user_dir) or 0
                        if not pid:
                            logger.warning(f"  ⚠️ 账号 {name} CDP 已就绪，但未取到进程 PID（关闭时可能残留）")
                    else:
                        logger.warning("⚠️ GUI 浏览器未检测到，改用无头启动兜底")
                        try:
                            proc = launch_chrome(user_dir, port, headless=True)
                            pid = proc.pid
                        except Exception as e:
                            _launch_fail(name, acc["email"], e)
                            continue
            else:
                # 默认：无头启动（省资源，CDP 自动化）
                try:
                    proc = launch_chrome(user_dir, port, headless=True)
                    pid = proc.pid
                except Exception as e:
                    _launch_fail(name, acc["email"], e)
                    continue
            if pid:
                # 等待该浏览器就绪（最多 30 秒）：不仅等 OS 进程，还要等 CDP 页面 target，
                # 否则紧随其后的登录检查会因「未找到页面 target」在启动瞬间误判为未登录
                wait_browser_ready(user_dir, port)
                mode, _ = _browser_launch_mode(user_dir)
                logger.info(f"✅ 账号 {name} 浏览器启动成功！PID={pid}（{_mode_label(mode)}）")
                if HEADLESS_MODE == "gui" and mode == "headless":
                    logger.warning(f"  ⚠️ 期望带界面却跑成了无头：noVNC 桌面会是空白。"
                                   f"请看上方 GUI 启动失败的日志（{_gui_log_path(name)}）")

        # 🧩 新用户首次运行：用同目录 sc_deploy.py 装脚本猫扩展 + 源站脚本 + Cookie 授权
        #    已装过的账号这一步只做「确保启用/补授权」的轻量检查，不会重复安装。
        #    装完立刻把脚本对齐源站最新（SC_DEPLOY_UPDATE，默认开）：不这么做的话，
        #    带着旧脚本起跑的账号会被脚本猫「静默更新」在运行中自己升级，升完 cron
        #    不重新注册 → 该账号彻底静默（2026-12-09 dehongliu 就是这么丢了 74 分钟）。
        #    SC_DEPLOY_UPDATE=0 时回到旧行为：版本留给开跑前校准统一做一次。
        if pid and port:
            try:
                _ensure_script_deploy(name, user_dir, port)
                _deploy_align_script(name, port, user_dir)
            except Exception as e:
                logger.warning(f"⚠️ 账号 {name} 脚本猫部署失败（不影响任务继续）: {e}")

        # 🧩 扩展版本**不在这里**比：线上最新版在进程启动时就已经下载解包到本地目录了
        #    （_prepare_ext_bundle），这里每个账号只做「装好/启用/授权」。
        #    「浏览器已装版本 vs 本地目录版本」统一放到开跑前校准里做（_pre_task_calibrate），
        #    顺序就是：扩展对齐 → 检查脚本更新 → 放行任务。放在这里比只会让日志多打一遍。

        # 账号独立启动：本账号刚上线，抢在脚本猫第一次 cron 敲门（:00/:20/:40）之前
        # 先把自己的「端口 + MUID」发布进端口表，避免认领失败回退 9222 串到别的账号。
        # 只读本地 cookie 不导航，几秒出结果；check_login 到 bing 域后还会再兜底发一次。
        if acct_starts.get(name) and port:
            try:
                _prepublish_port_map([acc], quiet=True, ports={name: port})
            except Exception as e:
                logger.warning(f"  ⚠️ 账号 {name} 端口表发布失败（登录检查会兜底补发）: {e}")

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

        # 👟 主动踢一脚（SC_KICK，默认开）：脚本是 @crontab 脚本，正常要等脚本猫每 30 分钟
        #    唤醒一次；2026-12-09 实跑里两个账号从起来到收工一次都没被敲过门（4 小时零日志），
        #    只能靠这里用脚本猫自己的「立即运行」通道让第一轮马上开始。
        #    必须放在「日志采集已挂载」之后：这样脚本第一句「本轮进入执行流程」就能被采到。
        #    也必须放在「已确认登录」之后：未登录就踢，会白跑一轮并触发错误通知。
        if result.get("ok") and port:
            _kick_script(name, port, why="部署完成")

        browsers.append((name, user_dir, pid, port, result))
        # 登记账号 → 浏览器（供任务完成后关闭对应浏览器）
        # user_dir 必须带上：close_browser 靠它精确匹配 profile 进程树，缺了就只能
        # 赌 CDP 一定连得上（v1.1.7 修复）。
        with _ACCOUNT_LOCK:
            _ACCOUNT_BROWSERS[name] = {"pid": pid, "port": port, "user_dir": user_dir}
        # 「脚本没跑」告警的计时起点（浏览器就绪时开始算宽限期）
        with _NORUN_LOCK:
            _WATCH_START[name] = time.time()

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
                        # 等手动登录不能把「到收工」的时间全吃掉：留够最短运行时长，
                        # 否则人一直不扫码，浏览器起来了却一直等到收工，任务等于没跑。
                        caps = []
                        if DESKTOP_LOGIN_WAIT > 0:
                            caps.append(DESKTOP_LOGIN_WAIT)
                        if RUN_MIN_SECONDS > 0 and plan.get("deadline"):
                            room = int((plan["deadline"] - datetime.now()).total_seconds()) \
                                - RUN_MIN_SECONDS
                            caps.append(max(60, room))     # 至少给 60 秒扫码
                        budget = min(caps) if caps else None
                        if budget is not None:
                            logger.info(f"  ⏳ 账号 {n} 的登录等待上限 {_fmt_dur(budget)}"
                                        f"（保证收工前至少留 {_fmt_dur(RUN_MIN_SECONDS)} 跑任务）")
                        lr = wait_login_done(p, em, timeout=budget, user_dir=d)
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
                            # 浏览器是全新进程：扩展页面会话与 service worker 上下文都
                            # 重建了，Cookie 授权必须在新的 SW 里重新写入，否则脚本
                            # 15:00 唤醒仍报「Cookie 读取被拒绝或超时」。
                            try:
                                _ensure_script_deploy(n, d, p, run=False)
                                # 刚重启的无头实例同样是「干净的起点」，顺手对齐脚本版本，
                                # 免得这个账号带着旧脚本一直跑到开跑前校准
                                _deploy_align_script(n, p, d)
                                # 登录完 = 这个账号真正可用，立刻踢一脚让它开跑，
                                # 不用等下一次 @crontab 唤醒（10:40 登录完 11:00 才开跑不值得）
                                _kick_script(n, p, why="登录完成")
                            except Exception as e:
                                logger.warning(f"  ⚠️ 账号 {n} 登录后重新部署失败"
                                               f"（不影响任务继续）: {e}")
                            # 更新该账号在 browsers / _ACCOUNT_BROWSERS 中的信息
                            for bi in range(len(browsers)):
                                if browsers[bi][0] == n:
                                    browsers[bi] = (n, d, pid, p, lr)
                                    break
                            with _ACCOUNT_LOCK:
                                _ACCOUNT_BROWSERS[n] = {"pid": pid, "port": p, "user_dir": d}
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
                        try:
                            proc = launch_chrome(d, p, headless=True)
                            pid = proc.pid
                        except Exception as e:
                            _launch_fail(n, em, e)
                            continue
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
                            _ACCOUNT_BROWSERS[n] = {"pid": pid, "port": p, "user_dir": d}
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

    # 🚨 启动「脚本完全没跑」守护：浏览器起来了但某账号零脚本日志时单独告警
    if ALERT_NO_RUN and SC_LOG_CAPTURE:
        threading.Thread(target=_no_run_watch, name="no-run-watch", daemon=True).start()

    # 🧩 开跑前一次性版本校准（脚本 + 扩展插件）：
    #    v1.0.0 起脚本按自己的 @crontab 唤醒、不读计划，所以没有「暂缓开跑」这种东西；
    #    校准与开跑的先后全靠 _wait_rounds_idle 看轮次空窗，等不到就照做（任务幂等）。
    #    四个账号部署完就立刻校准，不再等「脚本猫首轮心跳」。
    if (SC_AUTO_UPDATE or SC_EXT_UPDATE) and browsers:
        threading.Thread(target=_pre_task_calibrate, args=(browsers, plan, 0),
                         name="pre-task-calibrate", daemon=True).start()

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

        # 到收工时间但任务还没跑完：默认准点关（RUN_GRACE_SECONDS=0），
        # 需要「差几分钟也让它跑完」时把 RUN_GRACE_SECONDS 设成秒数。
        if run_seconds > 0 and browsers and not _ALL_DONE.is_set():
            if RUN_GRACE_SECONDS > 0:
                logger.info(f"⏰ 到收工时间，仍有账号未报「全部完成」→ 最多再宽限 "
                            f"{_fmt_dur(RUN_GRACE_SECONDS)} 收尾...")
                if _ALL_DONE.wait(RUN_GRACE_SECONDS):
                    logger.info("  🎉 宽限期内全部账号已完成")
                else:
                    logger.warning("  ⏰ 宽限期结束仍未报全部完成，按计划收工关闭浏览器")
            else:
                logger.warning("⏰ 已到收工时间，仍有账号未报「全部完成」→ 准点关闭浏览器"
                               "（RUN_GRACE_SECONDS=0；设成秒数可宽限收尾）")

    except KeyboardInterrupt:
        logger.warning("⚠️ 收到中断信号，准备关闭浏览器...")
    except Exception as e:
        logger.error(f"❌ 任务出错: {e}", exc_info=True)
    finally:
        # 收尾前把每个账号干到哪一步打一遍：关掉浏览器后日志就归零了，
        # 这几行是事后回答「今天到底缺哪一步」的唯一依据。
        if _ACCOUNT_BROWSERS:
            try:
                _print_run_status(why="任务结束")
            except Exception:
                pass
        # v1.1.7：任务结束一律关闭浏览器，不再看 CLOSE_AFTER。
        # 账号完成回调里的定时关闭可能还在等 SC_CLOSE_DELAY，这里兜底把全部
        # profile 关干净；_ACCOUNT_BROWSERS 里是登录切换后的最新 pid/port。
        logger.info("🚪 任务结束，正在关闭全部浏览器（CLOSE_AFTER 不再控制收尾）...")
        targets = {}
        for info in _ACCOUNT_BROWSERS.values():
            ud = info.get("user_dir")
            if ud:
                targets[ud] = info.get("port") or 0
        for _n, _d, _pid, _pt, _r in browsers:
            if _d:
                targets[_d] = targets.get(_d) or _pt
        for ud, pt in targets.items():
            try:
                close_browser(ud, pt)
                if get_running_pid(ud):
                    kill_all_for_profile(ud)
            except Exception as e:
                logger.warning(f"  ⚠️ 关闭 {ud} 失败: {e}")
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
        send("【浏览器任务】", f"任务结束，{len(browsers)} 个账号浏览器已全部关闭")


# ==============================
# 🛠️ 命令行维护：手动更新 / 重装 / 查看签到脚本
#    面板正常运行 zy.py 时不带参数，下面这些分支完全不会触发。
# ==============================
def _cli_script_status() -> int:
    """打印各账号当前脚本版本（浏览器没在跑就标明）。"""
    sd = _load_sc_deploy()
    if not sd:
        return 1
    rc = 0
    for i, acc in enumerate(load_accounts()):
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        port = CDP_BASE_PORT + i if CDP_BASE_PORT else 0
        if not port or not get_running_pid(user_dir):
            print(f"  {name:<8} 浏览器未运行（CDP {port or '-'}）")
            continue
        r = sd.get_status(port, name_hint=SC_SCRIPT_NAME,
                          ext_id=sd.resolve_ext_id(port, ext_dir=_scriptcat_ext_dir(user_dir),
                                                   user_dir=user_dir))
        if r["ok"]:
            print(f"  {name:<8} CDP {port}  {r['name']} v{r['version']}  status={r['status']}")
        else:
            print(f"  {name:<8} CDP {port}  ❌ {r['detail']}")
            rc = 1
    return rc


def _cli_update_scripts(install: bool = False) -> int:
    """命令行手动更新（install=False）或重装（install=True）签到脚本。

    - 浏览器已在运行：直接对现有实例操作，不动它的生命周期；
    - 浏览器没在运行：临时以无头 + CDP 拉起，处理完立即关掉，不留窗口。
    """
    sd = _load_sc_deploy()
    if not sd:
        logger.error("❌ 找不到同目录 sc_deploy.py，无法执行脚本维护")
        return 1
    accounts = load_accounts()
    action = "安装/修复" if install else "更新"
    # 先刷本地扩展包，再起浏览器：手动装/修脚本时浏览器用的是解包目录，
    # 目录还是旧版的话装完脚本还是旧扩展（和正常任务是同一套两段式口径）。
    _prepare_ext_bundle(f"手动{action}前", force=True)
    logger.info(f"🔧 手动{action}「{SC_SCRIPT_NAME}」脚本（来源 Gitea raw），共 {len(accounts)} 个账号")
    rc = 0
    for i, acc in enumerate(accounts):
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        Path(user_dir).mkdir(parents=True, exist_ok=True)
        port = CDP_BASE_PORT + i if CDP_BASE_PORT else 0
        if not port:
            logger.warning(f"⚠️ CDP_BASE_PORT=0（CDP 关闭），无法维护账号 {name}")
            rc = 1
            continue

        started = False
        if not get_running_pid(user_dir):
            logger.info(f"🌐 账号 {name} 浏览器未运行，临时拉起（CDP {port}），完成后自动关闭")
            try:
                launch_chrome(user_dir, port, headless=True)
            except Exception as e:
                logger.error(f"❌ 账号 {name} 启动浏览器失败: {e}")
                rc = 1
                continue
            wait_browser_ready(user_dir, port, timeout=40)
            started = True

        try:
            ext_dir = _scriptcat_ext_dir(user_dir)
            log = lambda m: logger.info("   " + str(m).strip())
            if install:
                r = sd.ensure_browser(port, ext_dir=ext_dir, user_dir=user_dir,
                                      script_id=SC_SCRIPT_ID, name_hint=SC_SCRIPT_NAME,
                                      grant=True, run=False, log=log)
                if r.get("ok"):
                    logger.info(f"✅ 账号 {name}：扩展 {r.get('ext_id')}，脚本 v{r.get('version')}")
                else:
                    logger.error(f"❌ 账号 {name}：{r.get('detail') or '安装未完成'}")
                    rc = 1
            else:
                r = sd.update_script(port, script_id=SC_SCRIPT_ID,
                                     name_hint=SC_SCRIPT_NAME, log=log)
                if r.get("ok"):
                    logger.info(f"✅ 账号 {name}：v{r['before']} → v{r['after']}"
                                f"（源站 v{r['store']}）{'已更新' if r['changed'] else '已是最新'}")
                else:
                    logger.error(f"❌ 账号 {name}：{r.get('detail')}"
                                 f"（v{r.get('before')} / 源站 v{r.get('store')}）")
                    rc = 1
        finally:
            if started:
                logger.info(f"🧹 关闭为维护临时拉起的 {name} 浏览器")
                close_browser(user_dir, port)
    logger.info(f"🔧 手动{action}结束{'（全部成功）' if rc == 0 else '（有失败项，见上）'}")
    return rc


def _cli_update_ext() -> int:
    """命令行手动更新脚本猫扩展插件：先刷本地目录，再逐账号对齐。

    和正常任务走同一条两段式：① 去 GitHub（加速站）把最新包解到本地固定目录；
    ② 浏览器里已装版本与本地不一致的，reload 一次。浏览器在跑就直接操作，
    没跑就临时拉起、完事关掉。
    """
    sd = _load_sc_deploy()
    if not sd:
        logger.error("❌ 找不到同目录 sc_deploy.py，无法执行扩展维护")
        return 1
    accounts = load_accounts()
    logger.info(f"🔧 手动更新「脚本猫」扩展插件，共 {len(accounts)} 个账号")
    rc = 0
    # ① 本地目录：直接对齐 GitHub 最新（不涉及浏览器）
    bun = _prepare_ext_bundle("手动 --update-ext", force=True)
    if not bun.get("ok"):
        logger.error(f"❌ 本地扩展目录没能升到最新：{bun.get('note') or '原因见上'}")
        rc = 1
    for i, acc in enumerate(accounts):
        name = acc["name"]
        user_dir = os.path.join(CHROME_USER_DATA_BASE, f"user-{name}")
        Path(user_dir).mkdir(parents=True, exist_ok=True)
        port = CDP_BASE_PORT + i if CDP_BASE_PORT else 0
        if not port:
            logger.warning(f"⚠️ CDP_BASE_PORT=0（CDP 关闭），无法维护账号 {name}")
            rc = 1
            continue
        started = False
        if not get_running_pid(user_dir):
            logger.info(f"🌐 账号 {name} 浏览器未运行，临时拉起（CDP {port}），完成后自动关闭")
            try:
                launch_chrome(user_dir, port, headless=True)
            except Exception as e:
                logger.error(f"❌ 账号 {name} 启动浏览器失败: {e}")
                rc = 1
                continue
            wait_browser_ready(user_dir, port, timeout=40)
            started = True
        try:
            # ② 浏览器对齐本地目录（不查 GitHub）
            r = _ext_sync_local(name, port, user_dir)
            if r.get("ok"):
                logger.info(f"✅ 账号 {name}：扩展 v{r.get('after') or r.get('installed')}"
                            f"（本地目录 v{r.get('local')}）"
                            + ("，已重载对齐" if r.get("changed") else "，本来就一致"))
            else:
                logger.error(f"❌ 账号 {name}：扩展 v{r.get('installed') or '?'} 没能对齐本地 "
                             f"v{r.get('local') or '?'}（{r.get('note') or '原因见上'}）")
                rc = 1
        except Exception as e:
            logger.error(f"❌ 账号 {name}：扩展更新异常 {e}")
            rc = 1
        finally:
            if started:
                logger.info(f"🧹 关闭为维护临时拉起的 {name} 浏览器")
                close_browser(user_dir, port)
    logger.info(f"🔧 手动更新扩展结束{'（全部成功）' if rc == 0 else '（有失败项，见上）'}")
    return rc


if __name__ == "__main__":
    # 命令行维护参数（面板正常运行时不带参数，行为不变）：
    #   python3 zy.py --update-script    手动把签到脚本更新到源站最新版
    #   python3 zy.py --update-ext       手动更新脚本猫扩展插件
    #   python3 zy.py --install-script   给所有账号重新安装/修复扩展 + 脚本
    #   python3 zy.py --script-status    只看各账号脚本版本
    _argv = sys.argv[1:]
    if any(a in ("-V", "--version") for a in _argv):
        print(f"zy.py {__version__}")
        sys.exit(0)
    if any(a in ("-h", "--help") for a in _argv):
        print(f"用法: python3 zy.py [--version | --update-script | --update-ext | --install-script | --script-status]\n"
              f"  （zy.py v{__version__}；签到脚本版本在脚本猫里看，两者可单独发版）\n"
              "  不带参数            正常执行面板任务（启动浏览器→登录检查→运行脚本→收工）\n"
              "  -V, --version       打印版本号后退出（部署后核对用）\n"
              "  --update-script     手动把签到脚本更新到源站最新版（浏览器没在跑会临时拉起）\n"
              "  --update-ext        手动把脚本猫扩展插件更新到最新（磁盘新版/商店）\n"
              "  --install-script    重新安装/修复脚本猫扩展 + 脚本 + Cookie 授权\n"
              "  --script-status     查看各账号已装脚本版本")
        sys.exit(0)
    if any(a in ("--update-script", "--update-scripts") for a in _argv):
        sys.exit(_cli_update_scripts(install=False))
    if any(a in ("--update-ext", "--update-extension") for a in _argv):
        sys.exit(_cli_update_ext())
    if "--install-script" in _argv:
        sys.exit(_cli_update_scripts(install=True))
    if "--script-status" in _argv:
        sys.exit(_cli_script_status())

    # 面板停止任务时发 SIGTERM：转成 KeyboardInterrupt 触发 finally 清理（关浏览器+拆桌面），
    # 停止后立即恢复脚本启动前的状态；SIGKILL/崩溃则由容器看门狗（gui-watchdog.sh）兜底。
    signal.signal(signal.SIGTERM, lambda sig, frm: (_ for _ in ()).throw(KeyboardInterrupt))
    try:
        sys.exit(main() or 0)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        logger.error(f"❌ 未捕获异常: {e}", exc_info=True)
    finally:
        # 初始化模式（BING_INIT_ACCOUNTS）的目的就是「把浏览器留在那儿」，
        # 兜底清理会让它白做，所以整段跳过；要收掉连浏览器在面板里停任务/重启容器。
        if _INIT_MODE_ACTIVE:
            logger.info("🧪 账号初始化模式：浏览器与桌面保持运行，跳过兜底清理")
        else:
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