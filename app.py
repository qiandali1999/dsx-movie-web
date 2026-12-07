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
<meta name="referrer" content="no-referrer">
<title>钱大力影视 · 网页版</title>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1"></script>
<style>
 /* 现代化UI设计 - 参考Netflix、Disney+ */
 :root{
   --bg-primary:#0a0a0a;
   --bg-secondary:#1a1a1a;
   --bg-elevated:#252525;
   --accent-primary:#6366f1;
   --accent-secondary:#8b5cf6;
   --accent-gold:#fbbf24;
   --text-primary:#ffffff;
   --text-secondary:#a1a1aa;
   --text-tertiary:#71717a;
   --radius-sm:8px;
   --radius-md:12px;
   --radius-lg:16px;
   --shadow-sm:0 1px 3px rgba(0,0,0,0.3);
   --shadow-md:0 4px 12px rgba(0,0,0,0.4);
   --shadow-lg:0 10px 30px rgba(0,0,0,0.5);
   --shadow-xl:0 20px 60px rgba(0,0,0,0.6);
   --transition:all 0.3s cubic-bezier(0.4,0,0.2,1);
 }
 *{box-sizing:border-box;margin:0;padding:0}
 body{
   font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",Roboto,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
   background:var(--bg-primary);
   color:var(--text-primary);
   overflow-x:hidden;
   line-height:1.6;
   -webkit-font-smoothing:antialiased;
   -moz-osx-font-smoothing:grayscale;
 }

 /* 导航栏 - 渐变背景 + 玻璃态效果 */
 header{
   position:sticky;
   top:0;
   z-index:999;
   backdrop-filter:blur(20px);
   background:linear-gradient(135deg,rgba(99,102,241,0.1) 0%,rgba(139,92,246,0.1) 100%),rgba(26,26,26,0.95);
   border-bottom:1px solid rgba(255,255,255,0.05);
   padding:16px 24px;
   display:flex;
   align-items:center;
   gap:24px;
   flex-wrap:wrap;
   box-shadow:var(--shadow-md);
 }
 header.scrolled{
   background:rgba(10,10,10,0.98);
   backdrop-filter:blur(30px);
 }
 h1{
   font-size:24px;
   font-weight:800;
   background:linear-gradient(135deg,var(--accent-primary) 0%,var(--accent-secondary) 50%,var(--accent-gold) 100%);
   -webkit-background-clip:text;
   -webkit-text-fill-color:transparent;
   background-clip:text;
   white-space:nowrap;
   letter-spacing:-0.5px;
 }

 /* 分类导航 */
 .cats{
   display:flex;
   gap:8px;
   overflow-x:auto;
   flex:1;
   scrollbar-width:none;
 }
 .cats::-webkit-scrollbar{display:none}
 .cats a{
   color:var(--text-secondary);
   text-decoration:none;
   font-size:14px;
   font-weight:500;
   cursor:pointer;
   padding:8px 16px;
   white-space:nowrap;
   transition:var(--transition);
   border-radius:var(--radius-sm);
   position:relative;
 }
 .cats a:hover{
   color:var(--text-primary);
   background:rgba(99,102,241,0.1);
 }
 .cats a.on{
   color:var(--text-primary);
   background:linear-gradient(135deg,var(--accent-primary),var(--accent-secondary));
   font-weight:600;
   box-shadow:0 4px 12px rgba(99,102,241,0.3);
 }

 /* 输入框和按钮 */
 input[type=text]{
   padding:10px 16px;
   border-radius:var(--radius-md);
   border:1px solid rgba(255,255,255,0.08);
   background:rgba(255,255,255,0.05);
   color:var(--text-primary);
   font-size:14px;
   transition:var(--transition);
   min-width:200px;
 }
 input[type=text]:focus{
   outline:none;
   border-color:var(--accent-primary);
   background:rgba(255,255,255,0.08);
   box-shadow:0 0 0 3px rgba(99,102,241,0.1);
 }
 button{
   padding:10px 20px;
   border-radius:var(--radius-md);
   border:none;
   background:linear-gradient(135deg,var(--accent-primary),var(--accent-secondary));
   color:var(--text-primary);
   font-weight:600;
   font-size:14px;
   cursor:pointer;
   transition:var(--transition);
   box-shadow:var(--shadow-sm);
 }
 button:hover{
   transform:translateY(-2px);
   box-shadow:0 6px 20px rgba(99,102,241,0.4);
 }
 button:active{
   transform:translateY(0);
 }
 button:disabled{
   background:var(--bg-elevated);
   cursor:not-allowed;
   transform:none;
   opacity:0.5;
 }

 /* 影片网格 - 更大的卡片 */
 .grid{
   display:grid;
   grid-template-columns:repeat(auto-fill,minmax(180px,1fr));
   gap:24px;
   padding:32px 24px;
   max-width:1800px;
   margin:0 auto;
 }

 /* 卡片设计 - 参考Netflix */
 .card{
   background:var(--bg-secondary);
   border-radius:var(--radius-lg);
   overflow:hidden;
   cursor:pointer;
   transition:var(--transition);
   position:relative;
   aspect-ratio:2/3;
   border:1px solid rgba(255,255,255,0.05);
 }
 .card:hover{
   transform:scale(1.05) translateY(-8px);
   box-shadow:var(--shadow-xl),0 0 40px rgba(99,102,241,0.3);
   z-index:10;
   border-color:rgba(99,102,241,0.3);
 }
 .card img{
   width:100%;
   height:100%;
   object-fit:cover;
   display:block;
   transition:var(--transition);
 }
 .card:hover img{
   transform:scale(1.1);
 }
 .card .t{
   position:absolute;
   bottom:0;
   left:0;
   right:0;
   padding:16px;
   background:linear-gradient(to top,rgba(0,0,0,0.95) 0%,rgba(0,0,0,0.8) 60%,transparent 100%);
   font-size:14px;
   font-weight:600;
   line-height:1.4;
   color:var(--text-primary);
   transform:translateY(10px);
   opacity:0;
   transition:var(--transition);
 }
 .card:hover .t{
   transform:translateY(0);
   opacity:1;
 }
 .card .r{
   position:absolute;
   top:12px;
   right:12px;
   background:linear-gradient(135deg,var(--accent-gold),#f59e0b);
   color:#000;
   padding:6px 12px;
   border-radius:var(--radius-sm);
   font-size:11px;
   font-weight:700;
   box-shadow:var(--shadow-md);
   backdrop-filter:blur(8px);
 }

 /* 详情页 - 全屏模态框 */
 #detail{
   position:fixed;
   top:0;
   left:0;
   width:100%;
   height:100%;
   background:#000;
   z-index:9999;
   overflow-y:auto;
   animation:fadeIn 0.3s ease-out;
 }
 @keyframes fadeIn{
   from{opacity:0}
   to{opacity:1}
 }

 /* 播放页布局 - PC端左右分栏，移动端上下堆叠 */
 .detail-layout{
   display:flex;
   gap:0;
   height:100%;
   max-width:1920px;
   margin:0 auto;
 }

 /* 左侧播放器区域 */
 .player-section{
   flex:1;
   display:flex;
   flex-direction:column;
   background:#000;
   min-width:0;
 }

 /* 播放器容器 - 预留固定16:9比例 */
 .video-container{
   position:relative;
   width:100%;
   aspect-ratio:16/9;
   background:#000;
   display:flex;
   align-items:center;
   justify-content:center;
 }
 .video-container video{
   width:100%;
   height:100%;
   object-fit:contain;
 }

 /* 播放器下方信息区 */
 .player-info{
   padding:20px 32px;
   background:#0a0a0a;
   border-top:1px solid #222;
 }
 .player-info h2{
   font-size:20px;
   font-weight:600;
   color:#fff;
   margin-bottom:8px;
 }
 .player-info p{
   font-size:13px;
   color:#999;
   line-height:1.6;
   margin:0;
 }

 /* 右侧选集区域 */
 .episodes-section{
   width:360px;
   flex-shrink:0;
   background:#0a0a0a;
   border-left:1px solid #222;
   display:flex;
   flex-direction:column;
   overflow-y:auto;
 }

 /* 播放源标签 */
 .source-tabs{
   padding:16px;
   background:#0f0f0f;
   border-bottom:1px solid #222;
   position:sticky;
   top:0;
   z-index:10;
 }
 .source-tabs-title{
   font-size:12px;
   color:#666;
   margin-bottom:12px;
   font-weight:500;
 }
 .source-tabs-list{
   display:flex;
   gap:8px;
   flex-wrap:wrap;
 }
 .source-tab{
   padding:8px 16px;
   background:#1a1a1a;
   border:1px solid #333;
   border-radius:6px;
   color:#999;
   font-size:13px;
   cursor:pointer;
   transition:all 0.2s;
   font-weight:500;
 }
 .source-tab:hover{
   background:#222;
   color:#fff;
   border-color:#555;
 }
 .source-tab.active{
   background:#ff6600;
   color:#fff;
   border-color:#ff6600;
   font-weight:600;
 }

 /* 选集列表容器 */
 .episodes-container{
   flex:1;
   overflow-y:auto;
 }
 .episodes-group{
   padding:16px;
 }
 .episodes-group-title{
   font-size:13px;
   color:#999;
   margin-bottom:12px;
   font-weight:500;
 }

 /* 选集网格 - 腾讯视频风格 */
 .episodes{
   display:grid;
   grid-template-columns:repeat(5,1fr);
   gap:8px;
 }
 .ep{
   aspect-ratio:1;
   background:#1a1a1a;
   border:1px solid #2a2a2a;
   border-radius:4px;
   display:flex;
   align-items:center;
   justify-content:center;
   cursor:pointer;
   transition:all 0.2s;
   font-size:13px;
   font-weight:500;
   color:#999;
 }
 .ep:hover{
   background:#ff6600;
   color:#fff;
   border-color:#ff6600;
   transform:scale(1.05);
 }
 .ep.active{
   background:#ff6600;
   color:#fff;
   border-color:#ff6600;
   font-weight:600;
 }

 /* 加载更多按钮 */
 .load-more{
   text-align:center;
   padding:16px;
 }
 .load-more button{
   background:#1a1a1a;
   border:1px solid #333;
   color:#999;
   padding:10px 20px;
   border-radius:6px;
   cursor:pointer;
   font-size:13px;
   transition:all 0.2s;
 }
 .load-more button:hover{
   background:#222;
   color:#fff;
   border-color:#555;
 }

 /* 关闭按钮 */
 .close{
   position:fixed;
   top:16px;
   right:16px;
   width:40px;
   height:40px;
   border-radius:50%;
   background:rgba(0,0,0,0.8);
   border:1px solid #333;
   color:#fff;
   font-size:20px;
   cursor:pointer;
   display:flex;
   align-items:center;
   justify-content:center;
   z-index:10000;
   transition:all 0.2s;
 }
 .close:hover{
   background:#ff6600;
   border-color:#ff6600;
   transform:scale(1.1);
 }

 /* 响应式设计 - 移动端 */
 @media(max-width:768px){
   .grid{
     grid-template-columns:repeat(auto-fill,minmax(140px,1fr));
     gap:16px;
     padding:20px 16px;
   }

   /* Header改为Grid布局 */
   header{
     display:grid;
     grid-template-columns:auto 1fr auto;
     grid-template-rows:auto auto;
     gap:12px;
     padding:12px 16px;
   }
   h1{
     grid-column:1;
     grid-row:1;
     font-size:16px;
   }
   input[type=text]{
     grid-column:2;
     grid-row:1;
     min-width:0;
     font-size:13px;
   }
   header button{
     grid-column:3;
     grid-row:1;
     padding:8px 16px;
     font-size:13px;
   }

   /* 分类导航横向滚动 */
   .cats{
     grid-column:1/-1;
     grid-row:2;
     display:flex !important;
     flex-wrap:nowrap;
     overflow-x:auto;
     gap:8px;
     padding:4px 0;
     -webkit-overflow-scrolling:touch;
   }
   .cats a{
     flex-shrink:0;
     font-size:13px;
     padding:6px 12px;
   }

   /* 移动端播放页：上下布局 */
   .detail-layout{
     flex-direction:column;
     height:auto;
   }
   .player-section{
     height:auto;
     flex:none;
   }
   .episodes-section{
     width:100%;
     border-left:none;
     border-top:1px solid #222;
     max-height:60vh;
   }
   /* 移除简介和播放源之间的空白 */
   .player-info{
     padding:8px 16px;
   }
   .player-info h2{
     font-size:16px;
     margin:0;
   }
   .source-tabs{
     padding:12px 16px;
   }
   .episodes-group{
     padding:12px;
   }
   .episodes{
     grid-template-columns:repeat(4,1fr);
   }
   .close{
     top:12px;
     right:12px;
     width:36px;
     height:36px;
     font-size:18px;
   }
 }

 /* 滚动条美化 */
 ::-webkit-scrollbar{
   width:8px;
   height:8px;
 }
 ::-webkit-scrollbar-track{
   background:var(--bg-secondary);
 }
 ::-webkit-scrollbar-thumb{
   background:linear-gradient(135deg,var(--accent-primary),var(--accent-secondary));
   border-radius:4px;
 }
 ::-webkit-scrollbar-thumb:hover{
   background:linear-gradient(135deg,var(--accent-secondary),var(--accent-gold));
 }
