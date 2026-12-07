# 📑 DSX Web 宝塔部署文档索引

> 快速找到你需要的文件和信息

---

## 🚀 我想快速部署

**从这里开始：**
1. 读 → [`DEPLOY_GUIDE.md`](#deploy_guideMD) 的「宝塔面板准备」部分
2. 运行 → `sudo bash deployment/deploy.sh`
3. 访问 → `http://<你的服务器IP>`

**预计时间：5 分钟**

---

## 📖 文档导航

### 总览文档

| 文件 | 用途 | 阅读时间 |
|---|---|---|
| **SUMMARY.md** ⭐ | 方案总结、对比、优化建议 | 5 分钟 |
| **DEPLOY_GUIDE.md** 📚 | 完整详细部署教程（强烈推荐） | 20 分钟 |
| **README.md** | 文件清单和常用操作 | 5 分钟 |
| **本文件** | 文档索引（你在看） | 2 分钟 |

### 快速参考

| 文件 | 用途 |
|---|---|
| **QUICKREF.sh** | 打印快速参考卡片：`bash QUICKREF.sh` |
| **config.env** | 所有环境变量配置 |

---

## 🔧 脚本使用指南

### 一键部署脚本
```bash
sudo bash deployment/deploy.sh
```
**作用**：自动完成全部部署（Python、依赖、Nginx、Systemd）  
**耗时**：2-3 分钟  
**适用**：初次部署

### 启动/停止脚本
```bash
# 查看状态
sudo bash deployment/startup.sh status

# 启动
sudo bash deployment/startup.sh start

# 停止
sudo bash deployment/startup.sh stop

# 重启
sudo bash deployment/startup.sh restart
```
**适用**：日常服务管理

### 管理工具
```bash
sudo bash deployment/manage.sh
```
**作用**：交互式菜单，查看日志、重启、监控等  
**适用**：运维人员、故障排查

### 健康检查脚本
```bash
bash deployment/health-check.sh
```
**作用**：检查服务、端口、资源使用、磁盘空间  
**使用**：一次性运行，或添加到 crontab  
```bash
# 加入 crontab（每 5 分钟检查）
(crontab -l 2>/dev/null; echo "*/5 * * * * bash /www/dsx_kit/deployment/health-check.sh") | crontab -
```

### 快速参考卡片
```bash
bash deployment/QUICKREF.sh
```
**作用**：打印所有常用命令快速查阅

---

## 📋 配置文件说明

### Systemd 服务配置
**文件**：`dsx-web.service`  
**位置**：`/etc/systemd/system/dsx-web.service`（部署后）  
**修改场景**：
- 增加工作进程数
- 修改超时时间
- 改变日志级别

**相关命令**：
```bash
sudo nano /etc/systemd/system/dsx-web.service  # 编辑
sudo systemctl daemon-reload                    # 重载配置
sudo systemctl restart dsx-web                  # 重启服务
```

### Nginx 反向代理配置
**文件**：`nginx.conf`  
**位置**：`/www/server/nginx/conf/conf.d/dsx.conf`（部署后）  
**修改场景**：
- 改域名
- 调缓存参数
- 配置 SSL 证书

**相关命令**：
```bash
sudo nano /www/server/nginx/conf/conf.d/dsx.conf  # 编辑
/www/server/nginx/sbin/nginx -t                    # 检查配置
/www/server/nginx/sbin/nginx -s reload             # 重载
```

### 环境变量配置
**文件**：`config.env`  
**用途**：记录所有配置参数  
**修改场景**：
- 改日志目录
- 改监听端口
- 配置告警邮箱

**使用**：
```bash
source /www/dsx_kit/deployment/config.env
```

### Supervisor 配置（可选）
**文件**：`supervisor.conf`  
**用途**：若不使用 Systemd，改用 Supervisor  
**部署**：
```bash
sudo cp deployment/supervisor.conf /etc/supervisor/conf.d/dsx-web.conf
supervisorctl reread && supervisorctl update
supervisorctl start dsx-web:*
```

---

## 🔍 场景指南

### 我想查看实时日志

```bash
# 方式 1：管理工具菜单
sudo bash deployment/manage.sh
# 选择 2) 查看实时日志

# 方式 2：直接查看
tail -f /www/wwwlogs/dsx_gunicorn_error.log

# 方式 3：systemd 日志
sudo journalctl -u dsx-web -f
```

### 我想重启应用（部署新版本）

```bash
# 方式 1：启动脚本
sudo bash deployment/startup.sh restart

# 方式 2：systemctl
sudo systemctl restart dsx-web

# 验证
curl http://127.0.0.1:8080
```

### 我想监控资源使用

```bash
# 一次检查
bash deployment/health-check.sh

# 定期检查（每 5 分钟）
(crontab -l 2>/dev/null; echo "*/5 * * * * bash /www/dsx_kit/deployment/health-check.sh") | crontab -

# 或使用管理菜单
sudo bash deployment/manage.sh → 1) 查看系统状态
```

### 我想配置域名 + HTTPS

**参考文档**：
- 完整指南：[DEPLOY_GUIDE.md → 域名与 SSL 配置](#)
- 快速步骤：
  1. DNS A 记录指向服务器 IP
  2. 宝塔面板 → 网站 → SSL → Let's Encrypt
  3. 等待 1-2 分钟申请完成
  4. 启用强制 HTTPS

### 我想优化性能

**参考文档**：
- 完整指南：[DEPLOY_GUIDE.md → 性能优化](#)
- 快速调整：
  1. 编辑 `/etc/systemd/system/dsx-web.service`
  2. 改 `--workers` 为 `2 × CPU核数`
  3. 重载：`sudo systemctl daemon-reload && restart dsx-web`

### 我遇到 502 Bad Gateway

**参考文档**：
- 完整指南：[DEPLOY_GUIDE.md → 故障排查 → 问题1](#)
- 快速检查：
  ```bash
  sudo systemctl status dsx-web
  tail -20 /www/wwwlogs/dsx_gunicorn_error.log
  ps aux | grep gunicorn
  ```

---

## 📊 命令快速查询

### 服务管理

| 功能 | 命令 |
|---|---|
| 查看状态 | `sudo systemctl status dsx-web` |
| 启动 | `sudo systemctl start dsx-web` |
| 停止 | `sudo systemctl stop dsx-web` |
| 重启 | `sudo systemctl restart dsx-web` |
| 查看日志 | `sudo journalctl -u dsx-web -f` |
| 开机自启 | `sudo systemctl enable dsx-web` |
| 禁用自启 | `sudo systemctl disable dsx-web` |

### Nginx 管理

| 功能 | 命令 |
|---|---|
| 检查配置 | `/www/server/nginx/sbin/nginx -t` |
| 重载配置 | `/www/server/nginx/sbin/nginx -s reload` |
| 停止 Nginx | `/www/server/nginx/sbin/nginx -s stop` |
| 查看进程 | `ps aux \| grep nginx` |

### 日志查看

| 日志 | 命令 |
|---|---|
| Gunicorn 错误 | `tail -f /www/wwwlogs/dsx_gunicorn_error.log` |
| Gunicorn 访问 | `tail -f /www/wwwlogs/dsx_gunicorn_access.log` |
| Nginx 错误 | `tail -f /www/wwwlogs/dsx_error.log` |
| Nginx 访问 | `tail -f /www/wwwlogs/dsx_access.log` |
| Systemd 日志 | `sudo journalctl -u dsx-web -f` |

### 诊断

| 功能 | 命令 |
|---|---|
| 检查进程 | `ps aux \| grep gunicorn` |
| 检查端口 | `netstat -tlnp \| grep 8080` |
| 检查连接 | `curl http://127.0.0.1:8080` |
| 健康检查 | `bash /www/dsx_kit/deployment/health-check.sh` |
| 资源监控 | `watch -n 1 'ps aux \| grep gunicorn'` |

---

## 📞 获取帮助

### 查看完整指南
```bash
cat /www/dsx_kit/deployment/DEPLOY_GUIDE.md
```

### 查看快速参考
```bash
bash /www/dsx_kit/deployment/QUICKREF.sh
```

### 查看本索引
```bash
cat /www/dsx_kit/deployment/INDEX.md
```

### 运行管理工具
```bash
sudo bash /www/dsx_kit/deployment/manage.sh
```

---

## ✅ 常见问题速查

| 问题 | 答案 | 位置 |
|---|---|---|
| 如何快速部署？ | 运行 `deploy.sh` | DEPLOY_GUIDE.md → 一键部署 |
| 如何查看日志？ | `tail -f /www/wwwlogs/...` 或用 manage.sh | 命令快速查询 |
| 如何重启应用？ | `sudo systemctl restart dsx-web` | 命令快速查询 |
| 如何配置 HTTPS？ | 宝塔面板 → 网站 → SSL | DEPLOY_GUIDE.md → 域名与SSL |
| 如何优化性能？ | 增加 workers 数 | DEPLOY_GUIDE.md → 性能优化 |
| 502 怎么办？ | 查看日志找原因 | DEPLOY_GUIDE.md → 故障排查 |
| 内存占用过高？ | 减少 workers 数 | DEPLOY_GUIDE.md → 故障排查 |

---

## 📚 文件列表

### 文档
- **INDEX.md** ← 你在这里
- **SUMMARY.md** - 方案总结
- **DEPLOY_GUIDE.md** - 完整部署教程
- **README.md** - 文件清单
- **QUICKREF.sh** - 快速参考卡片

### 脚本
- **deploy.sh** - 一键部署 ⭐
- **startup.sh** - 启动/停止/重启
- **manage.sh** - 管理工具
- **health-check.sh** - 健康检查

### 配置
- **dsx-web.service** - Systemd 服务
- **nginx.conf** - Nginx 反向代理
- **supervisor.conf** - Supervisor（可选）
- **config.env** - 环境变量

---

## 🎯 下一步

1. **阅读 SUMMARY.md** - 了解整体方案（5 分钟）
2. **阅读 DEPLOY_GUIDE.md** - 准备部署（10 分钟）
3. **运行 deploy.sh** - 自动部署（3 分钟）
4. **验证访问** - 浏览器打开 http://服务器IP
5. **配置域名 + HTTPS** - 宝塔面板操作（15 分钟）
6. **设置监控告警** - 加入 crontab（5 分钟）

---

**祝部署顺利！🚀**

有问题？查看本索引找到相关文档！
