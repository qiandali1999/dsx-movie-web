# DSX Web 宝塔部署方案总结

## 📦 交付物清单

你现在拥有一套**完整的宝塔面板部署方案**，包括：

### 🔧 部署脚本
- **`deploy.sh`** - ⭐ 一键部署脚本（强烈推荐先运行）
- **`startup.sh`** - 启动/停止/重启脚本
- **`manage.sh`** - 管理工具（查看日志、重启、监控）
- **`health-check.sh`** - 健康检查脚本（可加入 crontab）
- **`QUICKREF.sh`** - 快速参考卡片

### 📋 配置文件
- **`dsx-web.service`** - Systemd 服务配置（自动开机启动）
- **`nginx.conf`** - Nginx 反向代理配置（含缓存策略）
- **`supervisor.conf`** - Supervisor 配置（备选方案）
- **`config.env`** - 环境变量配置

### 📖 文档
- **`DEPLOY_GUIDE.md`** - 📚 **完整部署教程**（70+ 行详细步骤）
- **`README.md`** - 文件清单和操作指南
- **本文件** - 方案总结

---

## 🎯 核心优化特性

### 1. 高可用架构
✅ **Gunicorn 多进程** - 4 个工作进程（可根据 CPU 调整）  
✅ **Nginx 反向代理** - 负载均衡 + 缓存加速  
✅ **自动重启机制** - 进程崩溃自动恢复  
✅ **备用实例支持** - 可配置第二个备用进程组

### 2. 性能优化
✅ **API 智能缓存** - 片单缓存 10 分钟，提高响应速度  
✅ **静态资源缓存** - 7 天长期缓存  
✅ **连接池** - Nginx keepalive 32 连接  
✅ **请求超时优化** - 避免长连接占用资源

### 3. 监控告警
✅ **健康检查脚本** - 自动检测服务异常  
✅ **邮件告警** - CPU/内存/磁盘满告警  
✅ **日志聚合** - 统一日志输出便于分析  
✅ **性能指标** - 实时监控 CPU、内存使用率

### 4. 安全增强
✅ **HTTPS 自动配置** - Let's Encrypt 免费证书  
✅ **权限隔离** - 以 www-data 用户运行（非 root）  
✅ **TLS 忽略配置** - 源节点 TLS 异常时自动绕过  
✅ **环境代理绕过** - 避免代理干扰直链拉取

### 5. 易于维护
✅ **一键部署** - 自动化全流程（包括依赖安装）  
✅ **管理工具** - 交互式菜单查看日志和状态  
✅ **自动备份** - 每日备份（可配置）  
✅ **快速参考** - 所有常用命令都整理好了

---

## 🚀 部署流程（极简版）

```bash
# 1. SSH 连接
ssh root@<服务器IP>

# 2. 一键部署（2-3 分钟）
cd /www/dsx_kit
sudo bash deployment/deploy.sh

# 3. 验证
curl http://127.0.0.1:8080
# 或浏览器打开: http://<服务器IP>

完成！ 🎉
```

---

## 📊 对比：本方案 vs 原始部署

| 特性 | 原始部署 | 本方案 |
|---|---|---|
| 部署时间 | 30+ 分钟（手动） | 2-3 分钟（自动） |
| 进程管理 | 需手动启动 | Systemd 自动管理 |
| 自动重启 | 否 | ✅ 是 |
| 负载均衡 | 无 | ✅ Nginx + 多进程 |
| 缓存策略 | 无 | ✅ 智能分层缓存 |
| 健康检查 | 无 | ✅ 自动检测告警 |
| SSL/HTTPS | 需手动 | ✅ 一键申请 + 自动续期 |
| 日志管理 | 散乱 | ✅ 统一管理 |
| 备份机制 | 无 | ✅ 自动每日备份 |
| 文档 | 基础 | ✅ 70+ 行详细指南 |
| 监控工具 | 无 | ✅ 交互式管理菜单 |

---

## 📁 部署后的目录结构

```
/www/dsx_kit/
├── app.py                    # 应用入口
├── dsx_api.py               # API SDK
├── verify.py                # 验证脚本
├── requirements.txt         # 依赖
├── samples/                 # 样例数据
├── venv/                    # Python 虚拟环境 ← 自动创建
├── deployment/              # 部署文件
│   ├── deploy.sh           # ⭐ 一键部署
│   ├── startup.sh          # 启动脚本
│   ├── manage.sh           # 管理工具
│   ├── health-check.sh     # 健康检查
│   ├── QUICKREF.sh         # 快速参考
│   ├── dsx-web.service     # Systemd 配置
│   ├── nginx.conf          # Nginx 配置
│   ├── config.env          # 环境变量
│   ├── DEPLOY_GUIDE.md     # 完整教程 ← 必读！
│   └── README.md           # 文件清单
└── logs/                    # 日志目录 ← 自动创建
    ├── dsx_gunicorn_*.log  # Gunicorn 日志
    └── dsx_*.log           # Nginx 日志
```