</style></head><body>
<header>
  <h1>钱大力影视</h1>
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
 let playbackTimeoutId = null; // 播放超时定时器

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
     <div class="detail-layout">
       <div class="player-section">
         <div class="video-container" style="background:#0a0a0a;animation:pulse 1.5s infinite"></div>
         <div class="player-info">
           <div style="height:20px;background:#222;border-radius:4px;width:40%;margin-bottom:8px;animation:pulse 1.5s infinite"></div>
           <div style="height:14px;background:#1a1a1a;border-radius:4px;width:80%;animation:pulse 1.5s infinite"></div>
         </div>
       </div>
       <div class="episodes-section">
         <div class="source-tabs">
           <div style="height:36px;background:#1a1a1a;border-radius:4px;animation:pulse 1.5s infinite"></div>
         </div>
         <div class="episodes-container" style="padding:16px;">
           <div style="height:200px;background:#0f0f0f;border-radius:4px;animation:pulse 1.5s infinite"></div>
         </div>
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

   // 播放源标签
   const sourceTabs = players.map((p, i) =>
     `<div class="source-tab ${i === 0 ? 'active' : ''}" onclick="switchSource(${i})">${p.name}</div>`
   ).join("");

   let html = `
     <div class="detail-layout">
       <!-- 左侧播放区 -->
       <div class="player-section">
         <div id="video-wrap" class="video-container">
           <!-- 播放器占位 -->
        </div>
         <div class="player-info">
           <h2>${v.vod_name}</h2>
         </div>
       </div>

       <!-- 右侧选集区 -->
       <div class="episodes-section">
         <div class="source-tabs">
           <div class="source-tabs-title">播放源</div>
           <div class="source-tabs-list">
             ${sourceTabs}
           </div>
         </div>
         <div class="episodes-container" id="epbox">
           <!-- 选集列表 -->
         </div>
       </div>
     </div>
   `;

   document.getElementById("detail").innerHTML = html;

   // 显示第一个播放源的选集
   if (players.length > 0) {
     showSourceEpisodes(0);
   }
 }

 // 切换播放源
 function switchSource(sourceIndex) {
   // 更新tab样式
   document.querySelectorAll(".source-tab").forEach((tab, i) => {
     tab.classList.toggle("active", i === sourceIndex);
   });

   // 显示选集
   showSourceEpisodes(sourceIndex);
 }

 // 显示指定播放源的选集
 function showSourceEpisodes(sourceIndex) {
   const v = curDetail.data.vod_info;
   const players = v.vod_url_with_player || [];

   if (sourceIndex >= players.length) return;

   const player = players[sourceIndex];
   const eps = player.url?.split("#").filter(Boolean) || [];

   if (eps.length === 0) {
     document.getElementById("epbox").innerHTML = '<p style="color:#666;padding:32px;text-align:center;font-size:13px;">该播放源暂无剧集</p>';
     return;
   }

   let html = `<div class="episodes-group">`;

   const pageSize = 50;
   const pages = Math.ceil(eps.length / pageSize);

   // 显示第一页选集
   html += `<div class="episodes" id="eps_${player.code}">`;
   for (let i = 0; i < Math.min(pageSize, eps.length); i++) {
     const ep = eps[i];
     const epName = ep.split("$")[0] || `第${String(i+1).padStart(2, '0')}集`;
     html += `<div class="ep" onclick="playEp(this,'${player.code}',${i})">${epName}</div>`;
   }
   html += `</div>`;

   // 加载更多按钮
   if (pages > 1) {
     html += `<div class="load-more"><button onclick="loadMoreEpisodes('${player.code}', 1, ${pages})">加载更多 (共${eps.length}集)</button></div>`;
     html += `<div class="episodes" id="eps_more_${player.code}"></div>`;
   }

   html += `</div>`;
   document.getElementById("epbox").innerHTML = html;
 }

 function loadMoreEpisodes(code, page, maxPages) {
   if (page >= maxPages) return;

   const v = curDetail.data.vod_info;
   const player = v.vod_url_with_player.find(p => p.code === code);
   if (!player) return;

   const eps = player.url?.split("#").filter(Boolean) || [];
   const pageSize = 50;  // 与 showSourceEpisodes 保持一致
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

   // 高亮选中的集数
   document.querySelectorAll(".ep").forEach(ep => ep.classList.remove("active"));
   if (elem) elem.classList.add("active");

   const cacheKey = `${code}_${idx}`;
   if (preResolvedUrls.has(cacheKey)) {
     playUrl(preResolvedUrls.get(cacheKey), player);
     return;
   }

   const wrap = document.getElementById("video-wrap");
   if (!wrap) return;

   // 清除之前的超时定时器
   if (playbackTimeoutId) {
     clearTimeout(playbackTimeoutId);
     playbackTimeoutId = null;
   }

   // 不显示加载提示，保持黑屏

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

     if (r.url) {
       preResolvedUrls.set(cacheKey, r.url);

       // 设置30秒超时检测
       playbackTimeoutId = setTimeout(() => {
         const videoWrap = document.getElementById("video-wrap");
         if (videoWrap) {
           videoWrap.innerHTML = `
             <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;color:#ff6600;font-size:14px;text-align:center;padding:20px;">
               <div style="font-size:48px;margin-bottom:16px;">⚠️</div>
               <div style="font-size:16px;font-weight:600;margin-bottom:8px;">播放超时</div>
               <div style="color:#999;font-size:13px;">该播放源可能存在问题，请尝试切换其他播放源</div>
             </div>
           `;
         }
       }, 30000);  // 30秒

       playUrl(r.url, player);
     } else {
       console.error("解析失败:", r);
       const errorMsg = r.error || '未知错误';
       wrap.innerHTML = `<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#f44;font-size:14px;">解析失败: ${errorMsg}</div>`;
       setTimeout(() => {
         if (wrap.innerHTML.includes('解析失败')) wrap.innerHTML = '';
       }, 5000);
     }
   } catch (e) {
     console.error("解析失败:", e);
     wrap.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#f44;font-size:14px;">网络错误，请重试</div>';
     setTimeout(() => {
       if (wrap.innerHTML.includes('网络错误')) wrap.innerHTML = '';
     }, 5000);
   }
 }

 function playUrl(url, player) {
   const wrap = document.getElementById("video-wrap");
   if (!wrap) {
     console.error("播放器容器不存在");
     return;
   }

   // 移除所有旧的video元素和加载提示
   wrap.querySelectorAll("video").forEach(v => {
     if (v.hls) v.hls.destroy();  // 销毁旧的HLS实例
     v.remove();
   });
   wrap.querySelectorAll(".ep-loading, p").forEach(el => el.remove());

   const video = document.createElement("video");
   video.controls = true;
   video.autoplay = true;
   video.setAttribute("referrerpolicy", "no-referrer");

   // 监听视频加载成功事件，清除超时定时器
   video.addEventListener('canplay', () => {
     if (playbackTimeoutId) {
       clearTimeout(playbackTimeoutId);
       playbackTimeoutId = null;
       console.log('视频加载成功，已清除超时定时器');
     }
   }, { once: true });

   // 监听视频播放事件（备用）
   video.addEventListener('playing', () => {
     if (playbackTimeoutId) {
       clearTimeout(playbackTimeoutId);
       playbackTimeoutId = null;
     }
   }, { once: true });

   if (url.endsWith(".m3u8")) {
     // 修复：应该是 Hls 而不是 HLS
     if (typeof Hls !== 'undefined' && Hls.isSupported()) {
       const hls = new Hls({
         enableWorker: true,
         debug: false,
         xhrSetup: function(xhr, url) {
           // 让浏览器使用video元素的referrerpolicy设置
           // 不设置额外的Referer头
         }
       });
       hls.loadSource(url);
       hls.attachMedia(video);
       video.hls = hls;  // 保存引用以便后续销毁
       hls.on(Hls.Events.ERROR, (event, data) => {
         console.error('HLS错误:', data);
         if (data.fatal) {
           // 遇到致命错误，立即清除超时定时器并显示错误
           if (playbackTimeoutId) {
             clearTimeout(playbackTimeoutId);
             playbackTimeoutId = null;
           }
           const errorMsg = data.details === 'manifestLoadError' ? '播放源无法访问' : '播放失败';
           wrap.innerHTML = `
             <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;color:#ff6600;font-size:14px;text-align:center;padding:20px;">
               <div style="font-size:48px;margin-bottom:16px;">⚠️</div>
               <div style="font-size:16px;font-weight:600;margin-bottom:8px;">播放错误</div>
               <div style="color:#999;">该播放源可能存在问题，请尝试切换其他播放源</div>
             </div>
           `;
         }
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

   wrap.appendChild(video);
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

        # 检查是否是直接可用的视频URL（排除网页地址）
        if (token.startswith("http://") or token.startswith("https://")) and \
           (token.endswith((".mp4", ".m3u8", ".ts", ".flv", ".avi", ".mkv"))):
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
