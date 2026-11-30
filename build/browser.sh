#!/usr/bin/env bash
#
# 启动一个指定用户目录(user-data-dir)的 ungoogled-chromium 实例 (前台, 原生 Wayland/sway)
# 用法: browser <profile-dir> [url...] [额外chromium参数...]
# 例:   browser /data/profiles/account1 https://rewards.bing.com
#
set -e

PROFILE="${1:?用法: browser <profile-dir> [url...]}"
shift || true

mkdir -p "${PROFILE}"

ARGS=(
    --user-data-dir="${PROFILE}"
    --no-sandbox
    --no-first-run
    --no-default-browser-check
    --disable-dev-shm-usage
    --window-size=1920,1080
    --ozone-platform=wayland
)

# 若设置了 TAMPERMONKEY_CRX，则自动加载油猴扩展(配合自用用户脚本)
if [ -n "${TAMPERMONKEY_CRX:-}" ]; then
    ARGS+=(--load-extension="${TAMPERMONKEY_CRX}")
fi

exec ungoogled-chromium "${ARGS[@]}" "$@"