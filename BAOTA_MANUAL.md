# 🚀 宝塔服务器手动部署 Go 版本 - 详细教程

> 一步步手动操作，适合初学者

---

## 📋 部署前准备

### 你需要的东西

1. ✅ 本地电脑上编译好的 `dsx-web` 文件（已有）
2. ✅ 宝塔服务器（已安装 Nginx）
3. ✅ SSH 客户端（Mac/Linux 自带，Windows 用 PuTTY 或 Git Bash）
4. ✅ 文件传输工具（SCP 或宝塔文件管理）

### 假设条件

- 服务器 IP：`192.168.1.100`（请改成你的实际 IP）
- 部署路径：`/www/dsx_kit/`（宝塔标准位置）
- 用户名：`root`

---

## 🔧 第一步：上传 dsx-web 文件到服务器

### 方案 A：通过宝塔面板文件管理（最简单，推荐新手）

**步骤：**

```
1. 打开宝塔面板
   https://你的服务器IP:8888

2. 左侧菜单 → 文件管理

3. 进入目录 /www/dsx_kit/
   （如果没有这个目录，先创建：右键 → 新建 → 文件夹）

4. 右键 → 上传
   选择你电脑上的 dsx-web 文件

5. 等待上传完成
```

**验证上传成功：**

在宝塔文件管理中，应该看到：
```
-rwxr-xr-x  dsx-web  9.8M
```

---

### 方案 B：通过 SCP 命令上传（更快）

**在你的本地电脑上运行：**

```bash
# 进入编译文件所在目录
cd /Volumes/qzh/claude/影视项目/dsx_kit

# 上传文件到服务器
scp dsx-web root@192.168.1.100:/www/dsx_kit/

# 提示输入密码，输入你的宝塔 root 密码
```

**验证上传：**

```bash
ssh root@192.168.1.100 "ls -lh /www/dsx_kit/dsx-web"

# 应该显示:
# -rwxr-xr-x 1 root root 9.8M dsx-web
```

---

## 🌐 第二步：SSH 连接到服务器

### 在本地电脑打开终端，连接到服务器

```bash
ssh root@192.168.1.100

# 输入你的宝塔 root 密码
# 连接成功后，提示符会变成:
# root@YourServer:~#
```

### 进入部署目录

```bash
cd /www/dsx_kit

# 查看文件是否上传成功
ls -lh dsx-web

# 应该显示 dsx-web 文件存在且大小约 9.8M
```

---

## 🔐 第三步：给文件执行权限

```bash
# 给 dsx-web 添加执行权限
chmod +x dsx-web

# 验证权限
ls -lh dsx-web

# 应该显示: -rwxr-xr-x (前面有 x 表示可执行)
```

---

## 🛠️ 第四步：创建 Systemd 服务文件

这样可以让系统自动管理应用（开机启动、自动重启等）。

### 创建服务配置文件

```bash
# 用 nano 编辑器创建文件
sudo nano /etc/systemd/system/dsx-web.service
```

### 粘贴以下内容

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

### 保存文件

按以下键盘快捷键：

```
Ctrl + X        (退出编辑)
Y               (确认保存)
Enter           (确认文件名)
```

---

## ✅ 第五步：启用并启动服务

### 重新加载 Systemd 配置

```bash
sudo systemctl daemon-reload
```

### 启用开机自启

```bash
sudo systemctl enable dsx-web.service

# 应该显示:
# Created symlink /etc/systemd/system/multi-user.target.wants/dsx-web.service ...
```

### 启动服务

```bash
sudo systemctl start dsx-web.service
```

### 检查服务状态

```bash
sudo systemctl status dsx-web.service

# 应该显示:
# ● dsx-web.service - DSX Web - Go版 私人影视网站
#    Loaded: loaded (/etc/systemd/system/dsx-web.service; enabled)
#    Active: active (running) since ...
```

**如果显示 `active (running)`，说明启动成功！** ✅

---

## 🌐 第六步：配置 Nginx 反向代理

### 打开宝塔面板

```
https://你的服务器IP:8888
```

### 创建网站（如果还没有）

```
左侧菜单 → 网站 → 添加站点

域名: 192.168.1.100 (或你的域名，如 dsx.example.com)
根目录: /www/dsx_kit
PHP: 不选（选"纯静态"）
```

### 配置反向代理

如果网站已存在，编辑 Nginx 配置：

```
1. 宝塔面板 → 网站
2. 找到你的网站，点击网站名字进入详情
3. 点击 "配置文件" 或 "反向代理"
```

### 编辑 Nginx 配置文件

找到 `server {` 块，替换为：

```nginx
server {
    listen 80;
    server_name _;  # 或 server_name dsx.example.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 保存配置

点击"保存"，宝塔会自动重载 Nginx。

或命令行验证：

```bash
/www/server/nginx/sbin/nginx -t

# 应该显示: nginx: configuration file test is successful
```

---

## ✨ 第七步：验证部署

### 检查应用是否运行

```bash
# 检查进程
ps aux | grep dsx-web

# 应该显示: /www/dsx_kit/dsx-web 进程正在运行
```

### 检查端口是否监听

```bash
netstat -tlnp | grep 8080

