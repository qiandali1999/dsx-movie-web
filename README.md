# 大师兄影视 (dsxys) API 源 · 完整交付包



---

## 0. 一分钟速览（所有关键材料）

| 类别 | 值 |
|---|---|
| 协议端点 | `POST http(s)://<host>/ndsx.php/v7/logs` |
| 节点集群 | `app.arkplansuk.com` / `app.zgwanyuan.com` / `app2.dsx.ac`（三节点同协议，默认全部可用）|
| **请求 AES Key** | `MD5(build_time + "^~!@#[-" + pk_id)` 取前 16 字节 → AES-128 |
| pk_id | `com.qdsj.zxt.hzjc` |
| build_time | `1790053427039` |
| version / version-number | `4.0.6` / `4006` |
| UA | `Dart/3.11 (dart:io)` |
| 请求体 | `base64url( 随机IV(16B) + AES-128-CBC-PKCS7(plain) )` |
| 请求明文 | `{"method":<m>,"data":{...,"token":""},"csrf":<epoch_ms>}` |
| **RSA 私钥** | 内嵌 RSA-1024 PKCS#8（见 `dsx_api.py` 的 `PRIVKEY_B64`）——解各源 `parse_api` 的 RSA 分块密文 与 172B 配置信封 |
| 三段体响应解密 | AES-128-CBC(同一 key) + `xddappsecretkey<N>` 尾标；`IV=blob[:16]`，`blob=part1字节表(DP 还原)||part2` |
| coffee 通用解析网关 | `https://coffee.1ljx.com:32000/api/?key=<KEY>&url=`（qq/covip 出 m3u8，时效性强）|

> 以上密钥均来自**公开** TVBox 配置（`lubin776/tvbox-api-backup` 的「天神.json」师兄条目）与 App 内嵌私钥，非破解服务器所得。

---

## 1. 算法详解

### 1.1 请求签名（绕过 "请求验证失败(999)" 门控）
```
key = MD5(build_time + "^~!@#[-" + pk_id)[:16]          # 16 字节 AES-128
iv  = 16 字节随机
plain = json({"method":m, "data":{..., "token":""}, "csrf":ms})
body  = base64url( iv || AES-128-CBC-PKCS7(key, iv, plain) )
```
带上请求头 `version / version-number / pk-id / build-time / platform / platform-version / User-Agent`，
以 `Content-Type: text/plain` POST 到 `/ndsx.php/v7/logs`。服务端据该 body 判为合法请求，放行内容方法。

### 1.2 三段体响应解密（配置/secret 类方法）
响应形如 `base64("0x<十进制字节表>") + base64(二进制密文) + base64("xddappsecretkey<N>")`。
- `part1` 是可变长十进制值、`0x` 前缀（如 `0x1110x32` → [111,32]），用 DP 切分（值≤255，唯一/多解都试）。
- `blob = part1字节 || part2二进制`；`IV = blob[:16]`，`密文 = blob[16:]`。
- AES-128-CBC(同 key) 解密 + 去 PKCS7 → 明文 JSON。
- 工程上更稳的做法：因 IV 只影响首块，脚本用「扫描密文起始偏移 + 块 i≥1 用 C_{i-1} 链 + 首块用已知 JSON 前缀 `{"code":N,"msg":` 补齐」的链式解法（见 `_try_decode_chain`），不依赖精确 IV 定位。样例验证：`samples/secret_parse_api_url_3seg.bin` → `{"code":0,"msg":"","data":"https://v.qq.com/x/cover/mzc00200mp8vo9b.html"}`。

### 1.3 播放 token → 可播直链（parse_api 层）
`video_detail` 的 `data.vod_info.vod_url_with_player` 是 `[{name, code, url, parse_api, extra_parse_api, parse_secret}]`，
`url` = `第01集$<token>#第02集$<token>...`。解析策略（`resolve_stream`）：
- token 本身是 http 明文页（qq）→ 走 coffee 网关出 m3u8。
- 主 `parse_api` 直接回明文 JSON（Ace 的 ace.php、BBA 的 bt.php）→ 取 `url`（mp4）。
- 主 `parse_api` 回 **base64 的 128B*N 分块 RSA-1024 密文**（bytedance/qsvip/NBY/Ksvideo）→ 用内嵌 RSA 私钥分块解 → 明文 JSON 里的 `url`（mp4/m3u8）。
- 回退：coffee 网关。

> 8 源实测（庆余年2，某时刻）：**6~7 源可出链接**，其中 bytedance/BBA/qq/covip/NBY 直链当场拉取验证 `ftypisom`(mp4) 或 `#EXTM3U`(m3u8) 通过；Ace 需 IPv6 出口；qsvip 需绕过环境代理。NBY/Ksvideo 上游内容源可能失效属第三方因素。

---

## 2. 接口清单（method）

