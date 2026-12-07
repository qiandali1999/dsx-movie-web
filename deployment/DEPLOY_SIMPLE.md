# 🚀 DSX Web 宝塔部署 - 直连模式（极简版）

> 私人影视网站、流媒体直连、无缓存无反代

---

## 📋 5 分钟快速部署

### 前置条件
- 宝塔 Linux 面板已安装
- Python 3.8+、Nginx、已安装

### 部署步骤

#### 1️⃣ 准备文件

```bash
# SSH 连接到服务器
ssh root@<服务器IP>

# 创建部署目录
mkdir -p /www/dsx_kit
cd /www/dsx_kit

# 上传 dsx_kit 文件（通过宝塔或 scp）
# scp -r dsx_kit/ root@<IP>:/www/

# 检查文件完整性
ls -la
# 应该看到: app.py, dsx_api.py, verify.py, requirements.txt, samples/
```

#### 2️⃣ 安装依赖（1 分钟）

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活并安装
source venv/bin/activate
pip install -q flask cryptography gunicorn
deactivate
```

#### 3️⃣ 配置 Systemd（1 分钟）

```bash
# 复制服务配置
sudo cp deployment/dsx-web.service /etc/systemd/system/

# 启用并启动
sudo systemctl daemon-reload
sudo systemctl enable dsx-web
sudo systemctl start dsx-web

# 验证
sudo systemctl status dsx-web
# 应显示: active (running)
```

#### 4️⃣ 配置 Nginx（1 分钟）

在宝塔面板「网站」菜单：
```
1. 创建网站 → 选择域名
2. 点击网站 → 配置文件
3. 将 deployment/nginx.conf 的内容粘贴进去
4. 保存，Nginx 自动重载
```

或命令行：
```bash
sudo cp deployment/nginx.conf /www/server/nginx/conf/conf.d/dsx.conf
/www/server/nginx/sbin/nginx -t && /www/server/nginx/sbin/nginx -s reload
```

#### 5️⃣ 验证访问（1 分钟）

```bash
# 测试后端
curl http://127.0.0.1:8080/
# 返回 HTML 页面

# 访问网站
# 浏览器打开: http://<服务器IP>
# 或: http://dsx.yourdomain.com
```

✅ **完成！应用已运行**

---

## 🎯 核心特性（直连模式）

✅ **无缓存** - 所有请求直通后端，不走 Nginx 缓存  
✅ **无反代** - 流媒体文件（MP4/M3U8）直连源站，绕过应用服务器  
✅ **低延迟** - 2 个工作进程足够，快速响应  
✅ **简洁** - 仅需要 Flask + Gunicorn + Nginx，无复杂缓存  
✅ **私人** - 完全自主控制，数据流向清晰  

---

## 📊 架构图

```
用户浏览器
    ↓
 Nginx (80)
    ↓
  ├─ 元数据 API (/api/list, /api/detail, /api/resolve)
  │   ↓
  │  Flask 应用 (8080)
  │   ↓
  │  DSX API → 源站(app.arkplansuk.com)
  │   ↓
  │  返回直链 URL (MP4/M3U8)
  │   ↓
  │  浏览器
  │
  └─ 视频播放 (直连源站，绕过应用)
      ↓
     MP4/M3U8 源站
```

---

## 🔧 常用命令

```bash
# 查看状态
sudo systemctl status dsx-web

# 重启应用
sudo systemctl restart dsx-web

# 查看日志
sudo journalctl -u dsx-web -f

# 检查端口
netstat -tlnp | grep 8080

# Nginx 重载
/www/server/nginx/sbin/nginx -s reload
```

---

## 🌐 配置域名 + HTTPS

### DNS 配置
在域名商添加 A 记录：
```
主机记录: dsx
记录值: <你的服务器IP>
```

### SSL 证书
宝塔面板 → 网站 → SSL → Let's Encrypt 免费证书

### 强制 HTTPS（可选）
编辑 Nginx 配置，添加：
```nginx
if ($scheme = http) {
    return 301 https://$server_name$request_uri;
}
```

---

## 📁 文件说明

```
deployment/
├── dsx-web.service     ← Systemd 配置
├── nginx.conf          ← Nginx 配置（直连模式）
├── deploy.sh           ← 一键部署脚本（可选）
├── startup.sh          ← 启动/重启脚本
├── DEPLOY_SIMPLE.md    ← 本文件（极简指南）
└── DEPLOY_GUIDE.md     ← 详细指南（可参考）
```

---

## ⚠️ 注意事项

### 1. 源站可用性
确保源站节点可访问：
```bash
curl -I http://app.arkplansuk.com/ndsx.php/v7/logs
```

若失效，编辑 `dsx_api.py`：
```python
HOSTS = [
    "http://app.arkplansuk.com/ndsx.php",
    "http://app.zgwanyuan.com/ndsx.php",
    "http://app2.dsx.ac/ndsx.php",
]
```

### 2. 视频播放时效性
直链 URL 通常有有效期（几小时到几天），这是源站决定的，不可缓存。

### 3. 防火墙规则
确保宝塔防火墙允许 80/443 端口：
```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

### 4. 私人网站保护（可选）
若要限制访问，编辑 `app.py` 添加认证：
```python
from flask_httpauth import HTTPBasicAuth

auth = HTTPBasicAuth()
@auth.verify_password
def verify(username, password):
    return username == "admin" and password == "your_password"

@app.route("/")
@auth.login_required
def index():
    ...
```

---

## 🔍 故障排查

### 502 Bad Gateway
```bash
# 检查应用是否运行
ps aux | grep gunicorn

# 查看错误日志
sudo journalctl -u dsx-web -n 50

# 重启
sudo systemctl restart dsx-web
```

### 访问超时
```bash
# 检查 Nginx 配置
/www/server/nginx/sbin/nginx -t

# 检查防火墙
sudo ufw status
```

### 视频无法播放
1. 确认源站可访问
2. 在浏览器控制台查看直链是否有效（F12 → Network）
3. 若直链失效，重新解析（刷新页面）

---

## 📈 性能调优

### 增加工作进程
编辑 `/etc/systemd/system/dsx-web.service`，改 `--workers`：
```ini
--workers 4         # 低配改 2，高配改 4+（= CPU核数）
```

然后重启：
```bash
sudo systemctl daemon-reload && sudo systemctl restart dsx-web
```

### 增加 Nginx 连接数
编辑 Nginx 配置：
```nginx
upstream dsx_app {
    server 127.0.0.1:8080;
    keepalive 32;      # ← 改成 64 或更大
}
```

---

## 🎓 下一步

1. **基础部署** ← 你在这里（5 分钟）
2. **验证访问** - 浏览器打开 http://服务器IP
3. **配置域名** - DNS + SSL（15 分钟）
4. **性能优化** - 根据需要调整 workers 数
5. **安全加固** - 添加访问控制、定期备份

---

## 💡 Tips

- **离线模式**：若源站不可达，应用会自动使用 `samples/seed/` 中的离线样例数据
- **日志查看**：`sudo journalctl -u dsx-web -f` 实时查看
- **快速重启**：`sudo systemctl restart dsx-web`
- **测试直链**：直接在浏览器复制 URL 测试是否有效

---

**🎉 部署完成！祝你享受私人影视网站！**

有问题？查看详细指南：
```bash
cat deployment/DEPLOY_GUIDE.md
```
