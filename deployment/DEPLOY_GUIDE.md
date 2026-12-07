# 🚀 DSX Web 宝塔面板完整部署指南

> **目标**: 在宝塔 Linux 面板上部署大师兄影视 Web 应用，实现稳定、高效的视频源服务

---

## 📋 目录

1. [系统要求](#系统要求)
2. [宝塔面板准备](#宝塔面板准备)
3. [一键部署](#一键部署)
4. [手动部署（详细步骤）](#手动部署详细步骤)
5. [域名与 SSL 配置](#域名与-ssl-配置)
6. [性能优化](#性能优化)
7. [监控与维护](#监控与维护)
8. [故障排查](#故障排查)

---

## 系统要求

| 项目 | 要求 |
|---|---|
| 操作系统 | CentOS 7+ / Ubuntu 18.04+ / Debian 10+ |
| 内存 | 最少 1GB，推荐 2GB+ |
| CPU | 2+ 核心 |
| 磁盘 | 10GB+ 可用空间 |
| 宝塔版本 | 7.0+ |

**关键依赖**:
- Python 3.8+
- Nginx
- Systemd 或 Supervisor（进程管理）

---

## 宝塔面板准备

### 1️⃣ 登录宝塔面板

```bash
# 获取宝塔地址和密码
# 如果忘记: ssh 到服务器后运行
sudo /etc/init.d/bt default

# 然后访问: https://<服务器IP>:8888
```

### 2️⃣ 安装必要环境

在宝塔面板「软件商店」中安装：

| 软件 | 版本 | 说明 |
|---|---|---|
| Nginx | 1.20+ | Web 服务器（必需） |
| Python 3.10 | 3.10.x | 应用运行时 |
| Supervisor | 4.0+ | 进程管理（可选，推荐） |

**步骤**:
```
宝塔面板 → 左侧菜单 → 软件商店
搜索 "nginx" → 安装最新版本
搜索 "python" → 选 3.10 以上 → 安装
搜索 "supervisor" → 安装（可选）
```

### 3️⃣ 创建网站

在宝塔面板「网站」菜单中：
```
创建网站 → 输入域名（如 dsx.yourdomain.com）
域名：dsx.yourdomain.com
根目录：/www/dsx_kit（将自动创建）
PHP：不需要（选"纯静态"或"Python"）
FTP：按需选择
```

---

## 一键部署

### 🎯 最快方案（推荐）

```bash
# 1. 通过宝塔 SSH 终端连接到服务器，或本地 SSH
ssh root@<服务器IP>

# 2. 下载部署脚本
cd /tmp
git clone https://github.com/你的用户名/dsx_kit.git dsx_kit_repo
# 或直接拷贝文件（见手动部署）

# 3. 执行一键部署
cd dsx_kit_repo
sudo bash deployment/deploy.sh

# 4. 等待 2-3 分钟，看到 ✅ 部署完成 信息

# 5. 验证
curl http://127.0.0.1:8080/
# 返回 HTML 页面即成功
```

**输出示例**:
```
🚀 DSX Web 自动部署脚本
================================================
📁 创建部署目录...
🐍 创建 Python 虚拟环境...
📦 安装依赖包...
🧪 验证应用...
⚙️  配置 Nginx...
✅ Nginx 重载成功
🔧 配置 systemd 服务...
✅ 部署完成！
📍 访问地址: http://192.168.1.100:80
...
```

---

## 手动部署（详细步骤）

> 若一键部署失败，按此步骤手动操作

### 第 1 步：准备文件

```bash
# 通过宝塔 SSH 或本地 SSH 连接

# 创建部署目录
sudo mkdir -p /www/dsx_kit
sudo chown www-data:www-data /www/dsx_kit

# 方案 A：从 Git 克隆（如已推送）
cd /www/dsx_kit
sudo -u www-data git clone https://github.com/你的用户名/dsx_kit.git .

# 方案 B：从本地上传文件
# 在宝塔面板「文件管理」中上传 dsx_kit 文件夹
# 或用 scp 命令:
# scp -r dsx_kit/ root@<IP>:/www/

# 检查文件完整性
ls -la /www/dsx_kit/
# 应该看到: app.py, dsx_api.py, verify.py, requirements.txt, samples/
```

### 第 2 步：创建 Python 虚拟环境

```bash
# 切换到部署用户
sudo su - www-data -s /bin/bash

# 创建虚拟环境
cd /www/dsx_kit
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 升级 pip
pip install --upgrade pip setuptools wheel

# 安装依赖
pip install -r requirements.txt
pip install gunicorn

# 验证安装
python -c "import flask; import cryptography; print('✅ 依赖OK')"

# 退出虚拟环境
deactivate
```

### 第 3 步：验证应用

```bash
# 切回 root 或使用 sudo
cd /www/dsx_kit

# 运行验证脚本（可选）
sudo -u www-data venv/bin/python verify.py

# 或手动测试
sudo -u www-data venv/bin/python -c "
import dsx_api as dsx
print('✅ SDK 加载成功')
# 注: 若报网络错误，说明源暂不可达，不影响部署
"
```

### 第 4 步：配置 Systemd 服务

```bash
# 复制 systemd 配置文件
sudo cp deployment/dsx-web.service /etc/systemd/system/

# 编辑配置（如需修改工作进程数）
sudo nano /etc/systemd/system/dsx-web.service

# 重载 systemd
sudo systemctl daemon-reload

# 启用开机自启
sudo systemctl enable dsx-web.service

# 启动服务
sudo systemctl start dsx-web.service

# 检查状态
sudo systemctl status dsx-web.service

# 应该看到: active (running)
```

### 第 5 步：配置 Nginx 反向代理

#### 通过宝塔面板配置（推荐新手）

```
1. 宝塔面板 → 网站 → 找到你的网站（dsx.yourdomain.com）
2. 点击网站名字进入详情
3. 点击 "配置文件" 或 "反向代理"
4. 添加反向代理:
   代理名称: DSX
   目标 URL: http://127.0.0.1:8080
5. 点击保存，Nginx 自动重载
```

#### 或手动配置（高级用户）

```bash
# 复制配置文件
sudo cp deployment/nginx.conf /www/server/nginx/conf/conf.d/dsx.conf

# 编辑，修改 server_name（改成你的域名）
sudo nano /www/server/nginx/conf/conf.d/dsx.conf

# 检查配置语法
/www/server/nginx/sbin/nginx -t

# 重载 Nginx
/www/server/nginx/sbin/nginx -s reload
```

### 第 6 步：验证部署

```bash
# 检查应用是否运行
ps aux | grep gunicorn
# 应该看到多个 gunicorn 进程

# 检查端口占用
netstat -tlnp | grep 8080
# 应该看到 127.0.0.1:8080 在监听

# 本地测试（服务器上）
curl http://127.0.0.1:8080/
# 返回 HTML 页面

# 或通过浏览器访问
# http://<服务器IP>
# 或 http://dsx.yourdomain.com（需配置好域名 DNS）
```

---

## 域名与 SSL 配置

### 1️⃣ 配置域名 DNS

在你的域名商（如阿里云、腾讯云）添加 A 记录：

```
记录类型: A
主机记录: dsx（或 @）
记录值: <你的服务器 IP>
TTL: 600
```

等待 DNS 生效（通常 10 分钟内）。

验证 DNS：
```bash
nslookup dsx.yourdomain.com
# 应该显示你的服务器 IP
```

### 2️⃣ 申请 SSL 证书（HTTPS）

在宝塔面板「网站」菜单：
```
1. 找到你的网站 → 点击网站名
2. 点击 "SSL"
3. 选择 "Let's Encrypt 免费证书"
4. 输入域名: dsx.yourdomain.com
5. 点击 "申请"
6. 等待 1-2 分钟，证书申请完成
```

或命令行方式：
```bash
# 自动续期设置
sudo /www/server/panel/certbot/bin/certbot certonly \
  -d dsx.yourdomain.com \
  --webroot -w /www/dsx_kit \
  --email admin@yourdomain.com \
  -n --agree-tos --quiet
```

### 3️⃣ 强制 HTTPS

在宝塔面板「网站」→ 「配置文件」，添加重定向：

```nginx
# 在 server 块中添加:
if ($scheme = http) {
    return 301 https://$server_name$request_uri;
}
```

或宝塔菜单直接启用 "强制 HTTPS"。

---

## 性能优化

### 1️⃣ 增加 Worker 进程

编辑 `/etc/systemd/system/dsx-web.service`：
```ini
# 改这行（根据 CPU 核数调整）
ExecStart=/www/dsx_kit/venv/bin/gunicorn \
    --workers 8 \          # ← 改这里（通常 = 2*CPU核数）
    --worker-class sync \
    ...
```

然后重启：
```bash
sudo systemctl daemon-reload
sudo systemctl restart dsx-web
```

### 2️⃣ 启用 Nginx 缓存

Nginx 配置已包含缓存策略，但可调整大小：

编辑 `/www/server/nginx/conf/conf.d/dsx.conf`：
```nginx
proxy_cache_path /tmp/dsx_cache 
    levels=1:2 
    keys_zone=dsx_cache:20m          # ← 改成 50m/100m 获得更大缓存
    max_size=500m \                  # ← 改成 500m/1g
    inactive=24h;                    # ← 改成 24h（缓存 1 天）
```

重载 Nginx：
```bash
/www/server/nginx/sbin/nginx -s reload
```

### 3️⃣ 监控资源使用

```bash
# 实时监控
watch -n 1 'ps aux | grep -E "gunicorn|www-data" | grep -v grep | awk "{print \$6, \$4, \$3}" | column -t'

# 或使用宝塔面板 → 系统监控 → 看 CPU/内存/流量
```

---

## 监控与维护

### 🔍 查看日志

```bash
# Gunicorn 错误日志
tail -f /www/wwwlogs/dsx_gunicorn_error.log

# Nginx 错误日志
tail -f /www/wwwlogs/dsx_error.log

# 或通过宝塔面板查看
# 宝塔 → 日志 → 选择相应日志文件
```

### ⚙️ 常用管理命令

```bash
# 查看服务状态
sudo systemctl status dsx-web

# 重启服务（部署新版本时用）
sudo systemctl restart dsx-web

# 暂停服务
sudo systemctl stop dsx-web

# 启动服务
sudo systemctl start dsx-web

# 查看实时日志
sudo journalctl -u dsx-web -f

# 查看过去 100 行日志
sudo journalctl -u dsx-web -n 100 --no-pager
```

### 🔄 定期备份

```bash
# 创建备份脚本
cat > /usr/local/bin/backup-dsx.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/www/dsx_backup"
mkdir -p "$BACKUP_DIR"
tar -czf "$BACKUP_DIR/dsx_$(date +%Y%m%d_%H%M%S).tar.gz" /www/dsx_kit/
# 仅保留最近 7 个备份
find "$BACKUP_DIR" -name "dsx_*.tar.gz" -mtime +7 -delete
EOF

chmod +x /usr/local/bin/backup-dsx.sh

# 加入 crontab（每天凌晨 2 点备份）
(crontab -l 2>/dev/null; echo "0 2 * * * /usr/local/bin/backup-dsx.sh") | crontab -
```

---

## 故障排查

### ❌ 问题 1：访问 404 或连接被拒绝

**现象**: 浏览器显示 `Connection refused` 或 `502 Bad Gateway`

**排查**:
```bash
# 1. 检查应用是否运行
ps aux | grep gunicorn

# 若无进程，启动:
sudo systemctl start dsx-web
sudo systemctl status dsx-web

# 2. 检查端口是否监听
netstat -tlnp | grep 8080

# 3. 查看错误日志
tail -20 /www/wwwlogs/dsx_gunicorn_error.log
```

### ❌ 问题 2：应用频繁崩溃或重启

**现象**: 刷新页面时 502，查看 systemctl status 看到 `failed`

**排查**:
```bash
# 1. 查看详细日志
sudo journalctl -u dsx-web -n 50

# 2. 检查是否内存不足
free -h

# 3. 如果内存不足，减少 Worker:
# 编辑 /etc/systemd/system/dsx-web.service
# 改 --workers 为 2 或 1
sudo systemctl daemon-reload
sudo systemctl restart dsx-web

# 4. 检查依赖是否完整
source /www/dsx_kit/venv/bin/activate
pip list | grep -E "flask|cryptography|gunicorn"
```

### ❌ 问题 3：解析视频源失败

**现象**: 点播放显示"解析失败"

**排查**:
```bash
# 1. 检查服务器网络连接
curl -I http://app.arkplansuk.com/ndsx.php/v7/logs

# 2. 若无响应，说明源地址不可达（第三方问题）
# 编辑 dsx_api.py，更换其他源节点

# 3. 检查应用日志
tail -f /www/wwwlogs/dsx_gunicorn_error.log
```

### ❌ 问题 4：Nginx 返回 404

**现象**: 访问主页显示 404 Not Found

**排查**:
```bash
# 1. 检查 Nginx 配置
/www/server/nginx/sbin/nginx -t

# 2. 若报错，编辑配置文件
sudo nano /www/server/nginx/conf/conf.d/dsx.conf

# 3. 查看反向代理是否正确指向 127.0.0.1:8080
grep "proxy_pass" /www/server/nginx/conf/conf.d/dsx.conf

# 4. 重载 Nginx
/www/server/nginx/sbin/nginx -s reload
```

### ❌ 问题 5：SSL 证书问题

**现象**: 浏览器提示证书错误或过期

**排查**:
```bash
# 1. 查看证书信息
openssl x509 -in /www/server/nginx/conf/ssl/certificate.crt -text -noout

# 2. 检查证书过期时间
openssl x509 -enddate -noout -in /www/server/nginx/conf/ssl/certificate.crt

# 3. 更新证书
sudo certbot renew --force-renewal

# 4. 重载 Nginx
/www/server/nginx/sbin/nginx -s reload
```

---

## 🎉 完成！

部署成功后：

✅ **应用访问**  
- http://your-domain.com 或 https://your-domain.com
- 或 http://<服务器IP>

✅ **后台管理**  
- 宝塔面板: https://<服务器IP>:8888

✅ **日志查看**  
- 宝塔菜单 → 日志

✅ **定期维护**  
- 每月检查证书（自动续期）
- 每周检查磁盘空间
- 每月更新依赖包

---

## 📞 技术支持

遇到问题？

1. 查看本文档的「故障排查」部分
2. 查看日志文件获取具体错误信息
3. 在宝塔面板「监控」菜单查看系统状态
4. 联系服务器提供商或宝塔官方支持

---

**祝部署顺利！🚀**
