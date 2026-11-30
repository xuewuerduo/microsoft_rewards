#!/bin/bash
# 初始化/重建 zq-gui 容器（数据在命名卷中，重建不丢）
# 用法: ./run.sh         首次创建
#       ./run.sh --force 停止并删除同名容器后重建
set -e
cd "$(dirname "$0")"

IMAGE=localhost/zhuque-novnc-alpine:latest
NAME=zq-gui
VOL_DATA=zhuque-data
VOL_PROFILES=profiles

# 用 podman；若系统只有 docker 则自动切换
ENGINE=podman
command -v podman >/dev/null 2>&1 || ENGINE=docker

if [ "$1" = "--force" ]; then
  echo "==> 停止并删除旧容器 ${NAME}"
  "$ENGINE" rm -f "$NAME" 2>/dev/null || true
fi

if [ -n "$("$ENGINE" ps -aq --filter name=^/${NAME}$)" ]; then
  echo "==> 容器 ${NAME} 已存在，跳过（如需重建请用 ./run.sh --force）"
  exit 0
fi

echo "==> 确保卷存在"
"$ENGINE" volume create "$VOL_DATA" >/dev/null || true
"$ENGINE" volume create "$VOL_PROFILES" >/dev/null || true

echo "==> 运行容器 ${NAME}（引擎: $ENGINE）"
"$ENGINE" run -d --name "$NAME" \
  -p 13000:3000 \
  -p 18080:8080 \
  -e WATCHDOG=1 \
  -e TZ=Asia/Shanghai \
  -v "${VOL_DATA}:/app/data" \
  -v "${VOL_PROFILES}:/data/profiles" \
  -v "$(pwd)/gui-watchdog.sh:/usr/local/bin/gui-watchdog.sh:ro" \
  "$IMAGE"

echo "==> OK"
echo "    面板      http://<主机>:13000"
echo "    noVNC     http://<主机>:18080/vnc.html（GUI 任务运行时按需启动）"
echo "    卷        ${VOL_DATA} -> /app/data  |  ${VOL_PROFILES} -> /data/profiles"
