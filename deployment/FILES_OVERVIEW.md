# 📁 部署文件总览

## 🎯 直连模式部署方案

你的 DSX Web 已为**直连模式**（无缓存、流媒体直连）优化。

---

## 📂 文件列表

### 🚀 核心部署文件

| 文件 | 大小 | 用途 |
|---|---|---|
| **QUICKSTART.md** ⭐ | 1KB | 👈 **从这里开始**（3 分钟快速开始） |
| **deploy-simple.sh** | 1.5KB | 一键部署脚本（推荐） |
| **dsx-web.service** | 1KB | Systemd 服务配置 |
| **nginx.conf** | 2KB | Nginx 直连配置（无缓存） |

### 📖 文档

| 文件 | 阅读时间 | 内容 |
|---|---|---|
| **DEPLOY_SIMPLE.md** | 5 分钟 | 极简部署指南 |
| **DIRECT_VS_CACHE.md** | 3 分钟 | 直连 vs 缓存模式对比 |
| **DEPLOY_GUIDE.md** | 20 分钟 | 详细指南（可参考） |
| **本文件** | 2 分钟 | 文件概览 |

### 🔧 其他工具（可选）

| 文件 | 用途 |
|---|---|
| `startup.sh` | 启动/停止/重启脚本 |
| `manage.sh` | 管理工具菜单 |
| `health-check.sh` | 健康检查脚本 |
| `QUICKREF.sh` | 快速参考卡片 |

---

## 🚀 建议阅读顺序

### 第一次部署（15 分钟）
1. **QUICKSTART.md** (3 min) ← 先读这个
2. **deploy-simple.sh** (1 min) ← 一键部署
3. 验证访问 (1 min)
4. 配置域名（可选，5 min）

### 进阶配置（可选）
- **DEPLOY_SIMPLE.md** - 详细步骤
- **DIRECT_VS_CACHE.md** - 理解为什么选择直连

---

## 📋 一行部署命令

```bash
cd /www/dsx_kit && sudo bash deployment/deploy-simple.sh
```

---

## ✅ 部署检查清单

- [ ] 已运行 `deploy-simple.sh`
- [ ] `systemctl status dsx-web` 显示 running
- [ ] 浏览器可访问 http://服务器IP
- [ ] 可以搜索和播放视频
- [ ] 视频直链有效（ftyp/m3u8）

---

## 🌐 访问地址

- **本地测试**: http://127.0.0.1:8080
- **局域网**: http://<服务器IP>
- **公网**: http://dsx.yourdomain.com (需配置域名)

---

## 🔧 常用命令速查

```bash
# 重启应用
sudo systemctl restart dsx-web

# 查看状态
sudo systemctl status dsx-web

# 实时日志
sudo journalctl -u dsx-web -f

# 检查 Nginx
/www/server/nginx/sbin/nginx -t

# Nginx 重载
/www/server/nginx/sbin/nginx -s reload
```

---

## 📞 遇到问题？

### 502 Bad Gateway
```bash
sudo systemctl restart dsx-web
sudo journalctl -u dsx-web -n 20
```

### 访问超时
```bash
/www/server/nginx/sbin/nginx -t
sudo ufw status
```

### 视频无法播放
1. 刷新页面重新解析
2. F12 查看直链是否有效
3. 若源站失效，更换其他源

---

## 🎯 核心架构

```
用户浏览器
    ↓
 Nginx (80)
    ↓
 Flask 应用 (8080)
    ├─ 解析片单 → 源站 API
    ├─ 返回直链 URL → 浏览器
    └─ 浏览器直连源站获取 MP4/M3U8
```

**特点**：
- ✅ 无缓存、无反代
- ✅ 流媒体直连源站
- ✅ 轻量级、低成本
- ✅ 完全自主可控

---

## 📊 配置参数

| 参数 | 值 | 说明 |
|---|---|---|
| 应用路径 | `/www/dsx_kit` | 宝塔标准位置 |
| 应用端口 | `8080` | 本地监听 |
| Nginx 端口 | `80` / `443` | 对外暴露 |
| Worker 进程数 | `2` | 足够轻量级应用 |
| Nginx 缓存 | 禁用 | 直连模式不需要 |

---

## 🎓 下一步

1. ✅ 部署应用 (现在)
2. 🌐 配置域名 (可选，15 min)
3. 🔐 配置 HTTPS (可选，5 min)
4. 📊 监控和维护 (定期检查)

---

**🎉 一切就绪！开始享受你的私人影视网站！**

问题？查看 `DEPLOY_SIMPLE.md` 或 `DEPLOY_GUIDE.md`
