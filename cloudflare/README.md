# Cloudflare部署指南

## 📋 目录结构

```
cloudflare/
├── pages/                      # Cloudflare Pages（前端）
│   └── public/
│       └── index.html         # 完整的前端HTML
├── workers/                    # Cloudflare Workers（API）
│   ├── src/
│   │   ├── index.js          # 主入口和路由
│   │   └── utils/
│   │       └── crypto.js     # AES加密工具
│   ├── package.json
│   └── wrangler.toml         # Workers配置
└── README.md                  # 本文件
```

---

## 🚀 快速开始

### 前置要求

1. **Cloudflare账号** - [注册](https://dash.cloudflare.com/sign-up)
2. **Node.js 16+** - 用于本地开发
3. **Wrangler CLI** - Cloudflare官方CLI工具
4. **Git** - 用于Pages部署

---

## 📦 部署步骤

### 第一步：部署Pages（前端）

#### 方式1：通过Git自动部署（推荐）

1. **推送代码到GitHub**

```bash
# 在项目根目录
git add cloudflare/
git commit -m "添加Cloudflare部署"
git push origin ui-redesign
```

2. **在Cloudflare Dashboard创建Pages项目**

- 访问: https://dash.cloudflare.com/
- 进入 **Pages** → **Create a project**
- 选择 **Connect to Git**
- 授权GitHub并选择仓库 `dsx-movie-web`
- 配置构建设置：
  - **Production branch**: `ui-redesign`
  - **Build output directory**: `cloudflare/pages/public`
  - **Build command**: 留空（静态文件无需构建）
- 点击 **Save and Deploy**

3. **等待部署完成**

部署完成后会得到一个URL，如：`https://dsx-movie.pages.dev`

#### 方式2：通过Wrangler CLI部署

```bash
cd cloudflare/pages

# 安装wrangler（如果还没有）
npm install -g wrangler

# 登录Cloudflare
wrangler login

# 部署
wrangler pages deploy public --project-name=dsx-movie
```

---

### 第二步：部署Workers（API）

#### 1. 安装依赖

```bash
cd cloudflare/workers
npm install
```

#### 2. 配置环境变量

Workers需要两个关键环境变量：

**方式A：通过wrangler secret设置（推荐）**

```bash
# 设置AES密钥（从Python服务器复制）
wrangler secret put AES_KEY
# 粘贴密钥的hex值，可以通过以下命令获取：
# python3 -c "from dsx_api import aes_key; print(aes_key().hex())"

# 设置原始DSX API地址（如果使用现有服务器作为后端）
wrangler secret put DSX_API_BASE
# 输入: https://your-vps-domain.com
```

**方式B：在wrangler.toml中设置（不推荐敏感信息）**

编辑 `wrangler.toml`，取消注释vars部分：

```toml
[vars]
AES_KEY = "你的32字节hex密钥"
DSX_API_BASE = "https://your-api.com"
```

#### 3. 获取AES密钥

从Python服务器获取密钥：

```bash
# SSH到服务器
ssh root@your-server

# 获取密钥
cd /opt/dsx-movie-web
python3 -c "from dsx_api import aes_key; print(aes_key().hex())"

# 复制输出的hex字符串
```

#### 4. 部署Workers

```bash
# 本地测试
npm run dev

# 部署到生产环境
npm run deploy
```

部署成功后会得到一个URL，如：`https://dsx-movie-api.yourname.workers.dev`

---

### 第三步：连接Pages和Workers

现在前端和API分别部署在：
- **Pages**: `https://dsx-movie.pages.dev`
- **Workers**: `https://dsx-movie-api.yourname.workers.dev`

需要修改前端，让API调用指向Workers。

#### 修改前端API地址

编辑 `cloudflare/pages/public/index.html`，找到API调用的地方，修改为：

```javascript
// 在<script>标签内，定义API_BASE
const API_BASE = 'https://dsx-movie-api.yourname.workers.dev';

// 修改所有API调用，从相对路径改为完整URL
// 例如：
// 旧: fetch('/api/nav')
// 新: fetch(`${API_BASE}/api/nav`)
```

**或者使用自定义域名（推荐）：**

1. 在Workers设置中添加自定义域名：`api.yourdomain.com`
2. 在Pages设置中添加自定义域名：`www.yourdomain.com`
3. 前端API_BASE设置为：`https://api.yourdomain.com`

#### 重新部署Pages

修改后，重新部署Pages：

```bash
cd cloudflare/pages
wrangler pages deploy public --project-name=dsx-movie
```

或通过Git推送自动部署。

---

## ⚙️ 配置选项

### Workers环境变量

| 变量名 | 类型 | 说明 | 必需 |
|--------|------|------|------|
| `AES_KEY` | Secret | AES-256密钥（hex格式） | ✅ |
| `DSX_API_BASE` | Secret | 原始DSX API地址 | ⚠️ 见说明 |

**关于DSX_API_BASE：**

有两种部署模式：

**模式1：使用现有Python服务器作为后端**
- 设置 `DSX_API_BASE` 为Python服务器地址
- Workers作为代理，转发请求到Python服务器
- **优点**：快速部署，无需重写API逻辑
- **缺点**：仍依赖VPS服务器

**模式2：完全Serverless（需要完整实现）**
- 不设置 `DSX_API_BASE`
- 在Workers中完整实现所有dsx_api逻辑
- **优点**：完全Serverless，无VPS依赖
- **缺点**：需要重写所有Python逻辑为JavaScript

**当前状态**：代码框架已搭建，建议先使用模式1快速部署，后续再逐步实现模式2。

---

## 🔧 自定义域名配置

### 为Pages配置自定义域名

1. 进入Pages项目设置
2. 点击 **Custom domains** → **Set up a domain**
3. 输入域名（如 `www.yourdomain.com`）
4. 按照提示添加DNS记录（CNAME）

### 为Workers配置自定义域名

1. 进入Workers项目设置
2. 点击 **Triggers** → **Custom Domains** → **Add Custom Domain**
3. 输入域名（如 `api.yourdomain.com`）
4. Cloudflare会自动配置DNS

---

## 🧪 本地开发

### 启动Workers本地开发服务器

```bash
cd cloudflare/workers
npm run dev
```

Workers会运行在 `http://localhost:8787`

### 测试API

```bash
# 测试导航API
curl http://localhost:8787/api/nav

# 测试列表API
curl http://localhost:8787/api/list?tid=1&page=1

# 测试搜索API
curl "http://localhost:8787/api/search?q=疾风劲草&page=1"
```

### 本地测试Pages

```bash
cd cloudflare/pages/public

# 使用Python简单HTTP服务器
python3 -m http.server 8080

# 访问 http://localhost:8080
```

---

## 📊 监控和日志

### 查看Workers日志

```bash
cd cloudflare/workers
npm run tail
```

或在Cloudflare Dashboard:
- Workers & Pages → 选择项目 → Logs

### 查看Pages部署日志

在Cloudflare Dashboard:
- Pages → 选择项目 → View build log

---

## ⚠️ 注意事项

### Workers限制

1. **CPU时间限制**
   - 免费版：10ms
   - 付费版：50ms
   - 确保API处理快速完成

2. **请求限制**
   - 免费版：100,000 请求/天
   - 超出后：$0.50/百万请求

3. **代码大小限制**
   - 免费版：1MB
   - 付费版：10MB

### Pages限制

1. **构建限制**
   - 免费版：500 次构建/月
   - 构建时间：20分钟/次

2. **文件大小**
   - 单个文件：25MB
   - 总项目大小：20,000 文件

3. **带宽**
   - 完全免费，无限制

---

## 🔄 更新部署

### 更新Pages

**方式1：Git自动部署**
```bash
# 修改 cloudflare/pages/public/index.html
git add cloudflare/pages/
git commit -m "更新前端"
git push
```

**方式2：手动部署**
```bash
cd cloudflare/pages
wrangler pages deploy public --project-name=dsx-movie
```

### 更新Workers

```bash
cd cloudflare/workers
# 修改代码后
npm run deploy
```

---

## 🐛 故障排除

### 问题1：Workers返回500错误

**可能原因：**
- AES_KEY未设置或不正确
- DSX_API_BASE配置错误

**解决：**
```bash
# 检查环境变量
wrangler secret list

# 重新设置密钥
wrangler secret put AES_KEY
```

### 问题2：CORS错误

**症状：** 浏览器控制台显示CORS错误

**原因：** Workers的CORS配置问题

**解决：** 检查 `index.js` 中的 `CORS_HEADERS` 配置

### 问题3：API超时

**原因：** Workers CPU时间超过限制

**解决方案：**
- 优化代码，减少计算量
- 使用缓存减少重复请求
- 考虑升级到付费版（50ms限制）

### 问题4：解析失败

**原因：** resolve API尚未完全实现

**解决：** 参考下面的"完善Workers API"部分

---

## 🚧 完善Workers API

当前Workers代码是一个基础框架，`/api/resolve` 端点需要进一步实现。

### 需要实现的部分

1. **完整的resolve_stream逻辑**
   - 处理不同的parse_api
   - coffee解析逻辑
   - 视频URL提取

2. **缓存机制**
   - 使用Workers KV存储缓存解析结果
   - 减少重复解析请求

3. **错误处理**
   - 更详细的错误信息
   - 重试机制

### 参考Python实现

完整实现请参考原Python代码：
- `dsx_api.py` 中的 `resolve_stream()` 函数
- `resolve_via_parse_api()` 函数
- `resolve_via_coffee()` 函数

---

## 💰 成本估算

### 免费额度

**Pages:**
- ✅ 无限带宽
- ✅ 500次构建/月
- ✅ 完全够用

**Workers:**
- ✅ 100,000 请求/天
- ✅ 10ms CPU时间/请求
- ⚠️ 高流量网站可能需要付费

### 付费版（如需要）

**Workers Paid Plan ($5/月):**
- 10,000,000 请求/月（包含）
- 50ms CPU时间/请求
- 超出：$0.50/百万请求

**预估：**
- 日均1万访问 → 免费版足够
- 日均10万访问 → 建议付费版
- 日均100万访问 → ~$15/月

---

## 📚 相关文档

- [Cloudflare Pages文档](https://developers.cloudflare.com/pages/)
- [Cloudflare Workers文档](https://developers.cloudflare.com/workers/)
- [Wrangler CLI文档](https://developers.cloudflare.com/workers/wrangler/)
- [原项目GitHub](https://github.com/qiandali1999/dsx-movie-web)

---

## 🆘 获取帮助

**遇到问题？**
1. 查看Cloudflare文档
2. 在GitHub提Issue
3. 检查Workers日志排查错误

**需要完整实现resolve API？**
- 参考Python代码 `dsx_api.py`
- 或继续使用混合部署模式（Workers代理到Python服务器）

---

## ✅ 部署检查清单

部署前确认：

- [ ] Cloudflare账号已创建
- [ ] Git仓库已推送cloudflare目录
- [ ] AES_KEY已从Python服务器获取
- [ ] Pages项目已创建并部署
- [ ] Workers项目已部署
- [ ] 环境变量已正确设置
- [ ] 前端API地址已更新
- [ ] 自定义域名已配置（可选）
- [ ] 本地测试通过

部署后验证：

- [ ] 访问Pages URL能看到前端界面
- [ ] 访问Workers URL能看到API信息
- [ ] 前端能正常调用API
- [ ] 搜索功能正常
- [ ] 播放功能正常（如已实现resolve）

---

**🎉 完成部署后，您的影视站将运行在Cloudflare全球CDN上，享受极速访问体验！**
