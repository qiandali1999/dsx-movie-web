#!/bin/bash
# DSX Web 监控和管理脚本

DEPLOY_PATH="/www/dsx_kit"
LOG_DIR="/www/wwwlogs"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

show_status() {
    echo -e "\n${YELLOW}📊 系统状态${NC}"
    echo "================================================"

    # 检查服务状态
    echo -e "\n1️⃣  Systemd 服务:"
    systemctl is-active dsx-web >/dev/null && \
        echo -e "${GREEN}✓${NC} dsx-web 运行中" || \
        echo -e "${RED}✗${NC} dsx-web 已停止"

    # 检查进程
    echo -e "\n2️⃣  进程状态:"
    ps aux | grep "[g]unicorn" | wc -l | xargs echo "   Gunicorn 进程数:"

    # 检查端口
    echo -e "\n3️⃣  端口占用:"
    netstat -tlnp 2>/dev/null | grep -E ":(8080|8081|80) " || echo "   未发现占用"

    # 最近错误
    echo -e "\n4️⃣  最近错误（最后 5 行）:"
    tail -5 "$LOG_DIR/dsx_gunicorn_error.log" 2>/dev/null || echo "   无错误日志"
}

show_logs() {
    echo -e "\n${YELLOW}📋 实时日志${NC}"
    echo "选择日志文件:"
    echo "1) Gunicorn 访问日志"
    echo "2) Gunicorn 错误日志"
    echo "3) Nginx 访问日志"
    echo "4) Nginx 错误日志"
    read -p "选择 [1-4]: " choice

    case $choice in
        1) tail -f "$LOG_DIR/dsx_gunicorn_access.log" ;;
        2) tail -f "$LOG_DIR/dsx_gunicorn_error.log" ;;
        3) tail -f "$LOG_DIR/dsx_access.log" ;;
        4) tail -f "$LOG_DIR/dsx_error.log" ;;
        *) echo "无效选择" ;;
    esac
}

restart_app() {
    echo -e "\n${YELLOW}🔄 重启应用...${NC}"
    systemctl restart dsx-web
    sleep 2
    if systemctl is-active dsx-web >/dev/null; then
        echo -e "${GREEN}✓ 重启成功${NC}"
    else
        echo -e "${RED}✗ 重启失败${NC}"
        journalctl -u dsx-web -n 20
    fi
}

update_app() {
    echo -e "\n${YELLOW}📦 更新应用${NC}"
    echo "上传新文件到 $DEPLOY_PATH，然后运行:"
    echo "sudo systemctl restart dsx-web"
}

check_health() {
    echo -e "\n${YELLOW}🏥 健康检查${NC}"

    # 检查 Nginx
    echo -n "Nginx: "
    /www/server/nginx/sbin/nginx -t >/dev/null 2>&1 && echo -e "${GREEN}✓ OK${NC}" || echo -e "${RED}✗ FAIL${NC}"

    # 检查应用响应
    echo -n "应用响应: "
    response=$(curl -s -w "\n%{http_code}" http://127.0.0.1:8080/ 2>/dev/null | tail -1)
    [ "$response" = "200" ] && echo -e "${GREEN}✓ OK${NC}" || echo -e "${RED}✗ HTTP $response${NC}"

    # 检查磁盘空间
    echo -n "磁盘空间: "
    usage=$(df "$DEPLOY_PATH" | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$usage" -lt 80 ]; then
        echo -e "${GREEN}✓ ${usage}%${NC}"
    else
        echo -e "${RED}✗ ${usage}%（接近满）${NC}"
    fi
}

show_menu() {
    echo -e "\n${YELLOW}DSX Web 管理工具${NC}"
    echo "================================================"
    echo "1) 查看系统状态"
    echo "2) 查看实时日志"
    echo "3) 重启应用"
    echo "4) 更新应用"
    echo "5) 健康检查"
    echo "6) 查看详细配置"
    echo "0) 退出"
    echo "================================================"
    read -p "请选择 [0-6]: " choice

    case $choice in
        1) show_status ;;
        2) show_logs ;;
        3) restart_app ;;
        4) update_app ;;
        5) check_health ;;
        6) echo "部署路径: $DEPLOY_PATH" && ls -lh "$DEPLOY_PATH"/ ;;
        0) exit 0 ;;
        *) echo "无效选择" ;;
    esac
}

# 主循环
while true; do
    show_menu
    read -p "按 Enter 继续..."
done
