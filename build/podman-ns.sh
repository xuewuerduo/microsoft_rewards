#!/bin/bash
# 在用户命名空间 + 挂载命名空间里跑 podman（受限环境变通）
#
# 背景：宿主机 /usr/bin/newuidmap 没有 setuid 位 → rootless podman 建不了 subuid 映射，
#       直接跑会报 "newuidmap: Could not set caps"。
# 变通：先用 unshare -Ur 进入单 uid 映射的命名空间（此时自身就是 root），
#       并给出独立的 HOME/storage.conf/runroot，避免读写宿主 /root 与 /run。
set -e

BASE=/data/ssd/WorkSpace/microsoft_rewards/.podman
mkdir -p "$BASE/tmp" "$BASE/storage" "$BASE/run" "$BASE/home/.config/containers"

cat > "$BASE/home/.config/containers/storage.conf" <<EOF
[storage]
driver = "vfs"
runroot = "$BASE/run"
graphroot = "$BASE/storage"

[storage.options]
ignore_chown_errors = "true"
EOF

# 受限环境专用：禁用 cgroup 管理 + 保留宿主附加组，绕过 userns 里 setgroups/cgroup 的两个限制
cat > "$BASE/home/.config/containers/containers.conf" <<EOF
[containers]
cgroups = "disabled"
group_add = ["keep-groups"]
EOF

export HOME="$BASE/home"
export XDG_CONFIG_HOME="$BASE/home/.config"
export XDG_RUNTIME_DIR="$BASE/run"
export TMPDIR=/var/tmp
export CONTAINERS_STORAGE_CONF="$BASE/home/.config/containers/storage.conf"

exec unshare -Ur -m bash -c '
  mount -t tmpfs tmpfs /run 2>/dev/null || true
  exec podman \
    --root '"$BASE"'/storage \
    --runroot '"$BASE"'/run \
    --storage-driver=vfs \
    --storage-opt ignore_chown_errors=true \
    --cgroup-manager=cgroupfs \
    --events-backend=file \
    --tmpdir '"$BASE"'/tmp \
    "$@"
' -- "$@"
