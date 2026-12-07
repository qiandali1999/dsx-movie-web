# 钱大力影视系统 - 安装指南

## 📋 系统要求

- **操作系统**: Ubuntu 18.04+, Debian 10+, CentOS 7+, RHEL 7+, Fedora
- **Python**: 3.6+
- **内存**: 至少512MB
- **磁盘空间**: 至少500MB

## 🚀 一键安装（推荐）

### Linux系统

```bash
# 下载安装脚本
wget https://raw.githubusercontent.com/qiandali1999/dsx-movie-web/ui-redesign/install.sh

# 或使用curl
curl -O https://raw.githubusercontent.com/qiandali1999/dsx-movie-web/ui-redesign/install.sh

# 添加可执行权限
chmod +x install.sh

# 以root权限运行
sudo bash install.sh
```

脚本会自动完成：
- ✅ 检测操作系统并安装依赖
- ✅ 克隆项目代码
- ✅ 安装Python依赖包
- ✅ 创建systemd服务
- ✅ 配置防火墙规则

安装完成后，服务会在端口 **8080** 启动。

## 🔧 手动安装

### 1. 安装系统依赖

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y python3 python3-pip git
```

**CentOS/RHEL:**
```bash
sudo yum install -y python3 python3-pip git
```

### 2. 克隆项目

```bash
git clone -b ui-redesign https://github.com/qiandali1999/dsx-movie-web.git
cd dsx-movie-web
```

### 3. 安装Python依赖

```bash
pip3 install Flask cryptography
```

### 4. 启动服务

**开发模式（前台运行）:**
```bash
PORT=8080 BIND=0.0.0.0 python3 app.py
```

**生产模式（后台运行）:**
```bash
nohup python3 app.py > app.log 2>&1 &
```

## 📝 服务管理

使用一键安装后，可以通过systemd管理服务：

```bash
# 启动服务
sudo systemctl start dsx-movie

# 停止服务
sudo systemctl stop dsx-movie

# 重启服务
sudo systemctl restart dsx-movie

# 查看状态
sudo systemctl status dsx-movie

# 查看日志
sudo journalctl -u dsx-movie -f

# 开机自启
sudo systemctl enable dsx-movie

# 取消开机自启
sudo systemctl disable dsx-movie
```

## ⚙️ 配置说明

### 修改端口和绑定地址

编辑systemd服务配置：
```bash
sudo nano /etc/systemd/system/dsx-movie.service
```

修改以下环境变量：
```ini
Environment="PORT=8080"      # 修改端口
Environment="BIND=0.0.0.0"   # 修改绑定地址
```

重新加载并重启服务：
```bash
sudo systemctl daemon-reload
sudo systemctl restart dsx-movie
```

### 环境变量说明

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `PORT` | 8080 | 服务监听端口 |
| `BIND` | 0.0.0.0 | 绑定地址，0.0.0.0表示所有网卡 |

## 🧪 测试播放源

项目包含播放源诊断工具，可以测试所有播放源的可用性：

```bash
cd /opt/dsx-movie-web
python3 test_resolve.py
```

输出示例：
```
=== 测试影片: 疾风劲草 (ID: 1215300) ===

影片名称: 疾风劲草
共 11 个播放源

[1/11] 测试播放源: 独家1 (code: BBA)
  ✅ 成功
  
[2/11] 测试播放源: 大师兄 (code: xiguam3u8)
  ✅ 成功

...

=== 测试总结 ===
总共: 11 个播放源
✅ 成功: 11 个
❌ 失败: 0 个
```

## 🔥 防火墙配置

### firewalld (CentOS/RHEL)
```bash
sudo firewall-cmd --permanent --add-port=8080/tcp
sudo firewall-cmd --reload
```

### ufw (Ubuntu/Debian)
```bash
sudo ufw allow 8080/tcp
sudo ufw reload
```

### iptables
```bash
sudo iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
sudo iptables-save > /etc/iptables/rules.v4
```

## 🌐 反向代理配置

### Nginx

创建配置文件 `/etc/nginx/sites-available/dsx-movie`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用站点：
```bash
sudo ln -s /etc/nginx/sites-available/dsx-movie /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Apache

启用必要模块：
```bash
sudo a2enmod proxy proxy_http
```

创建配置文件 `/etc/apache2/sites-available/dsx-movie.conf`:

```apache
<VirtualHost *:80>
    ServerName your-domain.com
    
    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:8080/
    ProxyPassReverse / http://127.0.0.1:8080/
</VirtualHost>
```

启用站点：
```bash
sudo a2ensite dsx-movie
sudo systemctl reload apache2
```

## 🔄 更新系统

### 使用一键安装脚本更新

再次运行安装脚本即可自动拉取最新代码：

```bash
sudo bash install.sh
```

脚本会检测到项目已存在，自动执行更新操作。

### 手动更新

```bash
cd /opt/dsx-movie-web
git pull origin ui-redesign
sudo systemctl restart dsx-movie
```

## ❓ 常见问题

### 1. 端口被占用

**问题**: `Address already in use`

**解决**:
```bash
# 查找占用端口的进程
sudo lsof -i :8080

# 停止进程或修改端口
sudo systemctl stop dsx-movie
# 然后修改 /etc/systemd/system/dsx-movie.service 中的PORT
```

### 2. 服务无法启动

**排查步骤**:
```bash
# 查看详细日志
sudo journalctl -u dsx-movie -n 100

# 检查Python依赖
pip3 list | grep -E "Flask|cryptography"

# 手动测试运行
cd /opt/dsx-movie-web
python3 app.py
```

### 3. 播放源无法播放

**排查步骤**:
1. 运行诊断工具：`python3 test_resolve.py`
2. 检查网络连接是否正常
3. 确认服务器能访问外网
4. 如果使用代理，尝试关闭代理

### 4. 权限问题

**问题**: `Permission denied`

**解决**:
```bash
# 确保脚本有执行权限
chmod +x install.sh

# 使用root权限运行
sudo bash install.sh
```

### 5. 无法访问服务

**排查步骤**:
1. 检查服务状态：`systemctl status dsx-movie`
2. 检查防火墙：`sudo firewall-cmd --list-ports` 或 `sudo ufw status`
3. 检查端口监听：`sudo netstat -tlnp | grep 8080`
4. 检查绑定地址：确认BIND设置为0.0.0.0而不是127.0.0.1

## 📞 技术支持

- **项目地址**: https://github.com/qiandali1999/dsx-movie-web
- **问题反馈**: 在GitHub上提交Issue

## 📜 许可证

本项目仅供学习交流使用。

## 🎉 更新日志

### v1.1.0 (2024-12-07)
- ✅ 修复播放源防盗链问题
- ✅ 添加页面级别referrer policy
- ✅ 改进后端URL判断逻辑
- ✅ 优化移动端UI
- ✅ 11/11播放源全部可用
- ✅ 添加播放源诊断工具
- ✅ 添加Linux一键安装脚本

### v1.0.0
- 🎉 初始版本发布
