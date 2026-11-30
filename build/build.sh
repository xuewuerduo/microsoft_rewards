#!/usr/bin/env bash
# 构建朱雀镜像（podman / docker 通用）
#
# 用法：
#   ./build.sh                              # 默认 docker.io
#   ./build.sh --mirror <站>/library        # 换基础镜像加速站
#
# 换后端版本：把新编译的 zhuque 覆盖本目录的 zhuque，再跑 ./build.sh
set -euo pipefail
cd "$(dirname "$0")"

MIRROR="docker.io"
TAG="zhuque-novnc-alpine:latest"

while [ $# -gt 0 ]; do
    case "$1" in
        --mirror) MIRROR="$2"; shift 2 ;;
        --tag)    TAG="$2";    shift 2 ;;
        *) echo "未知参数: $1" >&2; exit 2 ;;
    esac
done

# ---- 构建前自检：这几样缺任何一个，镜像都会缺东西 ----
fail=0
check() { if [ ! -e "$1" ]; then echo "✗ 缺少 $1"; fail=1; else echo "✓ $1"; fi; }
check zhuque
check extensions/scriptcat/manifest.json
check scripts/bing.user.js
check entrypoint.sh
check desktop.sh
check browser.sh
check gui-watchdog.sh
check install_scriptcat_script.py
check 启动浏览器_朱雀.py
[ "$fail" -eq 0 ] || { echo "构建上下文不完整，已中止" >&2; exit 1; }

# 后端必须是静态链接的 x86-64 可执行文件，否则 Alpine（musl）里跑不起来
if command -v file >/dev/null 2>&1; then
    desc=$(file -b zhuque)
    echo "后端二进制: $desc"
    case "$desc" in
        *"statically linked"*) ;;
        *) echo "⚠ 该二进制不是静态链接，放进 Alpine 可能缺 .so；请确认是在 musl 目标上编译的" >&2 ;;
    esac
fi

ENGINE=""
if command -v podman >/dev/null 2>&1; then ENGINE=podman
elif command -v docker >/dev/null 2>&1; then ENGINE=docker
else echo "podman / docker 都没找到" >&2; exit 1; fi

echo ">>> 使用 $ENGINE 构建 $TAG（基础镜像来源 $MIRROR）"

BUILD_ARGS=(
    build
    --build-arg "DOCKER_MIRROR=$MIRROR"
    --network=host
    -t "$TAG"
    .
)

# 受限环境探测：newuidmap 没有 setuid 位 → rootless podman 建不了 subuid映射，
# 容器会在 setgroups / cgroup / devpts 上连环失败。此时改走命名空间包装脚本。
if [ "$ENGINE" = podman ] && [ -e /usr/bin/newuidmap ] && [ ! -u /usr/bin/newuidmap ]; then
    echo "⚠ 检测到 newuidmap 无 setuid 位，自动启用 podman-ns.sh 变通包装"
    BUILD_ARGS=(build --group-add keep-groups \
        --build-arg "DOCKER_MIRROR=$MIRROR" \
        --network=host -t "$TAG" .)
    set -x
    exec ./podman-ns.sh "${BUILD_ARGS[@]}"
fi

set -x
exec "$ENGINE" "${BUILD_ARGS[@]}"
