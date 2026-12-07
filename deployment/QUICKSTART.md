# 🚀 DSX Web 快速开始（3 分钟）

> 私人影视网站 · 流媒体直连 · 无缓存

---

## 仅需 3 个命令

```bash
# 1. SSH 连接
ssh root@<你的服务器IP>

# 2. 一键部署（2 分钟）
cd /www/dsx_kit
sudo bash deployment/deploy-simple.sh

# 3. 访问网站
# 浏览器打开: http://<服务器IP>
```

**完成！🎉**

---

## ✅ 验证部署

```bash
# 检查服务状态
sudo systemctl status dsx-web

# 查看日志
sudo journalctl -u dsx-web -f

# 测试后端
curl http://127.0.0.1:8080/
```

---

## 🌐 配置域名（可选，5 分钟）

### 1. DNS 配置
域名商后台添加 A 记录：
```
主机: dsx
值: <你的服务器IP>
```

### 2. SSL 证书
宝塔面板 → 网站 → SSL → Let's Encrypt

### 3. 完成
浏览器访问 https://dsx.yourdomain.com

---

## 📚 完整文档

- **极简指南**: `deployment/DEPLOY_SIMPLE.md` ← 推荐新手阅读
- **详细指南**: `deployment/DEPLOY_GUIDE.md` ← 参考用
- **故障排查**: 见详细指南的故障排查章节

---

## 🔧 常用命令

```bash
# 重启应用
sudo systemctl restart dsx-web

# 查看日志
sudo journalctl -u dsx-web -f

# Nginx 重载
/www/server/nginx/sbin/nginx -s reload

# 检查进程
ps aux | grep gunicorn
```

---

**祝部署顺利！🚀**
