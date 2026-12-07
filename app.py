#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大师兄影视 · 视频网页（Linux 部署）优化版
- 后端: Flask, 调 dsx_api.py 取片单/详情, 并调用 resolve_stream 给出可播直链
- 前端: 分类 / 搜索 / 详情 / 内嵌 HLS 播放 (hls.js) + mp4 直链
- 优化:
  1) 缓存API响应，减少重复请求
  2) 分页加载剧集，避免一次性加载全部
  3) 预解析播放源，加快点击播放速度
运行: BIND=0.0.0.0 PORT=8080 python app.py
"""
import os, json, time, hashlib, threading
from flask import Flask, request, jsonify, render_template_string
from functools import lru_cache
from threading import Lock, Semaphore
import dsx_api as dsx

app = Flask(__name__)
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "seed")

# 缓存系统
_cache = {}
_cache_lock = Lock()
_resolve_semaphore = Semaphore(3)  # 最多同时3个解析请求
CACHE_TTL = 600  # 10分钟缓存

def _cached_load(key, loader, ttl=CACHE_TTL):
    """简单的缓存装饰器"""
    with _cache_lock:
        if key in _cache:
            data, exp_time = _cache[key]
            if time.time() < exp_time:
                return data

        data = loader()
        _cache[key] = (data, time.time() + ttl)
        return data

def _seed(name):
    try:
        return json.load(open(os.path.join(SEED, name), encoding="utf-8"))
    except Exception:
        return None

INDEX_HTML = r"""
<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>大师兄影视 · 网页版</title>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1"></script>
<style>
 *{box-sizing:border-box}
 body{font-family:system-ui,-apple-system,"PingFang SC",sans-serif;margin:0;background:#0a0e27;color:#e0e0e0;overflow-x:hidden}
 header{padding:12px 16px;background:#111;position:sticky;top:0;z-index:99;display:flex;gap:12px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #222}
 h1{font-size:18px;margin:0;color:#ffd24a;font-weight:700;white-space:nowrap}
 .cats{display:flex;gap:16px;overflow-x:auto;padding-bottom:4px;flex:1}
 .cats a{color:#999;text-decoration:none;font-size:13px;cursor:pointer;padding:4px 8px;white-space:nowrap;transition:.2s;border-bottom:2px solid transparent}
 .cats a:hover{color:#ffd24a}
 .cats a.on{color:#ffd24a;border-bottom-color:#ffd24a;font-weight:700}
 input[type=text]{padding:8px 12px;border-radius:8px;border:1px solid #333;background:#1a1a1a;color:#e0e0e0;width:min(200px,100%);font-size:13px}
 button{padding:8px 16px;border-radius:8px;border:0;background:#ffd24a;color:#111;font-weight:700;cursor:pointer;font-size:13px;transition:.2s}
 button:hover{background:#ffe44a;transform:translateY(-1px)}
 button:disabled{background:#666;cursor:not-allowed;transform:none}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:12px;padding:14px}
 .card{background:#1a1a1a;border-radius:12px;overflow:hidden;cursor:pointer;transition:.2s;border:1px solid #222;position:relative}
 .card:hover{transform:translateY(-2px);background:#222;border-color:#333}
 .card img{width:100%;height:200px;object-fit:cover;display:block;background:#000;transition:.3s}
 .card:hover img{transform:scale(1.02)}
 .card .t{padding:8px;font-size:13px;line-height:1.4;min-height:40px;color:#fff}
 .card .r{position:absolute;top:8px;right:8px;background:rgba(255,210,74,.95);color:#111;padding:4px 8px;border-radius:4px;font-size:11px;font-weight:700;max-width:80px;text-align:center;line-height:1.2}
 .tags{display:flex;gap:8px;margin:4px 0;flex-wrap:wrap}
 .tag{background:#222;color:#aaa;padding:3px 8px;border-radius:4px;font-size:11px;white-space:nowrap}
 #detail{position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.95);z-index:999;overflow-y:auto;padding-bottom:20px;animation:slideIn .3s}
 @keyframes slideIn{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:translateY(0)}}
 .dhead{display:flex;gap:16px;padding:16px;background:linear-gradient(to bottom,#1a1a1a,#111);border-bottom:1px solid #222}
 .dhead img{width:120px;height:160px;border-radius:8px;object-fit:cover;flex-shrink:0;box-shadow:0 4px 12px rgba(0,0,0,.5)}
 .dinfo{flex:1;display:flex;flex-direction:column;justify-content:space-between}
 .dinfo h2{margin:0 0 8px 0;font-size:20px;color:#ffd24a;font-weight:700}
 .dinfo p{margin:4px 0;font-size:13px;color:#aaa;line-height:1.6}
 .dinfo p strong{color:#fff;font-weight:600}
 .play-controls{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
 .dtabs{display:flex;gap:16px;padding:16px;border-bottom:1px solid #222;position:sticky;top:0;background:#111;z-index:98;overflow-x:auto}
 .dtabs a{color:#999;text-decoration:none;cursor:pointer;padding:8px 12px;border-radius:6px;transition:.2s;white-space:nowrap;font-size:14px}
 .dtabs a:hover{background:#222}
 .dtabs a.on{color:#ffd24a;background:#222;font-weight:700}
 .box{padding:16px}
 .src{background:#1a1a1a;padding:12px;margin-bottom:8px;border-radius:8px;border-left:3px solid #ffd24a;font-size:12px;line-height:1.6}
 .src .name{color:#ffd24a;font-weight:700;display:block;margin-bottom:4px}
 .src .info{color:#999;font-size:11px;margin-bottom:4px}
 .src a{color:#8fd;word-break:break-all}
 .src button{padding:4px 12px;font-size:12px}
 .close{position:fixed;top:16px;right:16px;width:40px;height:40px;border-radius:50%;background:rgba(51,51,51,.95);border:none;color:#ffd24a;font-size:28px;cursor:pointer;display:flex;align-items:center;justify-content:center;z-index:1000;backdrop-filter:blur(8px)}
 .close:hover{background:rgba(68,68,68,.95)}
 video{width:100%;max-height:70vh;background:#000;border-radius:8px;margin:12px 0}
 .episodes{display:grid;grid-template-columns:repeat(auto-fill,minmax(80px,1fr));gap:8px;margin-top:12px}
 .ep{background:#1a1a1a;padding:10px;border-radius:6px;text-align:center;cursor:pointer;border:1px solid #333;transition:.2s;font-size:13px;color:#fff}
 .ep:hover{background:#ffd24a;color:#111;border-color:#ffd24a;transform:translateY(-1px)}
 .ep.loading{opacity:.5;cursor:wait}
 .ep-loading{color:#999;padding:16px;text-align:center;font-size:13px;display:flex;align-items:center;justify-content:center;gap:8px}
 .load-more{text-align:center;padding:16px}
 .load-more button{margin:0 auto}
 .spinner{display:inline-block;width:16px;height:16px;border:2px solid #333;border-top-color:#ffd24a;border-radius:50%;animation:spin .6s linear infinite}
 @keyframes spin{to{transform:rotate(360deg)}}
 @keyframes pulse{0%,100%{opacity:.6}50%{opacity:1}}
 .playbtn{background:#4a9;color:#fff;border:none}
 .playbtn:hover{background:#5ba;transform:translateY(-1px)}
</style></head><body>
<header>
  <h1>大师兄影视</h1>
  <div class="cats" id="cats"></div>
  <span style="flex:1"></span>
  <input type="text" id="q" placeholder="搜索片名…" onkeydown="if(event.key==='Enter')doSearch()">
  <button onclick="doSearch()">搜索</button>
</header>
<div id="list"></div>
<div id="detail" style="display:none"></div>
<button class="close" id="closeBtn" onclick="closeDetail()" style="display:none">✕</button>
<script>
 // ============ 内存缓存优化 ============
 const cache = new Map();
 const CACHE_TIME = 10 * 60 * 1000; // 10分钟

 function getCached(key) {
   const item = cache.get(key);
   if (item && Date.now() - item.time < CACHE_TIME) return item.data;
   cache.delete(key);
   return null;
 }

 function setCached(key, data) {
   cache.set(key, { data, time: Date.now() });
 }

 // ============ 全局状态 ============
 let curDetail = null;
 let episodeCache = {}; // 存储每部影视的剧集
 const preResolvedUrls = new Map(); // 预解析缓存

 // ============ 初始化 ============
 async function init() {
   const cats = await fetch("/api/nav").then(r => r.json()).catch(() => ({data: {}}));
   const html = Object.entries(cats.data || {}).map(([k, v]) =>
     `<a onclick="doCat('${v}')">${v}</a>`
   ).join("");
   document.getElementById("cats").innerHTML = html;
   doCat(Object.keys(cats.data || {}).map(k => cats.data[k])[0] || "电影");
 }

 async function doCat(cat) {
   const cached = getCached(`cat_${cat}`);
   if (cached) {
     showList(cached, cat);
     return;
   }

   const r = await fetch("/api/list?cat=" + encodeURIComponent(cat)).then(r => r.json()).catch(() => ({data: []}));
   const data = r.data || [];
   setCached(`cat_${cat}`, data);
   showList(data, cat);
 }

 function showList(list, cat) {
   const html = list.map(v => `
     <div class="card" onclick="showDetail('${v.vod_id}')">
       <img src="${v.vod_pic}" alt="${v.vod_name}" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22140%22 height=%22200%22%3E%3Crect fill=%22%23222%22 width=%22140%22 height=%22200%22/%3E%3C/svg%3E'">
       <div class="t">${v.vod_name}</div>
       <div class="r">${v.vod_remarks || ""}</div>
     </div>
   `).join("");
   document.getElementById("list").innerHTML = `<div class="grid">${html}</div>`;

   // 更新分类样式
   if (cat) {
     document.querySelectorAll(".cats a").forEach(a => {
       a.classList.remove("on");
       if (a.textContent.trim() === cat.trim()) {
         a.classList.add("on");
       }
     });
   }
 }

 async function doSearch() {
   const q = document.getElementById("q").value;
   if (!q) return;

   const cached = getCached(`search_${q}`);
   if (cached) { showList(cached); return; }

   const r = await fetch("/api/search?wd=" + encodeURIComponent(q)).then(r => r.json()).catch(() => ({data: []}));
   const data = r.data || [];
   setCached(`search_${q}`, data);
   showList(data);
 }

 async function showDetail(id) {
   // 立即显示快速UI骨架，不要等待详情加载
   showDetailSkeleton(id);

   // 检查缓存
   const cached = getCached(`detail_${id}`);
   if (cached) {
     displayDetail(cached);
     return;
   }

   // 后台加载详情
   try {
     const r = await fetch("/api/detail?id=" + id).then(r => r.json());
     if (r.code === 1) {
       setCached(`detail_${id}`, r);
       displayDetail(r);
     }
   } catch (e) {
     console.error("详情加载失败:", e);
   }
 }

 function showDetailSkeleton(id) {
   // 快速显示骨架屏
   const html = `
     <div class="dhead">
       <div style="width:120px;height:160px;background:#1a1a1a;border-radius:8px;flex-shrink:0;animation:pulse 1.5s infinite"></div>
       <div class="dinfo">
         <div style="height:24px;background:#222;border-radius:4px;width:60%;margin-bottom:12px;animation:pulse 1.5s infinite"></div>
         <div style="height:16px;background:#222;border-radius:4px;margin-bottom:8px;width:40%;animation:pulse 1.5s infinite"></div>
         <div style="height:16px;background:#222;border-radius:4px;margin-bottom:8px;width:50%;animation:pulse 1.5s infinite"></div>
       </div>
     </div>
     <style>
       @keyframes pulse{0%,100%{opacity:.6}50%{opacity:1}}
     </style>
   `;
   document.getElementById("detail").innerHTML = html;
   document.getElementById("detail").style.display = "block";
   document.getElementById("closeBtn").style.display = "flex";
   document.body.style.overflow = "hidden";
 }

 function displayDetail(r) {
   curDetail = r;
   const v = r.data.vod_info;
   const players = v.vod_url_with_player || [];

   let html = `
     <div class="dhead">
       <img src="${v.vod_pic}" alt="${v.vod_name}" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22120%22 height=%22160%22%3E%3Crect fill=%22%23222%22 width=%22120%22 height=%22160%22/%3E%3C/svg%3E'">
       <div class="dinfo">
         <div>
           <h2>${v.vod_name}</h2>
           <p><strong>年代:</strong> ${v.vod_year || "未知"}</p>
           <p><strong>地区:</strong> ${v.vod_area || "未知"}</p>
           <p><strong>演员:</strong> ${(v.vod_actor?.substring(0, 60) || "暂无")}${v.vod_actor?.length > 60 ? "..." : ""}</p>
         </div>
         <div class="play-controls">
           ${players.map((p, i) => `<button onclick="playSource(${i})" class="playbtn">▶ ${p.name}</button>`).join("")}
         </div>
       </div>
     </div>
     <div class="box">
       <p style="color:#999;font-size:12px;line-height:1.6;margin:0">${(v.vod_content?.substring(0, 200) || "")}${v.vod_content?.length > 200 ? "..." : ""}</p>
     </div>
     <div class="dtabs">
       <a class="on" onclick="showEpisodes(this)">选集</a>
       <a onclick="showInfo(this)">详情</a>
     </div>
     <div id="epbox" class="box">
       <div class="ep-loading"><div class="spinner"></div> 加载中...</div>
     </div>
   `;

   document.getElementById("detail").innerHTML = html;

   // 异步加载剧集
   setTimeout(() => showEpisodes(document.querySelector(".dtabs a.on")), 100);

   // 暂时禁用预解析，避免429错误
   // preResolveStreams(players);
 }

 function showEpisodes(tab) {
   document.querySelectorAll(".dtabs a").forEach(a => a.classList.remove("on"));
   tab.classList.add("on");

   const v = curDetail.data.vod_info;
   const players = v.vod_url_with_player || [];

   let html = "";
   for (const player of players) {
     const eps = player.url?.split("#").filter(Boolean) || [];  // 修复：改为 player.url
     if (eps.length === 0) continue;

     const dispName = `${player.name} (${eps.length}集)`;

     html += `<div style="margin-bottom:20px">
       <div style="color:#ffd24a;font-weight:700;margin-bottom:8px;font-size:14px">${dispName}</div>
       <div class="episodes" id="eps_${player.code}">`;

     const pageSize = 30;
     const pages = Math.ceil(eps.length / pageSize);

     for (let i = 0; i < Math.min(pageSize, eps.length); i++) {
       const ep = eps[i];
       const epName = ep.split("$")[0] || `第${String(i+1).padStart(2, '0')}集`;
       html += `<div class="ep" onclick="playEp(this,'${player.code}',${i})">${epName}</div>`;
     }

     if (pages > 1) {
       html += `</div><div class="load-more"><button onclick="loadMoreEpisodes('${player.code}', 1, ${pages})">加载更多 (${eps.length}集)</button></div><div class="episodes" id="eps_more_${player.code}"></div>`;
     } else {
       html += "</div>";
     }
     html += "</div>";
   }

   if (!html) {
     html = '<p style="color:#999;padding:20px;text-align:center">该影片暂无剧集信息</p>';
   }

   document.getElementById("epbox").innerHTML = html;
 }

 function loadMoreEpisodes(code, page, maxPages) {
   if (page >= maxPages) return;

   const v = curDetail.data.vod_info;
   const player = v.vod_url_with_player.find(p => p.code === code);
   if (!player) return;

   const eps = player.url?.split("#").filter(Boolean) || [];  // 修复：改为 player.url
   const pageSize = 30;
   const start = page * pageSize;
   const end = Math.min(start + pageSize, eps.length);

   let html = document.getElementById(`eps_more_${code}`)?.innerHTML || "";
   for (let i = start; i < end; i++) {
     const ep = eps[i];
     const epName = ep.split("$")[0] || `第${String(i+1).padStart(2, '0')}集`;
     html += `<div class="ep" onclick="playEp(this,'${code}',${i})">${epName}</div>`;
   }

   const container = document.getElementById(`eps_more_${code}`);
   if (container) container.innerHTML = html;

   if (end < eps.length) {
     document.querySelector(".load-more button").onclick = () => loadMoreEpisodes(code, page + 1, maxPages);
   } else {
     document.querySelector(".load-more").style.display = "none";
   }
 }

 async function playEp(elem, code, idx) {
   const v = curDetail.data.vod_info;
   const player = v.vod_url_with_player.find(p => p.code === code);
   if (!player) return;

   if (elem) elem.classList.add("loading");

   const cacheKey = `${code}_${idx}`;
   if (preResolvedUrls.has(cacheKey)) {
     playUrl(preResolvedUrls.get(cacheKey), player);
     if (elem) elem.classList.remove("loading");
     return;
   }

   const wrap = document.getElementById("epbox");

   // 显示加载提示
   if (!wrap.querySelector("video")) {
     wrap.insertAdjacentHTML("afterbegin", '<div class="ep-loading"><div class="spinner"></div> 解析中...</div>');
   }

   try {
     const r = await fetch("/api/resolve", {
       method: "POST",
       headers: {"Content-Type": "application/json"},
       body: JSON.stringify({
         item: {
           url: player.url,  // 完整的URL字符串
           code: player.code,
           parse_api: player.parse_api,
           parse_secret: player.parse_secret,
           extra_parse_api: player.extra_parse_api,
           name: player.name,
           core_params: player.core_params,
           headers: player.headers
         },
         episode_index: idx,  // 集数索引
         token: ""
       })
     }).then(r => r.json());

     wrap.querySelector(".ep-loading")?.remove();

     if (r.url) {
       preResolvedUrls.set(cacheKey, r.url);
       playUrl(r.url, player);
     } else {
       console.error("解析失败:", r);
       const errorMsg = r.error || '未知错误';
       wrap.insertAdjacentHTML("afterbegin", `<p style="color:#f44;padding:12px;text-align:center;background:#2a2a2a;border-radius:8px;margin:12px 0">解析失败: ${errorMsg}</p>`);
       setTimeout(() => wrap.querySelector('p[style*="color:#f44"]')?.remove(), 5000);
     }
   } catch (e) {
     console.error("解析失败:", e);
     wrap.querySelector(".ep-loading")?.remove();
     wrap.insertAdjacentHTML("afterbegin", '<p style="color:#f44;padding:12px;text-align:center;background:#2a2a2a;border-radius:8px;margin:12px 0">网络错误，请重试</p>');
     setTimeout(() => wrap.querySelector('p[style*="color:#f44"]')?.remove(), 5000);
   }

   if (elem) elem.classList.remove("loading");
 }

 function playUrl(url, player) {
   const wrap = document.getElementById("epbox");

   // 移除所有旧的video元素，避免多个播放窗口
   wrap.querySelectorAll("video").forEach(v => {
     if (v.hls) v.hls.destroy();  // 销毁旧的HLS实例
     v.remove();
   });

   const video = document.createElement("video");
   video.controls = true;
   video.autoplay = true;
   video.style.width = "100%";
   video.style.maxHeight = "70vh";
   video.style.background = "#000";
   video.style.borderRadius = "8px";
   video.style.margin = "12px 0";

   if (url.endsWith(".m3u8")) {
     // 修复：应该是 Hls 而不是 HLS
     if (typeof Hls !== 'undefined' && Hls.isSupported()) {
       const hls = new Hls();
       hls.loadSource(url);
       hls.attachMedia(video);
       video.hls = hls;  // 保存引用以便后续销毁
       hls.on(Hls.Events.ERROR, (event, data) => {
         console.error('HLS错误:', data);
       });
     } else if (video.canPlayType('application/vnd.apple.mpegurl')) {
       // Safari等浏览器原生支持HLS
       video.src = url;
     } else {
       console.error('浏览器不支持HLS播放');
     }
   } else {
     video.src = url;
   }

   wrap.insertBefore(video, wrap.firstChild);
 }

 function preResolveStreams(players) {
   const v = curDetail.data.vod_info;

   players.forEach((player, pIdx) => {
     const eps = player.url?.split("#").filter(Boolean) || [];
     const promises = [];
     for (let i = 0; i < Math.min(3, eps.length); i++) {
       const fullEp = eps[i];
       const cacheKey = `${player.code}_${i}`;
       if (!preResolvedUrls.has(cacheKey)) {
         promises.push(
           fetch("/api/resolve", {
             method: "POST",
             headers: {"Content-Type": "application/json"},
             body: JSON.stringify({
               item: {
                 vod_url: fullEp,
                 vod_name: v.vod_name,
                 parse_api: player.parse_api,
                 parse_secret: player.parse_secret,
                 code: player.code,
                 name: player.name,
                 core_params: player.core_params,
                 headers: player.headers
               },
               token: ""
             })
           }).then(r => r.json()).then(r => {
             if (r.url) preResolvedUrls.set(cacheKey, r.url);
           }).catch(() => {})
         );
       }
     }
     Promise.all(promises.slice(0, 3));
   });
 }

 function showInfo(tab) {
   document.querySelectorAll(".dtabs a").forEach(a => a.classList.remove("on"));
   tab.classList.add("on");

   const v = curDetail.data.vod_info;
   const html = `
     <div style="line-height:1.8;font-size:13px">
       <p><strong>年代:</strong> ${v.vod_year || "未知"}</p>
       <p><strong>地区:</strong> ${v.vod_area || "未知"}</p>
       <p><strong>类型:</strong> ${v.vod_class || "未知"}</p>
       <p><strong>导演:</strong> ${v.vod_director || "未知"}</p>
       <p><strong>演员:</strong> ${v.vod_actor || "未知"}</p>
       <p><strong>简介:</strong></p>
       <p style="color:#999;line-height:1.6">${v.vod_content || "暂无"}</p>
     </div>
   `;
   document.getElementById("epbox").innerHTML = html;
 }

 function playSource(idx) {
   if (!curDetail) return;
   const players = curDetail.data.vod_info.vod_url_with_player || [];
   if (idx >= players.length) return;

   const player = players[idx];
   const eps = player.url?.split("#").filter(Boolean) || [];  // 修复：改为 player.url
   if (eps.length) playEp(null, player.code, 0);
 }

 function closeDetail() {
   document.getElementById("detail").style.display = "none";
   document.getElementById("closeBtn").style.display = "none";
   document.body.style.overflow = "auto";
 }

 init();
</script>
</body></html>
"""


# ==================== Flask 路由 ====================

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/api/nav")
def api_nav():
    """获取分类导航"""
    def loader():
        try:
            # 使用dsx_api的nav函数
            result = dsx.nav()
            if result:
                # 转换为前端需要的格式
                return {"code": 1, "data": dsx.CATEGORIES}
        except Exception as e:
            print(f"[ERR] nav: {e}")

        # 返回默认分类
        return {"code": 1, "data": dsx.CATEGORIES}

    return jsonify(_cached_load("nav", loader, 3600))


@app.route("/api/list")
def api_list():
    """获取分类列表"""
    cat = request.args.get("cat", "电影")
    page = int(request.args.get("page", "1"))

    # 将分类名称转换为tid
    tid_map = {v: k for k, v in dsx.CATEGORIES.items()}
    tid = tid_map.get(cat, "1")  # 默认电影

    cache_key = f"list_{tid}_{page}"

    def loader():
        try:
            # 使用dsx_api的video_list函数
            result = dsx.video_list(tid, page)
            if result and result.get("code") == 1:
                return result
        except Exception as e:
            print(f"[ERR] list {cat}: {e}")

        # 尝试从seed数据获取
        if page == 1:
            seed_data = _seed(f"list_{tid}.json")
            if seed_data:
                return seed_data

        return {"code": 0, "data": [], "msg": "加载失败"}

    return jsonify(_cached_load(cache_key, loader, 600))


@app.route("/api/search")
def api_search():
    """搜索影视"""
    wd = request.args.get("wd", "").strip()
    page = int(request.args.get("page", "1"))

    if not wd:
        return jsonify({"code": 0, "data": [], "msg": "搜索关键词为空"})

    cache_key = f"search_{wd}_{page}"

    def loader():
        try:
            # 使用dsx_api的search函数
            result = dsx.search(wd, page)
            if result and result.get("code") == 1:
                return result
        except Exception as e:
            print(f"[ERR] search '{wd}': {e}")

        return {"code": 0, "data": [], "msg": "搜索失败"}

    return jsonify(_cached_load(cache_key, loader, 300))


@app.route("/api/detail")
def api_detail():
    """获取影视详情 - 优化版"""
    vod_id = request.args.get("id", "").strip()

    if not vod_id:
        return jsonify({"code": 0, "msg": "id缺失"})

    cache_key = f"detail_{vod_id}"

    def loader():
        try:
            # 使用dsx_api的video_detail函数
            result = dsx.video_detail(vod_id)
            if result and result.get("code") == 1:
                return result
        except Exception as e:
            print(f"[ERR] detail {vod_id}: {e}")

        # 尝试从seed数据获取
        if vod_id == "626773":
            seed_data = _seed("detail_626773.json")
            if seed_data:
                return seed_data

        return {"code": 0, "msg": "加载失败"}

    # 增加缓存时间到30分钟
    return jsonify(_cached_load(cache_key, loader, 1800))


@app.route("/api/resolve", methods=["POST"])
def api_resolve():
    """解析播放链接 - 支持任意集数"""
    body = request.get_json(force=True, silent=True) or {}
    item = body.get("item") or {}
    episode_index = body.get("episode_index", 0)

    try:
        # 从完整URL中提取指定集数的token
        url_field = item.get("url", "")
        if not url_field:
            return jsonify({"error": "url缺失"})

        episodes = url_field.split("#")
        if episode_index >= len(episodes):
            return jsonify({"error": f"集数索引{episode_index}超出范围(共{len(episodes)}集)"})

        # 提取指定集数的token
        ep = episodes[episode_index]
        token = ep.split("$", 1)[1] if "$" in ep else ep

        # 检查是否是直接可用的URL
        if token.startswith("http://") or token.startswith("https://"):
            return jsonify({"url": token, "type": "m3u8" if token.endswith(".m3u8") else "mp4", "via": "direct"})

        # 建立缓存键
        cache_key = f"resolve_{hashlib.md5(token.encode()).hexdigest()}"
        cached = _cache.get(cache_key)
        if cached and time.time() < cached[1]:
            return jsonify(cached[0])

        # 控制并发数量
        acquired = _resolve_semaphore.acquire(blocking=False)
        if not acquired:
            return jsonify({"error": "解析队列已满，请稍后重试"}), 429

        try:
            # 调用dsx_api解析，传递token
            r = dsx.resolve_stream(item, token)
            if r and r.get("url"):
                # 缓存解析结果
                with _cache_lock:
                    _cache[cache_key] = (r, time.time() + 3600)
                return jsonify(r)
            else:
                return jsonify({"error": "解析失败"})
        finally:
            _resolve_semaphore.release()

    except Exception as e:
        print(f"[ERR] resolve: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)})


if __name__ == "__main__":
    import urllib.parse
    host = os.environ.get("BIND", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    print(f"[*] dsx web on http://{host}:{port}  key={dsx.aes_key().hex()}")
    app.run(host=host, port=port, debug=False, threaded=True)
