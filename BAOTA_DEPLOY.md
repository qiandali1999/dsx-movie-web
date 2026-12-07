# 🚀 宝塔服务器部署 Go 版本 - 完整指南

> 在你的宝塔面板上一步步部署 Go 版本

---

## 📋 前置准备

### 1️⃣ 检查宝塔环境

打开宝塔面板，检查以下内容：

```
宝塔面板 → 软件商店
✅ Nginx (已安装)
✅ Python (已安装)
⚠️ Go (可能未安装)
```

---

## 🔧 第一步：在宝塔上安装 Go

### 方案 A：通过宝塔面板安装（推荐）

```
1. 打开宝塔面板
2. 左侧菜单 → 软件商店
3. 搜索 "Go"
4. 如果找不到，用以下方案 B
```

### 方案 B：通过 SSH 命令安装

打开宝塔的 **SSH 终端** 或本地 SSH 连接：

```bash
ssh root@<你的服务器IP>
```

然后执行：

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y golang-go

# CentOS/RedHat
sudo yum install -y golang

# 验证安装
go version
# 应该显示: go version go1.21+
```

如果版本太旧，手动安装最新版本：

```bash
# 下载 Go 1.21+
cd /tmp
wget https://go.dev/dl/go1.21.0.linux-amd64.tar.gz

# 解压
sudo tar -C /usr/local -xzf go1.21.0.linux-amd64.tar.gz

# 配置环境变量
echo 'export PATH=$PATH:/usr/local/go/bin' | sudo tee -a /etc/profile
source /etc/profile

# 验证
go version
```

---

## 📦 第二步：上传代码到宝塔

### 方案 A：通过宝塔文件管理上传（最简单）

```
1. 宝塔面板 → 文件管理
2. 进入 /www 目录
3. 右键 → 上传文件/文件夹
4. 选择你的 dsx_kit 文件夹
5. 等待上传完成
```

### 方案 B：通过 SCP 命令上传（更快）

在你的本地电脑运行：

```bash
# 假设你的项目在 ~/dsx_kit
scp -r ~/dsx_kit root@<服务器IP>:/www/

# 验证
ssh root@<服务器IP> ls -la /www/dsx_kit/
# 应该看到 go.mod, Makefile, cmd, dsx, 等文件
```

### 方案 C：通过 Git Clone（最专业）

如果你已经推送到 GitHub：

```bash
ssh root@<服务器IP>

cd /www
git clone https://github.com/yourusername/dsx_kit.git

cd dsx_kit
```

---

## 🔨 第三步：在服务器上编译 Go 版本

### SSH 连接到服务器

```bash
ssh root@<你的服务器IP>
```

### 进入项目目录

```bash
cd /www/dsx_kit

# 验证文件完整
ls -la
# 应该看到: go.mod, Makefile, cmd/, dsx/, 等
```

### 编译 Linux 版本

```bash
# 方案 A：使用 Makefile（推荐）
make build-linux

# 或方案 B：手动编译
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build \
  -ldflags="-s -w" \
  -o dsx-web \
  ./cmd
```

**编译过程（首次需要 1-2 分钟下载依赖）：**

```
go: downloading github.com/gin-gonic/gin v1.9.1
go: downloading golang.org/x/crypto v0.17.0
...
✅ 完成！生成 dsx-web 文件
```

### 验证编译结果

```bash
ls -lh dsx-web
# 应该看到: -rwxr-xr-x  1 root root 15M dsx-web

# 测试本地运行
./dsx-web
# 应该看到: 🚀 DSX Web running on http://0.0.0.0:8080
```

按 `Ctrl+C` 停止测试。

---

## 🔧 第四步：配置 Systemd 服务

### 创建服务配置文件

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

LimitNOFILE=65535

[Install]
WantedBy=multi-user.target
```

保存：按 `Ctrl+X` → `Y` → `Enter`

### 启用和启动服务

```bash
# 重载 systemd
sudo systemctl daemon-reload

# 启用开机自启
sudo systemctl enable dsx-web.service

# 启动服务
sudo systemctl start dsx-web.service

# 检查状态（应显示 active (running)）
sudo systemctl status dsx-web.service
```

输出应该类似：
```
● dsx-web.service - DSX Web - Go版 私人影视网站
     Loaded: loaded (/etc/systemd/system/dsx-web.service; enabled)
     Active: active (running) since ...
```

---

## 🌐 第五步：配置 Nginx 反向代理

### 在宝塔面板中配置

```
1. 宝塔面板 → 网站
2. 创建网站
   - 域名: dsx.yourdomain.com (或直接用 IP)
   - PHP: 不选 (选"纯静态"或"Python")
3. 创建完成后，点击网站名 → 配置文件
```

### 编辑 Nginx 配置

在配置文件中，找到 `server {` 块，替换为：

```nginx
server {
    listen 80;
    server_name _;  # 或 server_name dsx.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 保存并重载 Nginx

点击保存，宝塔会自动重载 Nginx。

或命令行：

```bash
/www/server/nginx/sbin/nginx -t
/www/server/nginx/sbin/nginx -s reload
```

---

## ✅ 第六步：验证部署

### 检查服务运行状态

```bash
# 1. 检查 Go 应用是否运行
sudo systemctl status dsx-web

# 2. 检查端口是否监听
netstat -tlnp | grep 8080
# 应该看到: tcp 127.0.0.1:8080 LISTEN