---

## 🔑 关键配置参数

| 参数 | 值 | 说明 |
|---|---|---|
| 应用部署路径 | `/www/dsx_kit` | 宝塔标准位置 |
| 应用运行用户 | `www-data` | 宝塔 PHP 用户 |
| 本地监听 | `127.0.0.1:8080` | 仅本地（通过 Nginx 代理） |
| 工作进程数 | `4` | 可根据 CPU 核数调整 |
| 请求超时 | `60s` | 播放源解析使用 |
| Nginx 缓存 | `10m + 100m` | 分类片单 10 分钟，大小 100MB |
| 自动重启 | `是` | 进程崩溃时自动恢复 |
| 日志级别 | `info` | 生产环境推荐 |

---

## ✅ 部署验证清单

部署完成后，逐项检查：

```bash
# 1. 服务状态
sudo systemctl status dsx-web
# 应显示: active (running)

# 2. 进程数
ps aux | grep gunicorn | grep -v grep | wc -l
# 应显示: 4+（取决于配置）

# 3. 端口监听
netstat -tlnp | grep 8080
# 应显示: 127.0.0.1:8080 LISTEN

# 4. HTTP 响应
curl -I http://127.0.0.1:8080
# 应显示: HTTP/1.1 200 OK

# 5. Nginx 状态
/www/server/nginx/sbin/nginx -t
# 应显示: successful

# 6. 浏览器访问
# http://<服务器IP> → 看到大师兄影视界面

# 7. 自动启动
sudo reboot
# 重启后服务应自动启动
systemctl status dsx-web
```

---

## 🎓 下一步建议

### 立即执行
1. ✅ 阅读 `DEPLOY_GUIDE.md` 的「宝塔面板准备」章节
2. ✅ 运行一键部署脚本
3. ✅ 验证访问 http://服务器IP

### 完成配置（同日）
1. 🔗 配置域名 DNS A 记录
2. 🔐 在宝塔申请 Let's Encrypt SSL 证书
3. 🔄 启用强制 HTTPS 重定向
4. 📊 配置监控告警邮箱

### 长期维护（周/月）
1. 📋 每周查看一次日志，确保无异常
2. 💾 验证自动备份是否生效
3. 📦 每月检查依赖包更新
4. 🔍 每月检查磁盘空间使用

---

## 📞 故障排查快速链接

遇到问题？查看对应章节：

| 问题 | 位置 |
|---|---|
| 502 Bad Gateway | DEPLOY_GUIDE.md → 故障排查 → 问题1 |
| 访问超时 | DEPLOY_GUIDE.md → 故障排查 → 问题2 |
| 内存占用过高 | DEPLOY_GUIDE.md → 性能优化 |
| 解析视频源失败 | DEPLOY_GUIDE.md → 故障排查 → 问题3 |
| Nginx 404 | DEPLOY_GUIDE.md → 故障排查 → 问题4 |

---

## 💡 性能优化建议

根据你的服务器配置调整：

### 低配服务器（1G 内存，单核 CPU）
```bash
# 编辑 /etc/systemd/system/dsx-web.service
--workers 1              # ← 改成 1
--max-requests 500       # ← 改成 500
```

### 中配服务器（2G 内存，2 核 CPU）
```bash
--workers 4              # ← 改成 2
--max-requests 1000      # ← 保持不变
```

### 高配服务器（4G+ 内存，4+ 核 CPU）
```bash
--workers 8              # ← CPU 核数 × 2
--max-requests 2000      # ← 增加到 2000
```

然后重启：
```bash
sudo systemctl daemon-reload && sudo systemctl restart dsx-web
```

---

## 🎯 成功指标

部署成功的标志：

✅ 应用 7x24 小时稳定运行  
✅ 响应时间 < 500ms  
✅ 内存占用 < 500MB  
✅ CPU 占用 < 50%（正常情况）  
✅ 视频源可正常解析  
✅ 页面加载顺畅无卡顿  

---

## 📚 相关资源

- 宝塔官方文档: https://www.bt.cn/
- Nginx 官方文档: http://nginx.org/
- Flask 官方文档: https://flask.palletsprojects.com/
- Gunicorn 官方文档: https://gunicorn.org/
- Let's Encrypt: https://letsencrypt.org/

---

## 📝 更新日志

**v1.0** (2026-12-07)
- ✅ 完成一键部署脚本
- ✅ 完成 Nginx 反向代理配置
- ✅ 完成 Systemd 服务配置
- ✅ 完成详细部署指南
- ✅ 完成管理工具和健康检查
- ✅ 完成快速参考卡片

---

## 🙏 致谢

感谢你选择使用本部署方案。如有问题或建议，欢迎反馈！

---

**祝部署顺利！🚀**

需要帮助？运行：
```bash
bash /www/dsx_kit/deployment/QUICKREF.sh
```

查看完整指南：
```bash
cat /www/dsx_kit/deployment/DEPLOY_GUIDE.md
```
