/**
 * AES加密/解密工具
 * 使用Web Crypto API实现AES-256-CBC
 */

/**
 * 将hex字符串转换为Uint8Array
 */
function hexToBytes(hex) {
  const bytes = new Uint8Array(hex.length / 2);
  for (let i = 0; i < hex.length; i += 2) {
    bytes[i / 2] = parseInt(hex.substr(i, 2), 16);
  }
  return bytes;
}

/**
 * 将Uint8Array转换为hex字符串
 */
function bytesToHex(bytes) {
  return Array.from(bytes)
    .map(b => b.toString(16).padStart(2, '0'))
    .join('');
}

/**
 * 获取AES密钥
 * 从环境变量读取，或生成新密钥
 */
export function getAesKeyBytes(env) {
  if (env?.AES_KEY) {
    // 从环境变量读取hex格式的密钥
    return hexToBytes(env.AES_KEY);
  }

  // 生成随机32字节密钥（仅用于开发测试）
  const key = new Uint8Array(32);
  crypto.getRandomValues(key);
  console.warn('⚠️ 使用随机生成的AES密钥，生产环境请设置环境变量 AES_KEY');
  return key;
}

/**
 * AES-256-CBC解密
 * @param {string} encryptedBase64 - Base64编码的加密数据
 * @param {Uint8Array} keyBytes - 32字节AES密钥
 * @returns {Promise<string>} 解密后的字符串
 */
export async function aesDecrypt(encryptedBase64, keyBytes) {
  try {
    // Base64解码
    const encryptedData = Uint8Array.from(atob(encryptedBase64), c => c.charCodeAt(0));

    // 提取IV（前16字节）
    const iv = encryptedData.slice(0, 16);

    // 提取密文（16字节后的所有内容）
    const ciphertext = encryptedData.slice(16);

    // 导入密钥
    const key = await crypto.subtle.importKey(
      'raw',
      keyBytes,
      { name: 'AES-CBC' },
      false,
      ['decrypt']
    );

    // 解密
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-CBC', iv },
      key,
      ciphertext
    );

    // 转换为字符串
    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  } catch (error) {
    console.error('AES解密失败:', error);
    throw new Error('解密失败');
  }
}

/**
 * AES-256-CBC加密
 * @param {string} plaintext - 要加密的字符串
 * @param {Uint8Array} keyBytes - 32字节AES密钥
 * @returns {Promise<string>} Base64编码的加密数据
 */
export async function aesEncrypt(plaintext, keyBytes) {
  try {
    // 生成随机IV
    const iv = new Uint8Array(16);
    crypto.getRandomValues(iv);

    // 转换为字节数组
    const encoder = new TextEncoder();
    const data = encoder.encode(plaintext);

    // 导入密钥
    const key = await crypto.subtle.importKey(
      'raw',
      keyBytes,
      { name: 'AES-CBC' },
      false,
      ['encrypt']
    );

    // 加密
    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-CBC', iv },
      key,
      data
    );

    // 拼接IV和密文
    const result = new Uint8Array(iv.length + encrypted.byteLength);
    result.set(iv);
    result.set(new Uint8Array(encrypted), iv.length);

    // Base64编码
    return btoa(String.fromCharCode(...result));
  } catch (error) {
    console.error('AES加密失败:', error);
    throw new Error('加密失败');
  }
}

/**
 * 获取AES密钥的hex表示（用于配置）
 */
export function generateAesKeyHex() {
  const key = new Uint8Array(32);
  crypto.getRandomValues(key);
  return bytesToHex(key);
}
