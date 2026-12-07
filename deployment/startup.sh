#!/bin/bash
# DSX Web 快速启动脚本
# 用法: bash startup.sh [start|stop|restart|status]

set -e

DEPLOY_PATH="/www/dsx_kit"
VENV_PATH="$DEPLOY_PATH/venv"
SERVICE_NAME="dsx-web"
LOG_DIR="/www/wwwlogs"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warn() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# 检查权限
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "需要 root 权限。请运行: sudo bash startup.sh"
        exit 1
    fi
}

# 启动
start_service() {
    print_info "启动 $SERVICE_NAME..."

    if systemctl is-active --quiet $SERVICE_NAME; then
        print_warn "服务已在运行"
        return
    fi

    systemctl start $SERVICE_NAME
    sleep 1

    if systemctl is-active --quiet $SERVICE_NAME; then
        print_success "服务已启动"
        show_info
    else
        print_error "启动失败，查看日志:"
        journalctl -u $SERVICE_NAME -n 20 --no-pager
        exit 1
    fi
}

# 停止
stop_service() {
    print_info "停止 $SERVICE_NAME..."

    if ! systemctl is-active --quiet $SERVICE_NAME; then
        print_warn "服务未运行"
        return
    fi

    systemctl stop $SERVICE_NAME
    sleep 1

    if ! systemctl is-active --quiet $SERVICE_NAME; then
        print_success "服务已停止"
    else
        print_warn "停止超时，强制终止..."
        killall gunicorn 2>/dev/null || true
        sleep 1
        print_success "服务已停止"
    fi
}

# 重启
restart_service() {
    print_info "重启 $SERVICE_NAME..."
    stop_service
    sleep 1
    start_service
}

# 状态
show_status() {
    if systemctl is-active --quiet $SERVICE_NAME; then
        print_success "$SERVICE_NAME 正在运行"
    else
        print_error "$SERVICE_NAME 已停止"
        return 1
    fi
}

# 显示信息
show_info() {
    echo ""
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}📊 服务信息${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    # 进程信息
    ps_info=$(ps aux | grep "[g]unicorn" | awk 'NR==1 {print "进程数: " NR ", 内存: " $6/1024 "M"}')
    echo -e "🔧 $ps_info"

    # 端口信息
    port_info=$(netstat -tlnp 2>/dev/null | grep 8080 | awk '{print $4}')
    if [ -n "$port_info" ]; then
        echo -e "🌐 监听地址: $port_info"
    fi

    # 访问地址
    echo -e "🔗 访问地址:"
    echo -e "   • 本地: ${GREEN}http://127.0.0.1:8080${NC}"
    echo -e "   • 局域网: ${GREEN}http://\$(hostname -I | awk '{print \$1}')${NC}"
    echo -e "   • 公网: ${GREEN}http://your-domain.com${NC}"

    # 日志位置
    echo -e "📋 日志位置:"
    echo -e "   • Gunicorn: $LOG_DIR/dsx_gunicorn_*.log"
    echo -e "   • Nginx: $LOG_DIR/dsx_*.log"

    # 管理命令
    echo -e "⚙️  管理命令:"
    echo -e "   systemctl status $SERVICE_NAME          查看状态"
    echo -e "   systemctl restart $SERVICE_NAME         重启服务"
    echo -e "   journalctl -u $SERVICE_NAME -f          查看日志"
    echo -e "   bash deployment/manage.sh                管理工具"

    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
}

# 主函数
main() {
    check_root

    case "${1:-status}" in
        start)
            start_service
            ;;
        stop)
            stop_service
            ;;
        restart)
            restart_service
            ;;
        status)
            show_status && show_info
            ;;
        *)
            echo "用法: $0 {start|stop|restart|status}"
            echo ""
            echo "示例:"
            echo "  sudo bash $0 start       # 启动服务"
            echo "  sudo bash $0 stop        # 停止服务"
            echo "  sudo bash $0 restart     # 重启服务"
            echo "  sudo bash $0 status      # 查看状态"
            exit 1
            ;;
    esac
}

main "$@"
