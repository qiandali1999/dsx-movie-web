# ⚡ 宝塔部署 Go 版本 - 超快速版（3 步）

> 最快 5 分钟部署完成

---

## 🎯 仅需 3 个命令

### 第 1 步：本地编译（2 分钟）

在你的**本地电脑**上运行：

```bash
cd dsx_kit
make build-linux

# 或手动编译
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -ldflags="-s -w" -o dsx-web ./cmd

# 验证生成的文件
ls -lh dsx-web
# 应该显示 ~15-20MB 的可执行文件
```

---

### 第 2 步：上传到宝塔（1 分钟）

```bash
# 假设你的服务器 IP 是 192.168.1.100
scp dsx-web root@192.168.1.100:/www/dsx_kit/

# 验证上传
ssh root@192.168.1.100 "ls -lh /www/dsx_kit/dsx-web"
```

---

### 第 3 步：配置并启动（2 分钟）

```bash
# SSH 连接到服务器
ssh root@192.168.1.100

# 给予执行权限
chmod +x /www/dsx_kit/dsx-web

# 创建 Systemd 服务
sudo tee /etc/systemd/system/dsx-web.service > /dev/null << 'EOF'
[Unit]
Description=DSX Web - Go版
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
EOF

# 启动服务
sudo systemctl daemon-reload
sudo systemctl enable dsx-web
sudo systemctl start dsx-web

# 验证运行
sudo systemctl status dsx-web
```

---

## ✅ 验证访问

打开浏览器，访问：

```
http://192.168.1.100
```

应该看到大师兄影视界面 ✅

---

## 🔧 完成后的常用命令

```bash
# 查看日志
sudo journalctl -u dsx-web -f

# 重启服务
sudo systemctl restart dsx-web

# 停止服务
sudo systemctl stop dsx-web

# 查看状态
sudo systemctl status dsx-web
```

---

## 📚 需要帮助？

- **详细指南**: 查看 `BAOTA_DEPLOY.md`
- **一键脚本**: 在本地运行 `bash baota_deploy.sh 192.168.1.100`
- **问题排查**: 见 `BAOTA_DEPLOY.md` 的"常见问题排查"章节

---

**就这么简单！3 个命令，5 分钟完成！** 🚀
