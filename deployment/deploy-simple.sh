#!/bin/bash
# DSX Web 一键部署 - 直连模式（极简版）
# 用法: sudo bash deploy-simple.sh

set -e

DEPLOY_PATH="/www/dsx_kit"
VENV_PATH="$DEPLOY_PATH/venv"

echo "🚀 DSX Web 直连模式一键部署"
echo "=================================================="

if [ "$EUID" -ne 0 ]; then
    echo "❌ 需要 root 权限，请运行: sudo bash deploy-simple.sh"
    exit 1
fi

# 1. 创建虚拟环境
echo "🐍 创建 Python 虚拟环境..."
python3 -m venv "$VENV_PATH" 2>/dev/null || python -m venv "$VENV_PATH"

# 2. 安装依赖
echo "📦 安装依赖包..."
"$VENV_PATH/bin/pip" install -q flask cryptography gunicorn

# 3. 配置 Systemd
echo "🔧 配置 Systemd 服务..."
cp deployment/dsx-web.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable dsx-web.service

# 4. 启动服务
echo "✅ 启动服务..."
systemctl start dsx-web.service
sleep 2

if systemctl is-active --quiet dsx-web; then
    echo "✅ 服务运行成功"
else
    echo "❌ 服务启动失败，查看日志:"
    journalctl -u dsx-web -n 10
    exit 1
fi

# 5. 配置 Nginx
echo "📋 配置 Nginx..."
cp deployment/nginx.conf /www/server/nginx/conf/conf.d/dsx.conf
if /www/server/nginx/sbin/nginx -t 2>&1 | grep -q "successful"; then
    /www/server/nginx/sbin/nginx -s reload
    echo "✅ Nginx 配置成功"
else
    echo "⚠️  Nginx 配置异常，手动检查:"
    echo "   /www/server/nginx/sbin/nginx -t"
fi

echo ""
echo "=================================================="
echo "✅ 部署完成！"
echo ""
echo "🌐 访问地址:"
echo "   • 本地: http://127.0.0.1:8080"
echo "   • 局域网: http://$(hostname -I | awk '{print $1}')"
echo ""
echo "📊 常用命令:"
echo "   systemctl status dsx-web          # 查看状态"
echo "   systemctl restart dsx-web         # 重启"
echo "   journalctl -u dsx-web -f          # 查看日志"
echo "   /www/server/nginx/sbin/nginx -t   # 检查 Nginx"
echo "=================================================="
