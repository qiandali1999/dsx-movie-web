#!/bin/bash

#######################################################
# 钱大力影视系统 - Linux一键安装脚本
# 支持系统: Ubuntu/Debian/CentOS/RHEL
# 项目地址: https://github.com/qiandali1999/dsx-movie-web
#######################################################

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置变量
PROJECT_NAME="dsx-movie-web"
REPO_URL="https://github.com/qiandali1999/dsx-movie-web.git"
INSTALL_DIR="/opt/$PROJECT_NAME"
SERVICE_NAME="dsx-movie"
DEFAULT_PORT=8080
DEFAULT_BIND="0.0.0.0"

# 打印函数
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}\n"
}

# 检查是否以root权限运行
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "请使用root权限运行此脚本"
        echo "使用命令: sudo bash install.sh"
        exit 1
    fi
}

# 检测操作系统
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$ID
        OS_VERSION=$VERSION_ID
    else
        print_error "无法检测操作系统类型"
        exit 1
    fi

    print_info "检测到操作系统: $OS $OS_VERSION"
}

# 安装系统依赖
install_dependencies() {
    print_header "安装系统依赖"

    case $OS in
        ubuntu|debian)
            print_info "更新apt包列表..."
            apt-get update -qq

            print_info "安装Python3和相关工具..."
            apt-get install -y python3 python3-pip python3-venv git curl wget
            ;;

        centos|rhel|fedora|opencloudos|rocky|alma|anolis)
            print_info "安装Python3和相关工具..."
            yum install -y python3 python3-pip git curl wget
            ;;

        *)
            print_error "不支持的操作系统: $OS"
            print_info "支持的系统: Ubuntu, Debian, CentOS, RHEL, Fedora, OpenCloudOS, Rocky, Alma, Anolis"
            exit 1
            ;;
    esac

    # 验证Python版本
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
    print_success "Python版本: $(python3 --version)"

    # 检查Python版本是否 >= 3.6（使用整数比较更可靠）
    PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
    PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

    if [ "$PYTHON_MAJOR" -lt 3 ]; then
        print_error "Python版本过低，需要 >= 3.6，当前版本: $PYTHON_VERSION"
        exit 1
    fi

    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 6 ]; then
        print_error "Python版本过低，需要 >= 3.6，当前版本: $PYTHON_VERSION"
        exit 1
    fi
}

# 克隆或更新项目
setup_project() {
    print_header "设置项目"

    if [ -d "$INSTALL_DIR" ]; then
        print_warning "项目目录已存在，拉取最新代码..."
        cd "$INSTALL_DIR"
        git fetch origin
        git checkout ui-redesign
        git pull origin ui-redesign
    else
        print_info "克隆项目到 $INSTALL_DIR ..."
        git clone -b ui-redesign "$REPO_URL" "$INSTALL_DIR"
        cd "$INSTALL_DIR"
    fi

    print_success "项目代码已就绪"
}

# 安装Python依赖
install_python_deps() {
    print_header "安装Python依赖"

    cd "$INSTALL_DIR"

    # 升级pip
    print_info "升级pip..."
    python3 -m pip install --upgrade pip -q

    # 安装项目依赖
    print_info "安装项目依赖..."
    python3 -m pip install Flask cryptography -q

    print_success "Python依赖安装完成"
}

# 创建systemd服务
create_systemd_service() {
    print_header "配置systemd服务"

    SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

    cat > "$SERVICE_FILE" << EOF
[Unit]
Description=钱大力影视系统
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PORT=$DEFAULT_PORT"
Environment="BIND=$DEFAULT_BIND"
ExecStart=/usr/bin/python3 $INSTALL_DIR/app.py
Restart=on-failure
RestartSec=5s

[Install]
WantedBy=multi-user.target
EOF

    # 重新加载systemd
    systemctl daemon-reload

    print_success "systemd服务已创建: ${SERVICE_NAME}.service"
}