# 3. 检查日志
sudo journalctl -u dsx-web -f
# 按 Ctrl+C 停止查看日志
```

### 浏览器访问验证

打开浏览器，访问：

```
http://<你的服务器IP>
或
http://dsx.yourdomain.com
```

应该看到：
- ✅ 大师兄影视界面
- ✅ 分类导航
- ✅ 搜索功能

### 测试搜索和播放

```
1. 搜索一部电影（如"庆余年"）
2. 点击片剧进入详情
3. 点击"解析并播放"
4. 应该看到直链 URL 和视频播放器
```

---

## 🔐 第七步：配置 HTTPS（可选）

### 在宝塔面板申请免费 SSL 证书

```
1. 宝塔面板 → 网站 → 选择你的网站
2. 点击网站名 → SSL
3. 选择 "Let's Encrypt 免费证书"
4. 输入域名
5. 点击申请
6. 等待 1-2 分钟，证书申请完成
```

### 验证 HTTPS

```
浏览器访问: https://dsx.yourdomain.com
应该显示绿色锁标志 ✅
```

---

## 📊 常用命令速查

```bash
# 启动/停止/重启服务
sudo systemctl start dsx-web
sudo systemctl stop dsx-web
sudo systemctl restart dsx-web

# 查看服务状态
sudo systemctl status dsx-web

# 查看实时日志
sudo journalctl -u dsx-web -f

# 查看过去 100 行日志
sudo journalctl -u dsx-web -n 100 --no-pager

# 检查端口占用
netstat -tlnp | grep 8080

# 或用 lsof
lsof -i :8080

# 查看进程
ps aux | grep dsx-web

# Nginx 检查配置
/www/server/nginx/sbin/nginx -t

# Nginx 重载
/www/server/nginx/sbin/nginx -s reload
```

---

## ⚠️ 常见问题排查

### Q1: "command not found: go"

```bash
# 验证 Go 是否安装
go version

# 如果提示未找到，重新安装
sudo apt install -y golang-go

# 或手动下载最新版本
wget https://go.dev/dl/go1.21.0.linux-amd64.tar.gz
sudo tar -C /usr/local -xzf go1.21.0.linux-amd64.tar.gz
echo 'export PATH=$PATH:/usr/local/go/bin' | sudo tee -a /etc/profile
source /etc/profile
```

### Q2: 编译失败 "cannot find package"

```bash
# 进入项目目录
cd /www/dsx_kit

# 下载依赖
go mod download

# 再次编译
make build-linux
```

### Q3: 服务启动失败

```bash
# 查看详细错误
sudo journalctl -u dsx-web -n 50

# 检查权限
ls -l /www/dsx_kit/dsx-web
# 应该是: -rwxr-xr-x (可执行)

# 手动测试运行
/www/dsx_kit/dsx-web
# 若有错误，会直接显示
```

### Q4: 访问超时

```bash
# 检查 Nginx 配置
/www/server/nginx/sbin/nginx -t

# 检查防火墙
sudo ufw status

# 允许 80 和 443 端口
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

### Q5: 502 Bad Gateway

```bash
# 检查后端是否运行
sudo systemctl status dsx-web

# 查看日志
sudo journalctl -u dsx-web -f

# 重启服务
sudo systemctl restart dsx-web
```

---

## 🔄 更新应用（以后如需更新）

### 步骤：
1. **编辑代码**（在本地或服务器上）
2. **重新编译**：
   ```bash
   cd /www/dsx_kit
   make build-linux
   ```
3. **重启服务**：
   ```bash
   sudo systemctl restart dsx-web
   ```

**完成！应用已更新**

---

## 📈 性能监控

### 查看内存占用

```bash
ps aux | grep dsx-web
# 查看第 6 列（内存使用 MB）
```

### 查看并发连接数

```bash
# 查看有多少连接到 8080 端口
netstat -an | grep 8080 | wc -l
```

### 查看 Nginx 缓存统计（如有）

```bash
curl -s http://127.0.0.1:8080/health
# 应该返回: {"status":"ok"}
```

---

## ✅ 完整部署检查清单

部署完成后，逐项检查：

- [ ] Go 已安装：`go version` 显示 1.21+
- [ ] 代码已上传：`ls /www/dsx_kit/` 包含 go.mod
- [ ] 编译成功：`ls -lh /www/dsx_kit/dsx-web` 显示可执行文件
- [ ] 服务启动：`systemctl status dsx-web` 显示 active (running)
- [ ] 端口监听：`netstat -tlnp | grep 8080` 显示正在监听
- [ ] Nginx 配置：`/www/server/nginx/sbin/nginx -t` 显示 successful
- [ ] 浏览器访问：`http://服务器IP` 显示影视网站界面
- [ ] 搜索功能：能搜索片名
- [ ] 播放功能：能显示直链和播放器

---

## 🎓 下一步

### 完成后：
1. ✅ 分享你的网址给朋友
2. ✅ 定期检查日志：`sudo journalctl -u dsx-web -f`
3. ✅ 若有问题，查看 "常见问题排查" 章节

### 若要优化性能：
- 配置 CDN 加速（可选）
- 增加 Nginx 连接数（高并发时）
- 监控日志和内存占用

---

## 📞 快速参考

**SSH 连接**：
```bash
ssh root@<你的服务器IP>
```

**进入项目**：
```bash
cd /www/dsx_kit
```

**查看日志**：
```bash
sudo journalctl -u dsx-web -f
```

**重启服务**：
```bash
sudo systemctl restart dsx-web
```

**访问网站**：
```
http://<你的服务器IP>
或
https://dsx.yourdomain.com
```

---

**🎉 现在按照上述步骤部署吧！有任何问题随时问。**
