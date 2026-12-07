# DSX Web 部署文件清单

## 📂 部署目录结构

```
/www/dsx_kit/                          # 应用根目录
├── app.py                             # Flask 应用入口
├── dsx_api.py                         # API SDK（核心逻辑）
├── verify.py                          # 验证脚本
├── requirements.txt                   # Python 依赖
├── samples/                           # 样例数据
│   └── seed/                          # 离线种子
├── venv/                              # Python 虚拟环境（部署后自动创建）
│   ├── bin/
│   │   ├── python                     # Python 解释器
│   │   ├── pip                        # 包管理工具
│   │   └── gunicorn                   # WSGI 服务器
│   └── lib/
│       └── python3.10/site-packages/  # 已安装的包
└── deployment/                        # 部署配置文件
    ├── deploy.sh                      # 🌟 一键部署脚本（首先运行）
    ├── startup.sh                     # 启动/停止/重启脚本
    ├── manage.sh                      # 管理工具（查看日志、重启等）
    ├── health-check.sh                # 健康检查脚本
    ├── DEPLOY_GUIDE.md                # 📖 完整部署指南（必读）
    ├── dsx-web.service                # Systemd 服务配置
    ├── nginx.conf                     # Nginx 反向代理配置
    ├── supervisor.conf                # Supervisor 进程管理配置（可选）
    ├── config.env                     # 环境变量配置文件
    └── README.md                      # 本文件
```

---

## 🚀 快速开始

### 一键部署（推荐）

```bash
cd /www/dsx_kit
sudo bash deployment/deploy.sh
```

### 或手动部署

详见 [DEPLOY_GUIDE.md](./DEPLOY_GUIDE.md) 的「手动部署」章节。

---

## 📋 配置文件说明

| 文件 | 用途 | 编辑场景 |
|---|---|---|
| `dsx-web.service` | Systemd 服务管理 | 修改工作进程数、超时时间 |
| `nginx.conf` | Nginx 反向代理 | 修改域名、缓存策略、SSL 证书 |
| `supervisor.conf` | Supervisor 进程管理 | 若使用 Supervisor 而非 Systemd |
| `config.env` | 环境变量 | 修改日志目录、监听端口、告警邮箱 |

---

## 🔧 常用操作

### 启动/停止/重启

```bash
# 使用启动脚本（推荐）
sudo bash deployment/startup.sh start      # 启动
sudo bash deployment/startup.sh stop       # 停止
sudo bash deployment/startup.sh restart    # 重启
sudo bash deployment/startup.sh status     # 查看状态

# 或直接用 systemctl
sudo systemctl start dsx-web
sudo systemctl restart dsx-web
sudo systemctl status dsx-web
```

### 查看日志

```bash
# 实时查看日志
sudo bash deployment/manage.sh

# 或直接查看文件
tail -f /www/wwwlogs/dsx_gunicorn_error.log
journalctl -u dsx-web -f
```

### 健康检查

```bash
# 运行一次
bash deployment/health-check.sh

# 或添加到 crontab（每 5 分钟检查一次）
(crontab -l 2>/dev/null; echo "*/5 * * * * bash /www/dsx_kit/deployment/health-check.sh") | crontab -
```

---

## 📊 部署验证

部署后检查以下项：

```bash
# 1. 服务运行状态
systemctl status dsx-web
# 应该显示: active (running)

# 2. 进程数
ps aux | grep gunicorn | wc -l
# 应该 >= 4（取决于配置）

# 3. 端口监听
netstat -tlnp | grep 8080
# 应该显示: 127.0.0.1:8080

# 4. 应用响应
curl http://127.0.0.1:8080/
# 应该返回 HTML 页面

# 5. Nginx 状态
/www/server/nginx/sbin/nginx -t
# 应该显示: successful

# 6. 访问网站
# 浏览器打开: http://your-domain.com
```

---

## 🔄 更新应用

当需要更新 DSX Web 时：

```bash
# 1. 备份现有版本
cp -r /www/dsx_kit /www/dsx_kit.backup

# 2. 获取新版本文件
# 通过 git pull 或上传新文件

# 3. 安装新依赖（如有）
source /www/dsx_kit/venv/bin/activate
pip install -r requirements.txt --upgrade
deactivate

# 4. 重启应用
sudo systemctl restart dsx-web

# 5. 验证
curl http://127.0.0.1:8080/
```

---

## 🛡️ 安全建议

1. **限制访问**: 在宝塔面板或 Nginx 配置中限制 IP 访问
2. **定期备份**: 参考 DEPLOY_GUIDE.md 的备份章节
3. **更新依赖**: 定期运行 `pip list --outdated` 检查更新
4. **监控告警**: 配置邮件告警（编辑 `health-check.sh` 中的 ALERT_EMAIL）
5. **SSL 证书**: 使用 HTTPS，让 Let's Encrypt 自动续期

---

## 📞 故障排查

遇到问题？

1. **查看错误日志**  
   ```bash
   tail -20 /www/wwwlogs/dsx_gunicorn_error.log
   journalctl -u dsx-web -n 50
   ```

2. **运行健康检查**  
   ```bash
   bash deployment/health-check.sh
   ```

3. **检查 Nginx 配置**  
   ```bash
   /www/server/nginx/sbin/nginx -t
   ```

4. **参考完整指南**  
   查看 [DEPLOY_GUIDE.md](./DEPLOY_GUIDE.md) 的「故障排查」章节

---

## 📚 相关文件

- **[DEPLOY_GUIDE.md](./DEPLOY_GUIDE.md)** - 详细部署教程
- **[config.env](./config.env)** - 环境变量配置
- **[dsx-web.service](./dsx-web.service)** - Systemd 服务配置
- **[nginx.conf](./nginx.conf)** - Nginx 配置

---

## ✅ 部署检查清单

- [ ] 已运行一键部署脚本 `deploy.sh`
- [ ] 服务状态显示 `active (running)`
- [ ] 浏览器可访问 http://localhost:8080
- [ ] 配置了域名 DNS 记录
- [ ] 申请了 SSL 证书并启用 HTTPS
- [ ] 配置了备份策略
- [ ] 添加了健康检查 crontab
- [ ] 配置了告警邮箱

---

**部署完成后，你的 DSX Web 应用已在生产环境运行！🎉**
