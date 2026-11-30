#!/bin/bash
# gui-watchdog.sh — 监控「启动浏览器_朱雀.py」任务进程，任务退出后清理浏览器并拆除按需 noVNC 桌面。
# 用途：面板停止任务（SIGTERM/SIGKILL/崩溃/正常结束）后，恢复脚本启动前的状态：
#       无残留 chromium、无 labwc/wayvnc/websockify 桌面服务。
# 常驻运行：容器 entrypoint 在 WATCHDOG=1 时自动拉起。
LOG=/tmp/gui-watchdog.log
INTERVAL=${WATCHDOG_INTERVAL:-10}

log() { echo "[$(date '+%F %T')] $*" >> "$LOG"; }

log "监控启动（间隔 ${INTERVAL}s）"

while true; do
    if ! pgrep -f 'python3.*启动浏览器_朱雀\.py' >/dev/null 2>&1; then
        # 无任务运行：清理残留浏览器
        n=$(pgrep -x chromium 2>/dev/null | wc -l)
        if [ -n "$n" ] && [ "$n" -gt 0 ]; then
            log "任务进程已退出，清理 ${n} 个 chromium"
            pkill -9 -x chromium 2>/dev/null
            pkill -9 -x chrome_crashpad 2>/dev/null
            log "浏览器清理完成"
        fi
        # 拆除按需桌面（labwc/wayvnc/websockify），恢复到任务启动前的无桌面状态
        if pgrep -x labwc >/dev/null 2>&1 || pgrep -x wayvnc >/dev/null 2>&1 \
            || pgrep -x websockify >/dev/null 2>&1; then
            log "任务进程已退出，拆除 noVNC 桌面"
            /usr/local/bin/desktop.sh stop >/dev/null 2>&1
            log "桌面已拆除"
        fi
    fi
    sleep "$INTERVAL"
done