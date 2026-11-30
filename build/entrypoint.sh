#!/usr/bin/env bash
set -e

: "${PORT:=3000}"
: "${DATA_DIR:=/app/data}"
: "${XDG_RUNTIME_DIR:=/tmp/runtime-zhuque}"
: "${START_DESKTOP:=0}"

export XDG_RUNTIME_DIR

# 中文环境：ungoogled-chromium 忽略 --lang 参数，靠 LANGUAGE/LANG 让浏览器 UI 与网页为中文
export LANG="${LANG:-zh_CN.UTF-8}"
export LANGUAGE="${LANGUAGE:-zh_CN:zh}"
unset LC_ALL

mkdir -p "${XDG_RUNTIME_DIR}"
chmod 700 "${XDG_RUNTIME_DIR}"

echo "[entrypoint] zhuque + ungoogled-chromium + 按需 noVNC 桌面 启动中..."

# 默认无头模式（省资源）。noVNC 桌面（labwc+wayvnc+websockify）由「启动浏览器_朱雀.py」
# 在检测到未登录时按需拉起。若设置 START_DESKTOP=1（手动开关，测试/调试用），启动时即拉起桌面。
if [ "${START_DESKTOP}" = "1" ]; then
    echo "[entrypoint] START_DESKTOP=1，启动桌面（labwc + wayvnc + websockify noVNC）..."
    /usr/local/bin/desktop.sh start || true
fi

# 朱雀面板作为子进程启动；本 bash 作为 PID 1 reaper，负责回收被杀的桌面子进程，
# 避免容器内残留僵尸进程（面板本身不 reap 子进程）
echo "[entrypoint] 启动朱雀面板 端口 ${PORT}, 数据目录 ${DATA_DIR}"
export PORT DATA_DIR XDG_RUNTIME_DIR
/usr/local/bin/zhuque &
ZP=$!

# 浏览器看门狗（默认关闭）：监控「启动浏览器_朱雀.py」任务，任务退出后清理残留浏览器。
# 默认不启动——「启动浏览器_朱雀.py」自身的 finally 已负责关闭浏览器 + 停止桌面（labwc/wayvnc），
# 符合「默认不启动任何显示相关服务、GUI 由脚本按需启停」的设计。
# 若仍需兜底看门狗，设 WATCHDOG=1 开启。
if [ "${WATCHDOG:-0}" = "1" ] && [ -x /usr/local/bin/gui-watchdog.sh ]; then
    nohup /usr/local/bin/gui-watchdog.sh >/dev/null 2>&1 &
    echo "[entrypoint] 浏览器看门狗已启动（WATCHDOG=1）"
fi

while kill -0 "$ZP" 2>/dev/null; do
    wait -n 2>/dev/null || true
done

kill "$ZP" 2>/dev/null || true
wait 2>/dev/null || true
exit 0