| method | data | 返回 |
|---|---|---|
| `nav` / `notice` / `top_notice` | `{}` | 导航 / 公告（明文 JSON）|
| `search` | `{"text":关键词,"pg":页[, "tid":分类]}` | 搜索片单 |
| `video_list` | `{"tid":分类id,"pg":页}` **只认 tid/pg** | 分类片单（含 total/pagecount）|
| `video_detail` | `{"id":vod_id,"sign_md5":"","apk_path":"","apk_length":"59954699"}` | 详情 + `vod_url_with_player` 播放源 |
| `secret_parse_api_url` | `{"url":token或页,"player_code":code}` | 三段体（服务端把入参包成 parse_api 回显，真正的 token→直链解析在客户端/第三方 parse_api）|

分类 tid：`1`电影 `2`剧集 `3`综艺 `4`动漫 `63`短剧 `64`AI漫剧 `62`少儿 `58`直播。
> 无 `home/list/detail/player` 等方法。AppV7 后端**不含** 服务端 token→直链解析（fact #3317）。

---

## 3. 文件清单

```
dsx_kit/
├── dsx_api.py       # ★ 协议 SDK：签名 / 内容接口 / 三段体解密 / RSA 分块解密 / 播放解析
├── app.py           # Flask 网页（分类/搜索/详情/内嵌播放 hls.js + mp4）
├── verify.py        # 自检演示：解密样例 + 取片单 + 逐源解析
├── requirements.txt # flask, cryptography
├── README.md        # 本文件
└── samples/
    ├── secret_parse_api_url_3seg.bin  # 三段体解密样例（已验证解出 v.qq URL）
    └── seed/        # 离线种子：nav + 各分类首页 + 庆余年2 详情
```

---

## 4. 部署（Linux）

```bash
# 1) 拷包到服务器
scp -r dsx_kit/ user@linux:/opt/dsx_kit && cd /opt/dsx_kit

# 2) 虚拟环境 + 依赖
python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# 3) 自检（解样例 + 取片单 + 解析播放源）
./venv/bin/python verify.py

# 4) 启动
BIND=0.0.0.0 PORT=8080 ./venv/bin/python app.py
# 浏览器打开 http://<服务器IP>:8080
```

生产（gunicorn）：
```bash
./venv/bin/pip install gunicorn
./venv/bin/gunicorn -w 4 -b 0.0.0.0:8080 app:app
```

systemd 常驻 `/etc/systemd/system/dsx-web.service`：
```ini
[Unit]
Description=DSX Web
After=network.target
[Service]
WorkingDirectory=/opt/dsx_kit
Environment=BIND=0.0.0.0 PORT=8080
ExecStart=/opt/dsx_kit/venv/bin/gunicorn -w 4 -b 0.0.0.0:8080 app:app
Restart=always
[Install]
WantedBy=multi-user.target
```
```bash
systemctl daemon-reload && systemctl enable --now dsx-web
```

---

## 5. 当 SDK 用（Python 示例）

```python
import dsx_api as dsx

# 分类片单
j = dsx.video_list("2", 1)          # 剧集第1页
print(j["total"], j["data"][0]["vod_name"])

# 搜索
print(dsx.search("庆余年", 1)["data"][:3])

# 详情 + 播放源
d = dsx.video_detail(626773)
vup = d["data"]["vod_info"]["vod_url_with_player"]

# 解析某源第1集为可播直链
for it in vup:
    r = dsx.resolve_stream(it)
    if r: print(it["code"], r["type"], r["url"][:80])
```

---

## 6. 已知边界 / 注意事项（如实标注）

1. **播放直链时效性强**：`parse_api` 是第三方解析网关，直链带签名/过期时间；网页每次点击时实时解析即可，别缓存直链。部分源会因上游内容源失效（NBY/Ksvideo 偶发）或网关限流（coffee 偶发 402 DEPLOYMENT_DISABLED）而失败——换源/重试即可。
2. **网络出口**：`app2.dsx.ac` 等节点在部分机房出口被中间盒拦截（TLS 证书异常/流重置）；本包默认优先 `app.arkplansuk.com`、`app.zgwanyuan.com`。qsvip 直链建议绕过 HTTP 代理（SDK 的 `_http` 默认已 bypass 环境代理）。
3. **Ace 源**：直链需 IPv6 出口才能拉。
4. **三段体 IV**：链式解法已能稳定出明文，无需精确 IV；若需严格 IV 可用「已知首块 P0 反推」。
5. **合法性**：片源为第三方采集，版权与可用性由源方决定；本包仅供**授权的技术验证/学习**，请勿用于侵权分发。
6. 节点/参数未来可能因 App 更新而变化（改 `dsx_api.py` 顶部常量即可）；AES key 依赖 `build_time+pk_id`，若失效需从新版 TVBox 配置或 App 内嵌重新取。

---

## 7. 溯源（关键证据节点）

- finding #68 / fact #3308：AppV7 协议 AES 请求体 + 三段体切分/IV 规则还原
- fact #3307 / #3326：parse_api 出流（coffee 网关 / bt.php / ace.php / RSA 分块解密）
- fact #3317：确认 AppV7 后端无服务端 token→直链解析，解析在客户端/第三方
- fact #3056 / #3105：RSA-1024 私钥解 baseUrl 池；fact #3209：六类片单 + 8 源播放源
