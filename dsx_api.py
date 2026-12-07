#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大师兄影视 (dsxys) AppV7 协议 SDK —— 一站式
逆向来源: 公开 TVBox 插件 csp_AppV7 (spider.jar) 的 com.github.catvod.spider.AppV7 + App 主 dex RSA

功能:
  1) 请求签名     : 构造 AES-128-CBC 请求体，绕过 /ndsx.php/v7/logs 的 "请求验证失败(999)" 门控
  2) 内容接口     : nav / notice / top_notice / search / video_list / video_detail -> 明文 JSON
  3) 三段体解密   : 配置/secret 类响应 (0x字节表+二进制+xddappsecretkey) 的 AES-128-CBC 离线解密
  4) 播放源解析   : video_detail 里的加密 token -> 通过各源 parse_api 出 m3u8/mp4 (含 RSA 分块解密)

依赖: cryptography
"""
import os, json, time, base64, hashlib, ssl, re, urllib.request, urllib.parse, urllib.error
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

# ============================ 一、常量（真实参数）============================
# 来自公开 TVBox 配置 lubin776/tvbox-api-backup/tvbox/天神.json 的「师兄」条目
PK_ID      = "com.qdsj.zxt.hzjc"
BUILD_TIME = "1790053427039"
VERSION    = "4.0.6"
VER_NUM    = "4006"
PLATFORM   = ""
PLAT_VER   = "TP1A.220624.014"
UA         = "Dart/3.11 (dart:io)"
APK_LEN    = "59954699"
SIGN_MD5   = "56a4bb80bd67422e9c5b48f003d445c8"   # 注: 实为仓库文件名, 非真签名; 内容接口不依赖它

# 节点集群（同协议, 任选其一可用即可）
HOSTS = [
    "http://app.arkplansuk.com/ndsx.php",
    "http://app.zgwanyuan.com/ndsx.php",
    "http://app2.dsx.ac/ndsx.php",
]

# 分类 tid -> 名称
CATEGORIES = {"1":"电影","2":"剧集","3":"综艺","4":"动漫","63":"短剧","64":"AI漫剧","62":"少儿","58":"直播"}

# App 内嵌 RSA-1024 私钥（PKCS#8 DER, base64）—— 解各源 parse_api 的 RSA 分块密文 + 172B 配置信封
PRIVKEY_B64 = ("MIICdgIBADANBgkqhkiG9w0BAQEFAASCAmAwggJcAgEAAoGBAO9omsi+ys7fmBH3w1d0DfvRAQlj0wLB1BI3Xsb9WSiu4lEc1Me+XubnzTxaQPCBbnuZURerRrO981n9GhsQkDcWmtW+X1mpCllOWt8bbnWwKPsHqemRFxncDWE/d0nA9yrZn6nLVy/J7DJ3cVJlIs9bNLArqEiR8KVrAf1PNSLXAgMBAAECgYBGPn3z2q8s5cP7uaOSHFYiBZ/1PlniXDa6JY7ked9YJX/35qqz9LJps6evRpf5OTDOiRyXAkUbZedqBu5K9KArSGVyxp/Vym4b0siEVeM8qq9Gbf74lHPH+L+X/NmXemydwZHR1lU9PiLJVMsh8o6aAazkB8ijZcsNMyYZUSH36QJBAPvHq511Uz45lx5BtVSZClcUnqPRFSmNnRdjATikDzFTObemnGJU3eL/7VIPWtjEj9LvGP/WyX6gyo1zKc8BRtUCQQDza9oFnSmMHPkvrll/zMxcy3FeOTW0hctBhdIMbBmjJJyhlfTmBOvxwm8I91F05ydkSZ1yLuLhAjLxbjqs2fD7AkB/KOHQvW+UTqu22ULGfiCNyFkyrSc9/EqphBQa0ijmJX1R9nCm7Ou/eLgYKK8eKW/l/WGn3IeZT4XdGJu185QdAkBthqmivQRktuSoP5qlllCdsCxiaPtxLoI2CTBpxnoCngab7g0zMiO3s/Sh5CYSo69lwHnHVrFe7M5fM2nTPHzhAkEAiJETUvYFwCVKNGTYMzUg7v3QblqYXB+IhzcU37sHZOn6a46V5eJDadavIvuEmoxJHWTybi+1ZkN7LeUUg4ylCw==")

# 第三方通用解析网关（qq / covip 出 m3u8 用；时效性强, key 可能失效）
COFFEE = "https://coffee.1ljx.com:32000/api/?key=b1e7d99f-48bb-4d9d-8640-84718d54757a&url="


# ============================ 二、请求签名 ============================
def aes_key(build_time=BUILD_TIME, pk_id=PK_ID) -> bytes:
    """AES-128 密钥 = MD5(build_time + '^~!@#[-' + pk_id) 前 16 字节"""
    return hashlib.md5((build_time + "^~!@#[-" + pk_id).encode()).digest()


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _aes_cbc_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    pad = 16 - (len(data) % 16)
    data = data + bytes([pad]) * pad
    e = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend()).encryptor()
    return e.update(data) + e.finalize()


def _aes_cbc_decrypt(key: bytes, iv: bytes, ct: bytes) -> bytes:
    d = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend()).decryptor()
    return d.update(ct) + d.finalize()


def build_body(method: str, data: dict) -> bytes:
    d = dict(data) if data else {}
    d.setdefault("token", "")
    obj = {"method": method, "data": d, "csrf": int(time.time() * 1000)}
    plain = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode()
    iv = os.urandom(16)
    ct = _aes_cbc_encrypt(aes_key(), iv, plain)
    return _b64url(iv + ct).encode()


def headers() -> dict:
    return {"User-Agent": UA, "Content-Type": "text/plain",
            "version": VERSION, "version-number": VER_NUM,
            "pk-id": PK_ID, "build-time": BUILD_TIME,
            "platform": PLATFORM, "platform-version": PLAT_VER}


def _http(url, body=None, method="POST", hdrs=None, timeout=30, proxy=False) -> bytes:
    """HTTP 请求。默认绕过环境代理(部分直链走代理会失败), 忽略 TLS 校验。"""
    req = urllib.request.Request(url, data=body, headers=hdrs or {}, method=method)
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    if proxy:
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
    else:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                             urllib.request.HTTPSHandler(context=ctx))
    try:
        r = opener.open(req, timeout=timeout)
        return r.read()
    except urllib.error.HTTPError as e:
        return e.read()


# ============================ 三、内容接口 ============================
def call(host: str, method: str, data: dict, timeout=30) -> bytes:
    """POST /ndsx.php/v7/logs, 返回原始响应体"""
    body = build_body(method, data)
    return _http(host.rstrip("/") + "/v7/logs", body=body, hdrs=headers(), method="POST", timeout=timeout)


def _first_alive(method: str, data: dict):
    """依次试各节点, 返回第一个明文 JSON"""
    for h in HOSTS:
        try:
            raw = call(h, method, data)
        except Exception:
            continue
        txt = raw.strip()
        if txt[:1] in (b"{", b"["):
            try:
                return json.loads(txt.decode("utf-8", "replace")), h
            except Exception:
                pass
    return None, None


def nav() -> dict:        return _first_alive("nav", {})[0]
def notice() -> dict:     return _first_alive("notice", {})[0]
def top_notice() -> dict: return _first_alive("top_notice", {})[0]


def search(text: str, pg: int = 1, tid=None) -> dict:
    data = {"text": text, "pg": pg}
    if tid is not None: data["tid"] = str(tid)
    return _first_alive("search", data)[0]


def video_list(tid, pg: int = 1) -> dict:
    # 注意: video_list 只认 tid / pg 两个参数名
    return _first_alive("video_list", {"tid": str(tid), "pg": pg})[0]


def video_detail(vod_id, sign_md5: str = "", apk_length: str = APK_LEN) -> dict:
    return _first_alive("video_detail", {"id": str(vod_id), "sign_md5": sign_md5,
                                         "apk_path": "", "apk_length": apk_length})[0]


# ============================ 四、三段体离线解密（配置/secret 类）============================
_MARK = base64.b64encode(b"xddappsecretkey")


def _b64pad(x: bytes) -> bytes:
    return x + b"=" * ((4 - len(x) % 4) % 4)


def _valid_pkcs7(P: bytes) -> bool:
    n = P[-1] if P else 0
    return 1 <= n <= 16 and P.endswith(bytes([n]) * n)


def _unpad(P: bytes) -> bytes:
    return P[:-P[-1]] if _valid_pkcs7(P) else P


def _dp_parse_byte_table(s: bytes):
    """part1 形如 b'0x1110x32...'（可变长十进制值, 前缀 0x）; 用 DP 唯一/全部切分, 每值<=255"""
    s = s.decode("latin1"); n = len(s); out = []

    def rec(i, acc):
        if i == n:
            out.append(list(acc)); return
        if not s.startswith("0x", i): return
        j = i + 2
        for L in (1, 2, 3):
            if j + L > n: break
            seg = s[j:j + L]
            if not seg.isdigit(): break
            v = int(seg)
            if v > 255: continue
            k = j + L
            if k == n or s.startswith("0x", k):
                acc.append(v); rec(k, acc); acc.pop()
    rec(0, []); return out


def _split_three_segment(head: bytes):
    """把三段体响应去掉尾部 xddappsecretkey 后, 切出 (part1_ascii, part2_binary) 候选列表。
    part1 是形如 b'0x1110x32...' 的可变长十进制字节表; part2 是二进制密文段。
    返回 [(p1_ascii_bytes, d2_binary_bytes), ...]（多候选, 由调用方尝试解密）。"""
    out = []
    # 形态 (a): part1 自带 '=' 填充, 两段可独立切分
    e = head.find(b"=")
    if e != -1:
        end = e
        while end < len(head) and head[end] == ord("="): end += 1
        if end < len(head):
            try:
                da = base64.b64decode(head[:end])
                db = base64.b64decode(_b64pad(head[end:]))
                if re.fullmatch(rb"(0x[0-9]+)+", da):
                    out.append((da, db))
            except Exception:
                pass
    # 形态 (b): 无缝拼接, 整段 decode 后按前缀 (0x[0-9]+)+ 切出 part1
    try:
        raw = base64.b64decode(_b64pad(head))
        m = re.match(rb"(0x[0-9]+)+", raw)
        if m and m.end() < len(raw):
            out.append((m.group(0), raw[m.end():]))
    except Exception:
        pass
    return out


def _ecb_decrypt_block(key, blk):
    d = Cipher(algorithms.AES(key), modes.ECB(), backend=default_backend()).decryptor()
    return d.update(blk) + d.finalize()


def _try_decode_chain(key, vb: bytes, d2: bytes):
    """稳健链式解密: blob=vb||d2, 扫描密文起始偏移 p, 块 i>=1 用 C_{i-1} 链解 (与 IV 无关),
    首块 P0 用固定 JSON 前缀候选补齐; 任一命中且能 json 解析即返回明文。"""
    blob = vb + d2
    P0_CANDS = [b'{"code":0,"msg":', b'{"code":1,"msg":', b'{"code":-1,"msg":',
                b'{"code":0,"data"', b'{"code":0,"msg":"']
    for p in range(0, len(blob)):
        ct = blob[p:]
        if len(ct) < 32 or len(ct) % 16:
            continue
        n = len(ct) // 16
        Ds = [_ecb_decrypt_block(key, ct[q * 16:(q + 1) * 16]) for q in range(n)]
        Ps = [None] + [bytes(x ^ y for x, y in zip(Ds[q], ct[(q - 1) * 16:q * 16])) for q in range(1, n)]
        if not _valid_pkcs7(Ps[n - 1]):
            continue
        # 块1..n-2 应为可打印 ASCII
        if not all(all(32 <= c < 127 for c in Ps[q]) for q in range(1, n - 1)):
            continue
        body = b"".join(Ps[1:])
        for P0 in P0_CANDS:
            try:
                txt = _unpad(P0 + body).decode("utf-8")
                json.loads(txt)
                return txt, {"off": p}
            except Exception:
                continue
    return None, None


def aes_decode_three_segment(resp: bytes, build_time=BUILD_TIME, pk_id=PK_ID):
    """解密配置/secret 类三段体响应, 返回 (明文str, info) 或 (None, None)。
    自动切 part1 十进制表(DP) + 稳健链式解密, 不依赖精确 IV 定位。"""
    key = aes_key(build_time, pk_id)
    s = resp.strip(); i = s.rfind(_MARK)
    if i < 0:
        return None, None
    head = s[:i]
    for p1, d2 in _split_three_segment(head):
        # 用 DP 还原 part1 字节表（多解都试）
        parses = _dp_parse_byte_table(p1)
        for toks in (parses or []):
            txt, info = _try_decode_chain(key, bytes(toks), d2)
            if txt:
                info["ntok"] = len(toks)
                return txt, info
        # 兜底: 不加 part1 前缀，直接对 d2 链式解
        txt, info = _try_decode_chain(key, b"", d2)
        if txt:
            return txt, info
    return None, None


# ============================ 五、RSA 分块解密（parse_api 部分源）============================
def _load_priv():
    return serialization.load_der_private_key(base64.b64decode(PRIVKEY_B64), password=None, backend=default_backend())


def _strip_pkcs1(raw: bytes):
    if raw[:2] not in (b"\x00\x01", b"\x00\x02"): return None
    idx = raw.find(b"\x00", 2)
    return raw[idx + 1:] if idx >= 0 else None


def _clean_b64(raw: bytes) -> bytes:
    s = re.sub(rb"[^A-Za-z0-9+/=]", b"", raw.strip()); s = re.sub(rb"=+$", b"", s)
    return base64.b64decode(s + b"=" * ((4 - len(s) % 4) % 4))


def rsa_decrypt_blocks(b64blob: bytes):
    """把 base64 的 128B*N 分块 RSA-1024 密文用内嵌私钥解成明文 bytes, 失败返回 None"""
    try:
        k = _load_priv(); n = k.private_numbers().public_numbers.n; d = k.private_numbers().d
        ct = _clean_b64(b64blob); out = b""
        if len(ct) % 128: return None
        for off in range(0, len(ct), 128):
            blk = ct[off:off + 128]
            raw = pow(int.from_bytes(blk, "big"), d, n).to_bytes(128, "big")
            msg = _strip_pkcs1(raw)
            if msg is None: return None
            out += msg
        return out
    except Exception:
        return None


# ============================ 六、播放源解析（token -> m3u8/mp4）============================
def _try_url_decode(token: str) -> str:
    return urllib.parse.quote(token, safe="")


def resolve_via_parse_api(parse_api: str, token: str, ua: str = "Mozilla/5.0", timeout=30):
    """调一个 parse_api（形如 http://host/xx/bt2.php?url=）拼 token, 解出 {url,type}"""
    url = parse_api + _try_url_decode(token)
    raw = _http(url, method="GET", hdrs={"User-Agent": ua}, timeout=timeout)
    txt = raw.strip()
    # a) 直接明文 JSON
    if txt[:1] in (b"{", b"["):
        try:
            return json.loads(txt.decode("utf-8", "replace"))
        except Exception:
            pass
    # b) base64 -> RSA 分块密文 -> 明文 JSON
    pt = rsa_decrypt_blocks(txt)
    if pt:
        try:
            return json.loads(pt.decode("utf-8", "replace"))
        except Exception:
            pass
    return None


