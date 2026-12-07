#!/bin/bash
# DSX Web 宝塔部署快速参考
# 打印此文件查看所有常用命令

cat << 'EOF'

╔════════════════════════════════════════════════════════════════╗
║           🚀 DSX Web 宝塔部署 - 快速参考卡片                   ║
╚════════════════════════════════════════════════════════════════╝

📍 部署路径
  └─ /www/dsx_kit

🌐 访问地址
  ├─ 本地测试:        http://127.0.0.1:8080
  ├─ 局域网访问:       http://<服务器IP>
  └─ 公网访问:         http://dsx.yourdomain.com (需配置 DNS + SSL)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📖 快速开始（3 步）

  1️⃣  SSH 连接到服务器
      ssh root@<服务器IP>

  2️⃣  一键部署
      cd /www/dsx_kit
      sudo bash deployment/deploy.sh

  3️⃣  验证访问
      curl http://127.0.0.1:8080
      # 或浏览器打开: http://<服务器IP>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚙️  服务管理命令

  启动服务
    └─ sudo systemctl start dsx-web
       或 sudo bash deployment/startup.sh start

  停止服务
    └─ sudo systemctl stop dsx-web
       或 sudo bash deployment/startup.sh stop

  重启服务（部署新版本时用）
    └─ sudo systemctl restart dsx-web
       或 sudo bash deployment/startup.sh restart

  查看状态
    └─ sudo systemctl status dsx-web
       或 sudo bash deployment/startup.sh status

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 日志查看

  实时查看 Gunicorn 日志
    └─ tail -f /www/wwwlogs/dsx_gunicorn_error.log

  查看 systemd 日志（最后 50 行）
    └─ sudo journalctl -u dsx-web -n 50 --no-pager

  跟踪 systemd 日志（实时）
    └─ sudo journalctl -u dsx-web -f

  管理工具菜单
    └─ sudo bash deployment/manage.sh

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔍 故障排查

  检查服务状态
    └─ sudo systemctl status dsx-web

  检查进程
    └─ ps aux | grep gunicorn

  检查端口占用
    └─ netstat -tlnp | grep 8080

  Nginx 配置检查
    └─ /www/server/nginx/sbin/nginx -t

  健康检查
    └─ bash /www/dsx_kit/deployment/health-check.sh

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 性能调优

  查看 CPU 和内存使用
    └─ ps aux | grep gunicorn

  增加工作进程（编辑配置）
    └─ sudo nano /etc/systemd/system/dsx-web.service
    └─ 改 --workers 为 8（根据 CPU 核数调整）
    └─ sudo systemctl daemon-reload && sudo systemctl restart dsx-web

  查看缓存效率
    └─ tail -20 /www/wwwlogs/dsx_access.log | grep X-Cache

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔐 域名 + SSL 配置

  1. 添加 DNS A 记录
     └─ 域名服务商后台 → 添加 A 记录指向服务器 IP

  2. 在宝塔申请 SSL 证书
     └─ 宝塔面板 → 网站 → 选择网站 → SSL → Let's Encrypt 免费证书

  3. 验证 HTTPS
     └─ 浏览器访问 https://dsx.yourdomain.com

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📚 文档位置

  完整部署指南
    └─ /www/dsx_kit/deployment/DEPLOY_GUIDE.md

  部署文件清单
    └─ /www/dsx_kit/deployment/README.md

  环境变量配置
    └─ /www/dsx_kit/deployment/config.env

  Systemd 服务配置
    └─ /etc/systemd/system/dsx-web.service

  Nginx 反向代理配置
    └─ /www/server/nginx/conf/conf.d/dsx.conf

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔄 自动备份设置

  创建备份脚本
    └─ cat > /usr/local/bin/backup-dsx.sh << 'SCRIPT'
       #!/bin/bash
       BACKUP_DIR="/www/dsx_backup"
       mkdir -p "$BACKUP_DIR"
       tar -czf "$BACKUP_DIR/dsx_$(date +%Y%m%d_%H%M%S).tar.gz" /www/dsx_kit/
       find "$BACKUP_DIR" -name "dsx_*.tar.gz" -mtime +7 -delete
       SCRIPT

  添加到 crontab（每天凌晨 2 点备份）
    └─ (crontab -l 2>/dev/null; echo "0 2 * * * /usr/local/bin/backup-dsx.sh") | crontab -

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📱 监控告警设置

  编辑健康检查脚本
    └─ nano /www/dsx_kit/deployment/health-check.sh
    └─ 修改 ALERT_EMAIL 为你的邮箱

  添加到 crontab（每 5 分钟检查一次）
    └─ (crontab -l 2>/dev/null; echo "*/5 * * * * bash /www/dsx_kit/deployment/health-check.sh") | crontab -

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 部署完成检查清单

  [ ] 一键部署脚本执行完成
  [ ] systemctl status dsx-web 显示 active (running)
  [ ] curl http://127.0.0.1:8080 返回 HTML
  [ ] 浏览器可访问 http://<服务器IP>
  [ ] DNS 记录配置完成
  [ ] SSL 证书申请完成
  [ ] HTTPS 访问正常
  [ ] 备份脚本已添加到 crontab
  [ ] 健康检查已添加到 crontab
  [ ] 告警邮箱已配置

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 常见问题

  Q: 502 Bad Gateway 错误？
  A: sudo systemctl restart dsx-web
     查看日志: tail -20 /www/wwwlogs/dsx_gunicorn_error.log

  Q: 访问超时？
  A: 检查防火墙: sudo ufw allow 80/tcp
     检查 Nginx: /www/server/nginx/sbin/nginx -t

  Q: 内存占用过高？
  A: 减少工作进程数，改 --workers 为 2
     sudo systemctl daemon-reload && sudo systemctl restart dsx-web

  Q: DNS 不生效？
  A: 等待 10-15 分钟，或在本地 nslookup 检查

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎉 部署成功！祝使用愉快！

需要帮助？查看完整指南:
  cat /www/dsx_kit/deployment/DEPLOY_GUIDE.md

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EOF
