#!/usr/bin/env bash
#
# 按需启动/停止 桌面环境（labwc + wayvnc + websockify noVNC）
# 供「启动浏览器_朱雀.py」检测到未登录时调用，经 noVNC 手动登录：
#   http://<主机>:8080/vnc.html
# 用法: desktop.sh {start|start-windows|stop|status}
set -u

XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-zhuque}"
WLDISPLAY="${WLDISPLAY:-wayland-0}"
VNC_PORT="${VNC_PORT:-5900}"
WEB_PORT="${WEB_PORT:-8080}"
WIDTH="${WIDTH:-1920}"
HEIGHT="${HEIGHT:-1080}"
PID_FILE="/tmp/desktop.pid"
GUI_CMD_FILE="/tmp/gui-browser-cmd"
GUI_CMD_DIR="/tmp/gui-browser-cmds"

launch_windows() {
    mkdir -p "${GUI_CMD_DIR}"
    if [ -f "${GUI_CMD_FILE}" ]; then
        cp "${GUI_CMD_FILE}" "${GUI_CMD_DIR}/legacy.sh" 2>/dev/null || true
    fi
    rm -f /tmp/gui-browser-*.log
    generate_rcxml
    for f in "${GUI_CMD_DIR}"/*.sh; do
        [ -e "$f" ] || continue
        base="$(basename "$f" .sh)"
        # 兼容旧脚本硬编码 wayland-1 → 实际 socket 名（labwc 固定创建 wayland-0）
        if grep -q "wayland-1" "$f" 2>/dev/null; then
            sed "s/wayland-1/${WLDISPLAY}/g" "$f" > "/tmp/.gui-${base}.sh" 2>/dev/null
            sh "/tmp/.gui-${base}.sh" >"/tmp/gui-browser-${base}.log" 2>&1 &
        else
            sh "$f" >"/tmp/gui-browser-${base}.log" 2>&1 &
        fi
    done
}

generate_rcxml() {
    local rcxml="/root/.config/labwc/rc.xml"
    mkdir -p "$(dirname "${rcxml}")"
    {
        echo '<?xml version="1.0"?>'
        echo '<labwc_config>'
        echo '  <core><decoration>server</decoration><xwayland>false</xwayland></core>'
        echo '  <windowRules>'
        local idx=0 cols=2 rows=2 gw=960 gh=540 f base
        for f in "${GUI_CMD_DIR}"/*.sh; do
            [ -e "$f" ] || continue
            base="$(basename "$f" .sh)"
            local x=$(( (idx % cols) * gw ))
            local y=$(( (idx / cols) * gh ))
            echo "    <windowRule title=\"【${base}】*\">"
            echo "      <action name=\"MoveTo\" x=\"${x}\" y=\"${y}\"/>"
            echo "      <action name=\"ResizeTo\" width=\"${gw}\" height=\"${gh}\"/>"
            echo "    </windowRule>"
            idx=$(( idx + 1 ))
        done
        echo '  </windowRules>'
        echo '</labwc_config>'
    } > "${rcxml}"
    echo "[desktop] 已生成 rc.xml（${idx} 个窗口平铺规则）"
}

existing_labwc() {
    for p in $(pgrep -x labwc 2>/dev/null); do
        if [ -n "$(ps -o stat= -p "$p" 2>/dev/null | grep -v Z)" ]; then
            echo "$p"
            return 0
        fi
    done
    return 1
}

ensure_vnc() {
    if [ -z "$(pgrep -x wayvnc 2>/dev/null)" ]; then
        setsid nohup wayvnc -f 30 127.0.0.1 "${VNC_PORT}" >/tmp/wayvnc.log 2>&1 &
    fi
    if [ -z "$(pgrep -x websockify 2>/dev/null)" ]; then
        setsid nohup websockify --web=/usr/share/novnc "0.0.0.0:${WEB_PORT}" "localhost:${VNC_PORT}" >/tmp/websockify.log 2>&1 &
    fi
}

start() {
    local pid
    pid="$(existing_labwc)"
    if [ -n "$pid" ]; then
        echo "[desktop] labwc 已在运行 (pid=$pid)，复用当前桌面"
        echo "$pid" > "${PID_FILE}"
        ensure_vnc
        launch_windows
        return 0
    fi
    rm -f "${PID_FILE}"
    mkdir -p "${XDG_RUNTIME_DIR}"
    chmod 700 "${XDG_RUNTIME_DIR}"
    export XDG_RUNTIME_DIR
    export LANG="${LANG:-zh_CN.UTF-8}"
    export LANGUAGE="${LANGUAGE:-zh_CN:zh}"
    unset LC_ALL
    export WAYLAND_DISPLAY="${WLDISPLAY}"
    export WLR_BACKENDS=headless
    rm -f "${XDG_RUNTIME_DIR}/${WLDISPLAY}"* 2>/dev/null || true
    setsid nohup labwc >/tmp/labwc.log 2>&1 &
    echo $! > "${PID_FILE}"
    sleep 2
    local wlr_out; wlr_out="$(wlr-randr 2>/dev/null | grep -o 'HEADLESS-[0-9]*' | head -1)"
    [ -n "${wlr_out}" ] || wlr_out="HEADLESS-1"
    wlr-randr --output "${wlr_out}" --custom-mode "${WIDTH}x${HEIGHT}" >/dev/null 2>&1 || true
    sleep 1
    ensure_vnc
    for _ in $(seq 1 30); do
        if (exec 3<>/dev/tcp/127.0.0.1/${WEB_PORT}) 2>/dev/null; then
            exec 3>&- 3<&-
            break
        fi
        sleep 1
    done
    launch_windows
    echo "[desktop] 桌面已启动（labwc+wayvnc+websockify），请访问 http://<主机>:${WEB_PORT}/vnc.html"
}

start_windows() {
    if [ -z "$(existing_labwc)" ]; then
        echo "[desktop] 桌面未运行，请先 start"
        return 1
    fi
    launch_windows
    echo "[desktop] 已启动 GUI 窗口命令"
}

stop() {
    if [ -f "${PID_FILE}" ]; then
        kill "$(cat "${PID_FILE}")" 2>/dev/null || true
        rm -f "${PID_FILE}"
    fi
    pkill -x labwc 2>/dev/null || true
    pkill -x wayvnc 2>/dev/null || true
    pkill -x websockify 2>/dev/null || true
    pkill -9 -f "chromium.*--ozone-platform=wayland" 2>/dev/null || true
    pkill -9 -x chrome_crashpad_handler 2>/dev/null || true
    echo "[desktop] 桌面已停止（仅清理 GUI 浏览器，无头后台任务保留）"
}

status() {
    if [ -n "$(existing_labwc)" ]; then
        echo "running"
        return 0
    fi
    echo "stopped"
}

case "${1:-}" in
    start) start ;;
    start-windows) start_windows ;;
    stop) stop ;;
    status) status ;;
    *) echo "用法: $0 {start|start-windows|stop|status}" >&2; exit 1 ;;
esac
