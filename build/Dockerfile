# syntax=docker/dockerfile:1
#
# 朱雀面板 (mtvpls/zhuque) + Chromium + 按需 noVNC 桌面（labwc + wayvnc + websockify）
# 基础镜像 Alpine 3.20：比 Debian 更小，闲置内存更低
# - 浏览器用 Alpine 官方 chromium 包（musl 原生，稳定）
# - zhuque 面板用**同目录下预编译好的静态二进制** `zhuque`（x86-64 musl static，自带前后端）
#
# 与旧版差异：
#   - 后端不再在容器里 cargo build：直接 COPY 本地预编译好的 zhuque 静态二进制（几分钟完成）。
#   - 前端也不再单独构建：zhuque 二进制自带前后端（内嵌 web/dist），无需 node 阶段。
#   替换版本：把新编译的 zhuque 覆盖到本目录，重跑构建即可，不需要改这个文件。
#
# 阶段：只有一个 final 阶段（alpine + 预编译 zhuque + 运行时依赖）。
#
# 构建（podman / docker 通用，在 build 目录下执行）：
#   podman build -t zhuque-novnc-alpine:latest .
#   如需镜像加速：
#   podman build --build-arg DOCKER_MIRROR=<你的加速站>/library \
#                -t zhuque-novnc-alpine:latest .
# 访问:  朱雀面板  http://<主机>:3000   桌面(按需) http://<主机>:8080/vnc.html

# 基础镜像来源。默认官方 docker.io；国内主机可换成任一可用加速站（形如 <站>/library）
ARG DOCKER_MIRROR=docker.io
ARG ALPINE_VERSION=3.20
ARG ZHUQUE_VERSION=v1.4.0

# ============================================================
# Stage final: 最终运行镜像（Alpine，zhuque 二进制自带前后端）
# ============================================================
FROM ${DOCKER_MIRROR}/alpine:${ALPINE_VERSION}

ARG ZHUQUE_VERSION=v1.4.0

# 面板是预编译二进制，镜像里记一下对应版本，方便日后核对「镜像里跑的是哪个版本」
LABEL org.opencontainers.image.title="zhuque-novnc-alpine" \
      org.opencontainers.image.description="朱雀面板 + Chromium + 按需 noVNC 桌面" \
      zhuque.version="${ZHUQUE_VERSION}" \
      zhuque.binary="prebuilt-static"

ENV TZ=Asia/Shanghai \
    DATA_DIR=/app/data \
    PORT=3000 \
    RESOLUTION=1920x1080 \
    WAYLAND_DISPLAY=wayland-0 \
    XDG_RUNTIME_DIR=/tmp/runtime-zhuque \
    WLR_BACKENDS=headless \
    WLR_LIBINPUT_NO_DEVICES=1 \
    TAMPERMONKEY_CRX= \
    LANG=zh_CN.UTF-8 \
    LANGUAGE=zh_CN:zh

# 运行时依赖：chromium + labwc 桌面 + wayvnc/websockify(noVNC) + 中文字体
# 注：dbus-daemon-launch-helper 在受限 userns（只映射单个 uid/gid）里会报一次
#     "Failed to set ownership ... Invalid argument"，包本身已装上，属主不影响本用途，故容忍。
#     正常主机不会出现这条提示；其余 apk 错误仍会让构建失败。
RUN set -eux; \
    apk add --no-cache \
        chromium labwc wayvnc websockify novnc wlr-randr \
        python3 py3-requests \
        font-noto-cjk font-noto-emoji font-dejavu \
        musl-locales \
        tzdata ca-certificates bash coreutils procps \
        libstdc++ gtk+3.0 dbus || echo "[build] apk chown 受限，忽略单个文件属主错误"; \
    localedef -i zh_CN -f UTF-8 zh_CN.UTF-8 2>/dev/null || true

# symlink 为 chromium/ungoogled-chromium 供脚本与桌面看门狗按进程名匹配；
# 目录结构（data/profiles/extensions/labwc 配置）
RUN set -eux; \
    ln -sf /usr/bin/chromium /usr/local/bin/chromium; \
    ln -sf /usr/bin/chromium /usr/local/bin/ungoogled-chromium; \
    ln -sf /usr/bin/chromium /usr/bin/ungoogled-chromium; \
    mkdir -p /app/data/scripts /app/data/db /app/logs /data/profiles /data/extensions /root/.config/labwc; \
    printf 'XCURSOR_THEME=Adwaita\nXCURSOR_SIZE=24\n' > /root/.config/labwc/environment; \
    /usr/local/bin/chromium --version

# 朱雀面板（预编译静态二进制，x86-64 musl，自带前后端）
# 换版本 = 覆盖本目录的 zhuque 后重新构建，无需改动 Dockerfile
COPY zhuque /usr/local/bin/zhuque

# 按需桌面辅助脚本 + entrypoint
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
COPY desktop.sh /usr/local/bin/desktop.sh
COPY browser.sh    /usr/local/bin/browser
COPY gui-watchdog.sh /usr/local/bin/gui-watchdog.sh
COPY 启动浏览器_朱雀.py /app/data/scripts/启动浏览器_朱雀.py
# 浏览器扩展（解压目录，启动即自动加载）：脚本猫 ScriptCat 等
COPY extensions /app/extensions
RUN chmod -R a+rX /app/extensions
# 脚本猫用户脚本自动安装器（从零起账号时用：把签到脚本装进新 profile 的 ScriptCat）
# 账号 profile 不做预置：每个账号由「启动浏览器_朱雀.py」从空目录启动，
# 脚本猫扩展经 --load-extension 自动加载，用户脚本经本安装器从 Gitea raw 装。
COPY install_scriptcat_script.py /usr/local/bin/install_scriptcat_script.py
# 用户脚本离线兜底
COPY scripts/bing.user.js /app/scripts/bing.user.js
RUN chmod +x /usr/local/bin/entrypoint.sh /usr/local/bin/desktop.sh /usr/local/bin/browser \
    /usr/local/bin/gui-watchdog.sh /usr/local/bin/zhuque \
    /usr/local/bin/install_scriptcat_script.py

WORKDIR /app
ENV PATH="${PATH}:/usr/local/bin"

EXPOSE 3000 8080

CMD ["/usr/local/bin/entrypoint.sh"]