def resolve_via_coffee(token: str, timeout=30):
    """第三方通用网关 coffee, 出 m3u8（时效性网关）"""
    url = COFFEE + _try_url_decode(token)
    raw = _http(url, method="GET", hdrs={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
    try:
        return json.loads(raw.decode("utf-8", "replace"))
    except Exception:
        return None


def first_episode_token(url_field: str) -> str:
    """'第01集$<token>#第02集$<token>...' -> 第1集 token"""
    ep = url_field.split("#")[0]
    return ep.split("$", 1)[1] if "$" in ep else ep


def resolve_stream(item: dict, token: str = None):
    """
    给定 video_detail 的一条 vod_url_with_player 项, 解析第1集为可播放直链。
    返回 {'url':..., 'type':..., 'via':...} 或 None
    路由策略（按源）:
      - token 本身是 http 明文页 (qq)              -> coffee 网关
      - 主 parse_api 明文 JSON (Ace)               -> 直接取 url
      - 主 parse_api RSA 块 (bytedance/NBY/qsvip/Ksvideo) -> RSA 私钥解 -> url
      - qq/covip 主 parse_api 是 AES 块            -> RSA 失败则回退 coffee
    """
    if token is None:
        token = first_episode_token(item.get("url", ""))
    code = item.get("code", "")
    candidates = []
    pa = item.get("parse_api"); ea = item.get("extra_parse_api", "")
    if pa: candidates.append(pa.split("\n")[0].strip())
    for line in ea.split("\n"):
        if line.strip(): candidates.append(line.strip())

    # token 是明文 http 页 -> 直接 coffee
    if token.startswith("http"):
        r = resolve_via_coffee(token)
        if r and r.get("url"):
            return {"url": r["url"], "type": r.get("type", "m3u8"), "via": "coffee"}

    # 逐个 parse_api 尝试（明文 JSON / RSA）
    for api in candidates:
        if "coffee.1ljx.com" in api:  # 该候选本身就是 coffee
            r = resolve_via_coffee(token)
            if r and r.get("url"):
                return {"url": r["url"], "type": r.get("type", "m3u8"), "via": "coffee"}
            continue
        ua = "Dart/3.11 (dart:io)" if code == "bytedance" else "Mozilla/5.0"
        try:
            r = resolve_via_parse_api(api, token, ua=ua)
        except Exception:
            r = None
        if r and r.get("url"):
            return {"url": r["url"], "type": r.get("type", "mp4" if r["url"].endswith(".mp4") else "m3u8"),
                    "via": api.split("/")[-1]}

    # 回退 coffee（对 qq/covip 体系有效）
    r = resolve_via_coffee(token)
    if r and r.get("url"):
        return {"url": r["url"], "type": r.get("type", "m3u8"), "via": "coffee"}
    return None


if __name__ == "__main__":
    print("aes_key =", aes_key().hex())
    print("== nav ==");   print(json.dumps(nav(), ensure_ascii=False)[:200])
    print("== video_list tid=2 ==")
    j = video_list("2", 1); print("total:", j.get("total"), "n:", len(j.get("data") or []))
    print("== search 庆余年 ==")
    print(json.dumps(search("庆余年", 1), ensure_ascii=False)[:200])
