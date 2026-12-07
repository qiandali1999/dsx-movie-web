#!/bin/bash
# DSX Web 健康检查和告警脚本
# 用法: bash health-check.sh
# Crontab: */5 * * * * bash /www/dsx_kit/deployment/health-check.sh

DEPLOY_PATH="/www/dsx_kit"
LOG_DIR="/www/wwwlogs"
ALERT_EMAIL="admin@example.com"  # 修改为你的邮箱
ALERT_THRESHOLD_CPU=80
ALERT_THRESHOLD_MEM=80
ALERT_FILE="/tmp/dsx_alert_$(date +%Y%m%d).log"

# 检查函数
check_service() {
    if systemctl is-active --quiet dsx-web; then
        return 0
    else
        return 1
    fi
}

check_port() {
    netstat -tlnp 2>/dev/null | grep -q ":8080 " && return 0 || return 1
}

check_http() {
    response=$(curl -s -w "\n%{http_code}" http://127.0.0.1:8080/ 2>/dev/null | tail -1)
    [ "$response" = "200" ] && return 0 || return 1
}

check_disk() {
    usage=$(df "$DEPLOY_PATH" | awk 'NR==2 {print $5}' | sed 's/%//')
    [ "$usage" -lt 90 ] && return 0 || return 1
}

get_cpu_usage() {
    ps aux | grep "[g]unicorn" | awk '{sum+=$3} END {print int(sum)}'
}

get_mem_usage() {
    ps aux | grep "[g]unicorn" | awk '{sum+=$6} END {print int(sum/1024)}'
}

send_alert() {
    local msg="$1"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $msg" >> "$ALERT_FILE"

    # 可选：发送邮件告警
    # echo "DSX Alert: $msg" | mail -s "DSX Web 告警" "$ALERT_EMAIL"

    echo "⚠️  已记录告警: $msg"
}

# 主检查逻辑
main() {
    echo "🏥 DSX Web 健康检查 - $(date '+%Y-%m-%d %H:%M:%S')"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # 1. 服务状态
    if check_service; then
        echo "✅ 服务状态: 运行中"
    else
        echo "❌ 服务状态: 已停止"
        send_alert "服务已停止，正在尝试自动重启..."
        systemctl restart dsx-web
        sleep 2
        if check_service; then
            echo "✅ 服务已自动重启"
        else
            send_alert "服务重启失败!"
            exit 1
        fi
    fi

    # 2. 端口检查
    if check_port; then
        echo "✅ 端口监听: 127.0.0.1:8080"
    else
        echo "❌ 端口未监听"
        send_alert "端口 8080 未监听!"
    fi

    # 3. HTTP 响应
    if check_http; then
        echo "✅ HTTP 响应: OK"
    else
        echo "❌ HTTP 响应: 失败"
        send_alert "HTTP 响应失败!"
    fi

    # 4. 磁盘空间
    if check_disk; then
        usage=$(df "$DEPLOY_PATH" | awk 'NR==2 {print $5}')
        echo "✅ 磁盘空间: $usage 已用"
    else
        usage=$(df "$DEPLOY_PATH" | awk 'NR==2 {print $5}')
        echo "❌ 磁盘空间: $usage 已用（危险！）"
        send_alert "磁盘空间不足（$usage）"
    fi

    # 5. 资源使用
    cpu=$(get_cpu_usage)
    mem=$(get_mem_usage)
    echo "📊 资源使用: CPU ${cpu}% / 内存 ${mem}M"

    if [ "$cpu" -gt "$ALERT_THRESHOLD_CPU" ]; then
        send_alert "CPU 使用率过高: ${cpu}%"
    fi

    if [ "$mem" -gt "$ALERT_THRESHOLD_MEM" ]; then
        send_alert "内存使用率过高: ${mem}M"
    fi

    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "✅ 检查完成"
}

main
