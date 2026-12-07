/**
 * Cloudflare Workers API入口
 * 处理所有/api/*路由
 */

import { getAesKeyBytes, aesDecrypt } from './utils/crypto.js';

/**
 * CORS头配置
 */
const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
};

/**
 * 处理OPTIONS请求（CORS预检）
 */
function handleOptions() {
  return new Response(null, {
    status: 204,
    headers: CORS_HEADERS
  });
}

/**
 * 返回JSON响应
 */
function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
      ...CORS_HEADERS
    }
  });
}

/**
 * 调用原始dsx API
 */
async function callDsxApi(endpoint, params = {}, keyBytes) {
  try {
    // 构建URL
    const url = new URL(endpoint);
    Object.keys(params).forEach(key => {
      url.searchParams.append(key, params[key]);
    });

    // 调用API
    const response = await fetch(url.toString(), {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    });

    if (!response.ok) {
      throw new Error(`API请求失败: ${response.status}`);
    }

    const data = await response.json();

    // 如果数据被加密，尝试解密
    if (data.data && typeof data.data === 'string') {
      try {
        const decrypted = await aesDecrypt(data.data, keyBytes);
        data.data = JSON.parse(decrypted);
      } catch (e) {
        console.error('解密失败:', e);
      }
    }

    return data;
  } catch (error) {
    console.error('API调用失败:', error);
    throw error;
  }
}

/**
 * 处理/api/nav - 导航数据
 */
async function handleNav(env) {
  const keyBytes = getAesKeyBytes(env);

  // TODO: 替换为实际的dsx API地址
  const API_BASE = env.DSX_API_BASE || 'https://dsx-api.example.com';

  try {
    const data = await callDsxApi(`${API_BASE}/nav`, {}, keyBytes);
    return jsonResponse(data);
  } catch (error) {
    return jsonResponse({ error: error.message }, 500);
  }
}

/**
 * 处理/api/list - 影片列表
 */
async function handleList(request, env) {
  const url = new URL(request.url);
  const tid = url.searchParams.get('tid') || '1';
  const page = url.searchParams.get('page') || '1';

  const keyBytes = getAesKeyBytes(env);
  const API_BASE = env.DSX_API_BASE || 'https://dsx-api.example.com';

  try {
    const data = await callDsxApi(`${API_BASE}/list`, { tid, page }, keyBytes);
    return jsonResponse(data);
  } catch (error) {
    return jsonResponse({ error: error.message }, 500);
  }
}

/**
 * 处理/api/search - 搜索
 */
async function handleSearch(request, env) {
  const url = new URL(request.url);
  const q = url.searchParams.get('q') || '';
  const page = url.searchParams.get('page') || '1';

  if (!q) {
    return jsonResponse({ error: '缺少搜索关键词' }, 400);
  }

  const keyBytes = getAesKeyBytes(env);
  const API_BASE = env.DSX_API_BASE || 'https://dsx-api.example.com';

  try {
    const data = await callDsxApi(`${API_BASE}/search`, { q, page }, keyBytes);
    return jsonResponse(data);
  } catch (error) {
    return jsonResponse({ error: error.message }, 500);
  }
}

/**
 * 处理/api/detail - 影片详情
 */
async function handleDetail(request, env) {
  const url = new URL(request.url);
  const id = url.searchParams.get('id');

  if (!id) {
    return jsonResponse({ error: '缺少影片ID' }, 400);
  }

  const keyBytes = getAesKeyBytes(env);
  const API_BASE = env.DSX_API_BASE || 'https://dsx-api.example.com';

  try {
    const data = await callDsxApi(`${API_BASE}/detail`, { id }, keyBytes);
    return jsonResponse(data);
  } catch (error) {
    return jsonResponse({ error: error.message }, 500);
  }
}

/**
 * 处理/api/resolve - 播放源解析
 */
async function handleResolve(request, env) {
  if (request.method !== 'POST') {
    return jsonResponse({ error: '只支持POST请求' }, 405);
  }

  try {
    const body = await request.json();
    const { item, episode_index = 0, token = '' } = body;

    if (!item) {
      return jsonResponse({ error: '缺少播放源信息' }, 400);
    }

    // TODO: 实现完整的解析逻辑
    // 这里需要实现resolve_stream的逻辑
    // 包括处理不同的parse_api、coffee解析等

    // 临时返回示例
    return jsonResponse({
      error: 'resolve API暂未完全实现，请参考部署文档完成'
    }, 501);

  } catch (error) {
    return jsonResponse({ error: error.message }, 500);
  }
}

/**
 * 主处理函数
 */
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    // 处理OPTIONS请求
    if (request.method === 'OPTIONS') {
      return handleOptions();
    }

    // API路由
    if (url.pathname.startsWith('/api/')) {
      switch (url.pathname) {
        case '/api/nav':
          return handleNav(env);

        case '/api/list':
          return handleList(request, env);

        case '/api/search':
          return handleSearch(request, env);

        case '/api/detail':
          return handleDetail(request, env);

        case '/api/resolve':
          return handleResolve(request, env);

        default:
          return jsonResponse({ error: 'API端点不存在' }, 404);
      }
    }

    // 根路径返回API信息
    if (url.pathname === '/') {
      return jsonResponse({
        name: 'DSX Movie API',
        version: '1.0.0',
        endpoints: [
          'GET /api/nav',
          'GET /api/list?tid={tid}&page={page}',
          'GET /api/search?q={keyword}&page={page}',
          'GET /api/detail?id={id}',
          'POST /api/resolve'
        ]
      });
    }

    return jsonResponse({ error: '未找到' }, 404);
  }
};