# 配置防火墙（如果有）
configure_firewall() {
    print_header "配置防火墙"

    # 检查firewalld
    if command -v firewall-cmd &> /dev/null; then
        if systemctl is-active --quiet firewalld; then
            print_info "检测到firewalld，开放端口 $DEFAULT_PORT ..."
            firewall-cmd --permanent --add-port=${DEFAULT_PORT}/tcp
            firewall-cmd --reload
            print_success "防火墙规则已添加"
        fi
    fi

    # 检查ufw
    if command -v ufw &> /dev/null; then
        if ufw status | grep -q "Status: active"; then
            print_info "检测到ufw，开放端口 $DEFAULT_PORT ..."
            ufw allow ${DEFAULT_PORT}/tcp
            print_success "防火墙规则已添加"
        fi
    fi
}

# 显示使用说明
show_usage() {
    print_header "安装完成！"

    # 获取服务器IP
    SERVER_IP=$(hostname -I | awk '{print $1}')
    if [ -z "$SERVER_IP" ]; then
        SERVER_IP="YOUR_SERVER_IP"
    fi

    echo -e "${GREEN}✅ 钱大力影视系统已成功安装！${NC}\n"

    echo -e "${BLUE}📦 项目目录:${NC} $INSTALL_DIR"
    echo -e "${BLUE}🌐 访问地址:${NC} http://${SERVER_IP}:${DEFAULT_PORT}"
    echo -e "${BLUE}🔧 服务名称:${NC} ${SERVICE_NAME}\n"

    echo -e "${YELLOW}📝 服务管理命令:${NC}"
    echo -e "  启动服务: ${GREEN}systemctl start ${SERVICE_NAME}${NC}"
    echo -e "  停止服务: ${GREEN}systemctl stop ${SERVICE_NAME}${NC}"
    echo -e "  重启服务: ${GREEN}systemctl restart ${SERVICE_NAME}${NC}"
    echo -e "  查看状态: ${GREEN}systemctl status ${SERVICE_NAME}${NC}"
    echo -e "  查看日志: ${GREEN}journalctl -u ${SERVICE_NAME} -f${NC}"
    echo -e "  开机自启: ${GREEN}systemctl enable ${SERVICE_NAME}${NC}\n"

    echo -e "${YELLOW}🚀 快速启动:${NC}"
    echo -e "  ${GREEN}systemctl start ${SERVICE_NAME}${NC}\n"

    echo -e "${YELLOW}📚 更多信息:${NC}"
    echo -e "  项目地址: https://github.com/qiandali1999/dsx-movie-web"
    echo -e "  诊断工具: cd $INSTALL_DIR && python3 test_resolve.py\n"

    echo -e "${BLUE}💡 提示:${NC}"
    echo -e "  - 播放源诊断: 运行 test_resolve.py 检查所有播放源状态"
    echo -e "  - 修改端口: 编辑 $SERVICE_FILE，修改PORT环境变量"
    echo -e "  - 修改绑定地址: 编辑 $SERVICE_FILE，修改BIND环境变量\n"
}

# 主函数
main() {
    clear
    print_header "钱大力影视系统 - Linux一键安装脚本"

    # 检查root权限
    check_root

    # 检测操作系统
    detect_os

    # 安装系统依赖
    install_dependencies

    # 设置项目
    setup_project

    # 安装Python依赖
    install_python_deps

    # 创建systemd服务
    create_systemd_service

    # 配置防火墙
    configure_firewall

    # 显示使用说明
    show_usage

    # 询问是否立即启动
    echo -e "${YELLOW}是否立即启动服务? (y/n)${NC} "
    read -r START_NOW

    if [ "$START_NOW" = "y" ] || [ "$START_NOW" = "Y" ]; then
        print_info "启动服务..."
        systemctl start ${SERVICE_NAME}
        sleep 2

        if systemctl is-active --quiet ${SERVICE_NAME}; then
            print_success "服务启动成功！"
            SERVER_IP=$(hostname -I | awk '{print $1}')
            echo -e "\n${GREEN}🎉 现在可以访问: http://${SERVER_IP}:${DEFAULT_PORT}${NC}\n"
        else
            print_error "服务启动失败，请查看日志:"
            echo "journalctl -u ${SERVICE_NAME} -n 50"
        fi
    else
        print_info "跳过自动启动，使用以下命令手动启动:"
        echo -e "${GREEN}systemctl start ${SERVICE_NAME}${NC}"
    fi
}

# 运行主函数
main
