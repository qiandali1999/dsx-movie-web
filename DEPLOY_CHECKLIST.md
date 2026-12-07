# 🚀 手动部署快速参考卡片

> 打印这个，逐项完成

---

## 📋 8 个步骤

### ✅ 第 1 步：上传 dsx-web 文件

**方案 A - 宝塔文件管理（推荐）：**
```
宝塔面板 → 文件管理 → /www/dsx_kit/
右键 → 上传 → 选择 dsx-web
```

**方案 B - SCP 命令：**
```bash
scp dsx-web root@192.168.1.100:/www/dsx_kit/
```

验证：看到 dsx-web 文件存在 ✓

---

### ✅ 第 2 步：SSH 连接到服务器

```bash
ssh root@192.168.1.100
# 输入密码

cd /www/dsx_kit
ls -lh dsx-web
```

验证：看到 dsx-web 文件信息 ✓

---

### ✅ 第 3 步：给文件执行权限

```bash
chmod +x dsx-web
ls -lh dsx-web
```

验证：权限显示 `-rwxr-xr-x` ✓

---

### ✅ 第 4 步：创建 Systemd 服务

```bash
sudo nano /etc/systemd/system/dsx-web.service
```

粘贴以下内容：
```ini
[Unit]
Description=DSX Web - Go版 私人影视网站
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/www/dsx_kit
Environment="BIND=0.0.0.0"
Environment="PORT=8080"
ExecStart=/www/dsx_kit/dsx-web
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

保存：`Ctrl+X` → `Y` → `Enter`

---

### ✅ 第 5 步：启用并启动服务

```bash
sudo systemctl daemon-reload
sudo systemctl enable dsx-web.service
sudo systemctl start dsx-web.service
sudo systemctl status dsx-web.service
```

验证：看到 `active (running)` ✓

---

### ✅ 第 6 步：配置 Nginx

**宝塔面板操作：**
```
网站 → 你的网站 → 配置文件
```

找到 `server {` 块，替换为：
```nginx
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

点击保存 ✓

---

### ✅ 第 7 步：验证应用运行

```bash
ps aux | grep dsx-web
netstat -tlnp | grep 8080
sudo journalctl -u dsx-web -n 5
```

验证：
- 看到 dsx-web 进程运行 ✓
- 看到 8080 端口监听 ✓
- 看到日志输出 ✓

---

### ✅ 第 8 步：浏览器访问验证

打开浏览器访问：
```
http://192.168.1.100
```

验证：
- ✓ 看到大师兄影视界面
- ✓ 看到分类导航
- ✓ 搜索功能正常
- ✓ 可点击片剧进详情
- ✓ 可解析并播放视频

---

## 📊 常用命令速查

```bash
# 查看状态
sudo systemctl status dsx-web

# 重启
sudo systemctl restart dsx-web

# 查看日志
sudo journalctl -u dsx-web -f

# 停止
sudo systemctl stop dsx-web

# 启动
sudo systemctl start dsx-web
```

---

## ⚠️ 遇到问题？

| 问题 | 解决方法 |
|---|---|
| 看不到 dsx-web | `ls -la /www/dsx_kit/` |
| 文件无执行权限 | `chmod +x /www/dsx_kit/dsx-web` |
| 服务启动失败 | `sudo systemctl status dsx-web` 查看错误 |
| 浏览器访问超时 | `netstat -tlnp \| grep 8080` 检查端口 |
| Nginx 配置错误 | `/www/server/nginx/sbin/nginx -t` 验证 |

详细排查见：`BAOTA_MANUAL.md` 的"常见问题排查"章节

---

## 🎉 完成标志

```bash
✓ systemctl status dsx-web  → active (running)
✓ netstat | grep 8080       → 端口监听
✓ 浏览器访问                 → 看到网站界面
✓ 搜索功能                   → 能搜索片名
✓ 播放功能                   → 能播放视频
```

---

**🚀 现在就按照这个清单完成部署吧！**
