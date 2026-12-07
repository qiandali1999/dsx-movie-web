#!/bin/bash
# DSX Web 一键部署脚本
# 使用: bash deploy.sh

set -e

DEPLOY_USER="www-data"
DEPLOY_PATH="/www/dsx_kit"
VENV_PATH="$DEPLOY_PATH/venv"
LOG_DIR="/www/wwwlogs"

echo "🚀 DSX Web 自动部署脚本"
echo "================================================"

# 检查权限
if [ "$EUID" -ne 0 ]; then
    echo "❌ 需要 root 权限。请用 sudo bash deploy.sh"
    exit 1
fi

# 1. 创建部署目录
echo "📁 创建部署目录..."
mkdir -p "$DEPLOY_PATH" "$LOG_DIR"
chown -R $DEPLOY_USER:$DEPLOY_USER "$DEPLOY_PATH" "$LOG_DIR"

# 2. 复制文件
echo "📄 复制应用文件..."
cp -r dsx_kit/* "$DEPLOY_PATH/"
chown -R $DEPLOY_USER:$DEPLOY_USER "$DEPLOY_PATH"

# 3. 创建虚拟环境
echo "🐍 创建 Python 虚拟环境..."
python3 -m venv "$VENV_PATH" || python -m venv "$VENV_PATH"
chown -R $DEPLOY_USER:$DEPLOY_USER "$VENV_PATH"

# 4. 安装依赖
echo "📦 安装依赖包..."
"$VENV_PATH/bin/pip" install --upgrade pip setuptools wheel -q
"$VENV_PATH/bin/pip" install -r "$DEPLOY_PATH/requirements.txt" gunicorn -q

# 5. 验证应用
echo "🧪 验证应用..."
cd "$DEPLOY_PATH"
"$VENV_PATH/bin/python" verify.py 2>&1 | head -20 || echo "⚠️  验证脚本有异常（可能因网络），继续部署..."

# 6. 配置 Nginx（如果使用）
echo "⚙️  配置 Nginx..."
cp deployment/nginx.conf /www/server/nginx/conf/conf.d/dsx.conf
/www/server/nginx/sbin/nginx -t && /www/server/nginx/sbin/nginx -s reload && echo "✅ Nginx 重载成功" || echo "⚠️  Nginx 配置检查失败"

# 7. 配置 Systemd（推荐）
echo "🔧 配置 systemd 服务..."
cp deployment/dsx-web.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable dsx-web.service
systemctl restart dsx-web.service
sleep 2
systemctl status dsx-web.service --no-pager || echo "⚠️  服务启动有异常"

# 8. 或配置 Supervisor（备选）
# echo "📋 配置 Supervisor..."
# cp deployment/supervisor.conf /etc/supervisor/conf.d/dsx-web.conf
# supervisorctl reread && supervisorctl update && supervisorctl restart dsx-web:*

echo ""
echo "================================================"
echo "✅ 部署完成！"
echo ""
echo "📍 访问地址: http://$(hostname -I | awk '{print $1}'):80"
echo "📊 应用地址: http://127.0.0.1:8080"
echo "📋 日志位置:"
echo "   - Gunicorn: /www/wwwlogs/dsx_gunicorn_*.log"
echo "   - Nginx:    /www/wwwlogs/dsx_*.log"
echo ""
echo "🔗 常用命令:"
echo "   systemctl status dsx-web          # 查看状态"
echo "   systemctl restart dsx-web         # 重启应用"
echo "   journalctl -u dsx-web -f          # 查看日志"
echo "   ps aux | grep gunicorn            # 检查进程"
echo "================================================"