# 应该显示: tcp 0 0 127.0.0.1:8080 0.0.0.0:* LISTEN
```

### 查看应用日志

```bash
# 实时查看日志
sudo journalctl -u dsx-web -f

# 应该显示类似:
# 🚀 DSX Web running on http://0.0.0.0:8080
# 🔑 AES Key: xxxxx
```

按 `Ctrl+C` 停止查看日志。

---

## 🌍 第八步：浏览器访问验证

### 打开浏览器

访问以下任意一个地址：

```
http://192.168.1.100           (服务器 IP)
或
http://dsx.example.com         (如果配置了域名)
```

### 应该看到

- ✅ 大师兄影视的网站界面
- ✅ 顶部导航栏：电影、剧集、综艺、动漫等分类
- ✅ 搜索框
- ✅ 片剧卡片网格

### 功能测试

```
1. 在搜索框搜索一部电影（如"庆余年"）
2. 点击搜索按钮
3. 应该显示搜索结果

4. 点击一部片剧进入详情
5. 点击"解析并播放"
6. 应该显示直链 URL 和播放器
```

---

## 📊 常用管理命令

### 查看服务状态

```bash
sudo systemctl status dsx-web
```

### 重启服务（更新应用时用）

```bash
sudo systemctl restart dsx-web
```

### 停止服务

```bash
sudo systemctl stop dsx-web
```

### 启动服务

```bash
sudo systemctl start dsx-web
```

### 查看实时日志

```bash
sudo journalctl -u dsx-web -f

# 按 Ctrl+C 退出
```

### 查看最近 100 行日志

```bash
sudo journalctl -u dsx-web -n 100 --no-pager
```

### 检查应用是否占用 8080 端口

```bash
lsof -i :8080
```

---

## ⚠️ 常见问题排查

### Q1: 上传文件后，宝塔看不到 dsx-web

**解决方法：**

```bash
# SSH 检查文件是否真的存在
ssh root@192.168.1.100
ls -la /www/dsx_kt/

# 检查文件权限
chmod 755 /www/dsx_kit/dsx-web
```

### Q2: 启动服务失败，显示 "Failed to start"

**排查步骤：**

```bash
# 1. 检查错误信息
sudo systemctl status dsx-web

# 2. 查看详细日志
sudo journalctl -u dsx-web -n 50

# 常见原因:
# - dsx-web 文件没有执行权限
#   解决: chmod +x /www/dsx_kit/dsx-web

# - 文件损坏或不是 Linux 二进制
#   解决: 重新上传正确的 dsx-web 文件

# - www-data 用户权限不足
#   解决: sudo chown www-data:www-data /www/dsx_kit/dsx-web
```

### Q3: 浏览器访问超时

**排查步骤：**

```bash
# 1. 检查应用是否运行
ps aux | grep dsx-web

# 2. 检查端口是否监听
netstat -tlnp | grep 8080

# 3. 检查 Nginx 配置
/www/server/nginx/sbin/nginx -t

# 4. 检查防火墙
sudo ufw status

# 若未开放 80 端口:
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

### Q4: 应用运行但无法搜索

**原因：** 源站 API 可能不可达

**排查：**

```bash
# 在服务器上测试源站连接
curl -I http://app.arkplansuk.com/ndsx.php/v7/logs

# 如果无响应，说明源站暂时不可用
# 应用会自动使用离线样本数据 (samples/seed/)
```

### Q5: 重新上传 dsx-web 后需要重启

```bash
# 1. 上传新文件到 /www/dsx_kit/dsx-web
# 2. 给予执行权限
chmod +x /www/dsx_kit/dsx-web

# 3. 重启服务
sudo systemctl restart dsx-web
```

---

## 📈 验证部署完成

部署成功的标志：

✅ `systemctl status dsx-web` 显示 `active (running)`  
✅ `netstat -tlnp | grep 8080` 显示端口监听  
✅ 浏览器可访问 `http://服务器IP`  
✅ 显示大师兄影视界面  
✅ 可搜索片名  
✅ 可播放视频  

---

## 🎓 下次更新应用的流程

1. **本地重新编译**
   ```bash
   cd dsx_kit
   make build-linux
   ```

2. **上传新文件**
   ```bash
   scp dsx-web root@192.168.1.100:/www/dsx_kit/
   ```

3. **重启服务**
   ```bash
   ssh root@192.168.1.100 "sudo systemctl restart dsx-web"
   ```

4. **验证**
   ```bash
   ssh root@192.168.1.100 "sudo systemctl status dsx-web"
   ```

---

## 📞 需要帮助？

### 查看日志找问题

```bash
ssh root@192.168.1.100 "sudo journalctl -u dsx-web -f"
```

### 一键查看状态

```bash
ssh root@192.168.1.100 "echo '=== 服务状态 ==='; sudo systemctl status dsx-web; echo ''; echo '=== 端口监听 ==='; netstat -tlnp | grep 8080; echo ''; echo '=== 进程信息 ==='; ps aux | grep dsx-web"
```

---

**🎉 祝部署顺利！有任何问题随时问。**
