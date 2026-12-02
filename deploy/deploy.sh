#!/usr/bin/env bash
# Campus OS 服务器部署脚本（Ubuntu / Debian）
# 用法：sudo bash deploy.sh campus-os-deploy.tar.gz
# 重复执行会更新代码并保留服务器上已有的数据库。
set -euo pipefail

APP_DIR=/opt/campus-os
APP_USER=campusos
PORT=${PORT:-8000}
ARCHIVE=${1:-campus-os-deploy.tar.gz}

[ "$(id -u)" -eq 0 ] || { echo "请用 sudo 运行"; exit 1; }
[ -f "$ARCHIVE" ] || { echo "找不到部署包：$ARCHIVE"; exit 1; }

echo "==> 安装系统依赖"
apt-get update -qq
apt-get install -y -qq python3 python3-venv curl

echo "==> 创建运行用户 $APP_USER"
id -u "$APP_USER" >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin "$APP_USER"

echo "==> 解压部署包到 $APP_DIR"
mkdir -p "$APP_DIR"
tar -xzf "$ARCHIVE" -C "$APP_DIR"

echo "==> 安装 Python 依赖（首次下载较慢，会显示进度）"
python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install --progress-bar off -r "$APP_DIR/requirements.txt"

echo "==> 注册 systemd 服务（开机自启 + 崩溃自动重启）"
sed -e "s|__APP_DIR__|$APP_DIR|g" \
    -e "s|__APP_USER__|$APP_USER|g" \
    -e "s|__PORT__|$PORT|g" \
    "$APP_DIR/deploy/campus-os.service" > /etc/systemd/system/campus-os.service

chown -R "$APP_USER":"$APP_USER" "$APP_DIR"
systemctl daemon-reload
systemctl enable campus-os >/dev/null 2>&1
systemctl restart campus-os

echo "==> 等待服务就绪"
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then break; fi
  sleep 1
done

curl -fsS "http://127.0.0.1:$PORT/health" && echo
echo "部署完成，启动状态："
systemctl is-active campus-os
echo "访问地址： http://$(hostname -I | awk '{print $1}'):$PORT"
echo "若外网无法访问，请在云厂商安全组放行 $PORT 端口。"
