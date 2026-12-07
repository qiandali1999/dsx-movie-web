package dsx

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/md5"
	"crypto/rsa"
	"crypto/x509"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"math/rand"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// 常量配置
const (
	PkID      = "com.qdsj.zxt.hzjc"
	BuildTime = "1790053427039"
	Version   = "4.0.6"
	VerNum    = "4006"
	Platform  = ""
	PlatVer   = "TP1A.220624.014"
	UA        = "Dart/3.11 (dart:io)"
	ApkLen    = "59954699"
	SignMD5   = "56a4bb80bd67422e9c5b48f003d445c8"
)

var (
	Hosts = []string{
		"http://app.arkplansuk.com/ndsx.php",
		"http://app.zgwanyuan.com/ndsx.php",
		"http://app2.dsx.ac/ndsx.php",
	}

	Categories = map[string]string{
		"1":  "电影",
		"2":  "剧集",
		"3":  "综艺",
		"4":  "动漫",
		"63": "短剧",
		"64": "AI漫剧",
		"62": "少儿",
		"58": "直播",
	}

	// RSA 私钥 (PKCS#8)
	PrivKeyB64 = "MIICdgIBADANBgkqhkiG9w0BAQEFAASCAmAwggJcAgEAAoGBAO9omsi+ys7fmBH3w1d0DfvRAQlj0wLB1BI3Xsb9WSiu4lEc1Me+XubnzTxaQPCBbnuZURerRrO981n9GhsQkDcWmtW+X1mpCllOWt8bbnWwKPsHqemRFxncDWE/d0nA9yrZn6nLVy/J7DJ3cVJlIs9bNLArqEiR8KVrAf1PNSLXAgMBAAECgYBGPn3z2q8s5cP7uaOSHFYiBZ/1PlniXDa6JY7ked9YJX/35qqz9LJps6evRpf5OTDOiRyXAkUbZedqBu5K9KArSGVyxp/Vym4b0siEVeM8qq9Gbf74lHPH+L+X/NmXemydwZHR1lU9PiLJVMsh8o6aAazkB8ijZcsNMyYZUSH36QJBAPvHq511Uz45lx5BtVSZClcUnqPRFSmNnRdjATikDzFTObemnGJU3eL/7VIPWtjEj9LvGP/WyX6gyo1zKc8BRtUCQQDza9oFnSmMHPkvrll/zMxcy3FeOTW0hctBhdIMbBmjJJyhlfTmBOvxwm8I91F05ydkSZ1yLuLhAjLxbjqs2fD7AkB/KOHQvW+UTqu22ULGfiCNyFkyrSc9/EqphBQa0ijmJX1R9nCm7Ou/eLgYKK8eKW/l/WGn3IeZT4XdGJu185QdAkBthqmivQRktuSoP5qlllCdsCxiaPtxLoI2CTBpxnoCngab7g0zMiO3s/Sh5CYSo69lwHnHVrFe7M5fM2nTPHzhAkEAiJETUvYFwCVKNGTYMzUg7v3QblqYXB+IhzcU37sHZOn6a46V5eJDadavIvuEmoxJHWTybi+1ZkN7LeUUg4ylCw=="

	Coffee = "https://coffee.1ljx.com:32000/api/?key=b1e7d99f-48bb-4d9d-8640-84718d54757a&url="

	PrivKey *rsa.PrivateKey
)

func init() {
	// 解码 RSA 私钥
	keyBytes, _ := base64.StdEncoding.DecodeString(PrivKeyB64)
	privKey, _ := x509.ParsePKCS8PrivateKey(keyBytes)
	PrivKey = privKey.(*rsa.PrivateKey)
}

// AES 密钥生成
func AESKey() []byte {
	h := md5.Sum([]byte(BuildTime + "^~!@#[-" + PkID))
	return h[:16]
}

// Base64URL 编码
func B64URL(b []byte) string {
	return strings.TrimRight(base64.URLEncoding.EncodeToString(b), "=")
}

// AES-128-CBC 加密
func AESCBC_Encrypt(key, iv, data []byte) []byte {
	// PKCS7 填充
	pad := 16 - (len(data) % 16)
	for i := 0; i < pad; i++ {
		data = append(data, byte(pad))
	}

	block, _ := aes.NewCipher(key)
	mode := cipher.NewCBCEncrypter(block, iv)
	ciphertext := make([]byte, len(data))
	mode.CryptBlocks(ciphertext, data)
	return ciphertext
}

// AES-128-CBC 解密
func AESCBC_Decrypt(key, iv, ciphertext []byte) []byte {
	block, _ := aes.NewCipher(key)
	mode := cipher.NewCBCDecrypter(block, iv)
	plaintext := make([]byte, len(ciphertext))
	mode.CryptBlocks(plaintext, ciphertext)

	// 去 PKCS7 填充
	pad := int(plaintext[len(plaintext)-1])
	return plaintext[:len(plaintext)-pad]
}

// 构建请求体
func BuildBody(method string, data map[string]interface{}) []byte {
	if data == nil {
		data = make(map[string]interface{})
	}
	if _, ok := data["token"]; !ok {
		data["token"] = ""
	}

	// 构造请求
	req := map[string]interface{}{
		"method": method,
		"data":   data,
		"csrf":   time.Now().UnixMilli(),
	}

	// JSON 序列化
	jsonData, _ := json.Marshal(req)

	// AES 加密
	iv := make([]byte, 16)
	rand.Read(iv)
	ciphertext := AESCBC_Encrypt(AESKey(), iv, jsonData)

	// Base64URL 编码
	body := B64URL(append(iv, ciphertext...))
	return []byte(body)
}

// HTTP 请求头
func Headers() map[string]string {
	return map[string]string{
		"User-Agent":        UA,
		"Content-Type":      "text/plain",
		"version":           Version,
		"version-number":    VerNum,
		"pk-id":             PkID,
		"build-time":        BuildTime,
		"platform":          Platform,
		"platform-version":  PlatVer,
	}
}

// HTTP 请求
func HTTPCall(url string, body []byte) ([]byte, error) {
	client := &http.Client{Timeout: 30 * time.Second}
	req, _ := http.NewRequest("POST", url, strings.NewReader(string(body)))

	for k, v := range Headers() {
		req.Header.Set(k, v)
	}

	resp, err := client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	return io.ReadAll(resp.Body)
}

// 调用 API
func Call(host, method string, data map[string]interface{}) (map[string]interface{}, error) {
	body := BuildBody(method, data)
	resp, err := HTTPCall(host+"/v7/logs", body)
	if err != nil {
		return nil, err
	}

	var result map[string]interface{}
	json.Unmarshal(resp, &result)
	return result, nil
}

// 依次尝试各节点
func FirstAlive(method string, data map[string]interface{}) (map[string]interface{}, string) {
	for _, host := range Hosts {
		if result, err := Call(host, method, data); err == nil && result != nil {
			if code, ok := result["code"]; ok && code != 0.0 {
				return result, host
			}
		}
	}
	return nil, ""
}

// API 方法

type NavResult struct {
	Code int         `json:"code"`
	Msg  string      `json:"msg"`
	Data interface{} `json:"data"`
}

func Nav() (map[string]interface{}, error) {
	result, _ := FirstAlive("nav", make(map[string]interface{}))
	return result, nil
}

func Search(text string, page int) (map[string]interface{}, error) {
	data := map[string]interface{}{
		"text": text,
		"pg":   page,
	}
	result, _ := FirstAlive("search", data)
	return result, nil
}

func VideoList(tid string, page int) (map[string]interface{}, error) {
	data := map[string]interface{}{
		"tid": tid,
		"pg":  page,
	}
	result, _ := FirstAlive("video_list", data)
	return result, nil
}

func VideoDetail(vodID string) (map[string]interface{}, error) {
	data := map[string]interface{}{
		"id":          vodID,
		"sign_md5":    "",
		"apk_path":    "",
		"apk_length":  ApkLen,
	}
	result, _ := FirstAlive("video_detail", data)
	return result, nil
}

// 解析播放源（返回直链）
func ResolveStream(item map[string]interface{}) (map[string]interface{}, error) {
	token, ok := item["url"].(string)
	if !ok {
		return nil, fmt.Errorf("no token")
	}

	// 处理多集格式：分离清晰度和真正的 token/url
	// 格式：清晰度$token#清晰度$token...
	parts := strings.Split(token, "$")
	if len(parts) >= 2 {
		// 有清晰度前缀
		actualToken := strings.Split(parts[1], "#")[0]

		// 若有 parse_api，优先调用它来解析 token（包括直链）
		// 因为某些源需要通过 parse_api 获取真实的代理 URL
		parseAPI, ok := item["parse_api"].(string)
		if ok && parseAPI != "" {
			return resolveViaParseAPI(parseAPI, actualToken)
		}

		// 若 token 是 HTTP 链接但没有 parse_api，特殊处理
		if strings.HasPrefix(actualToken, "http") {
			typeVal := "mp4"
			if strings.Contains(actualToken, ".m3u8") {
				typeVal = "m3u8"
			}
			// 若是 qq 源或优酷，走 coffee 网关
			if strings.Contains(actualToken, "v.qq.com") || strings.Contains(actualToken, "youku") {
				return map[string]interface{}{
					"type": "m3u8",
					"url":  Coffee + url.QueryEscape(actualToken),
					"via":  "coffee",
				}, nil
			}
			// 其他直链，直接返回
			return map[string]interface{}{
				"type": typeVal,
				"url":  actualToken,
				"via":  "direct",
			}, nil
		}

		// 其他源，直接返回 token 作为直链
		return map[string]interface{}{
			"type": "mp4",
			"url":  actualToken,
			"via":  "direct",
		}, nil
	} else {
		// 没有清晰度前缀的格式
		parseAPI, ok := item["parse_api"].(string)
		if ok && parseAPI != "" {
			return resolveViaParseAPI(parseAPI, token)
		}

		if strings.HasPrefix(token, "http") {
			typeVal := "mp4"
			if strings.Contains(token, ".m3u8") {
				typeVal = "m3u8"
			}
			if strings.Contains(token, "v.qq.com") || strings.Contains(token, "youku") {
				return map[string]interface{}{
					"type": "m3u8",
					"url":  Coffee + url.QueryEscape(token),
					"via":  "coffee",
				}, nil
			}
			return map[string]interface{}{
				"type": typeVal,
				"url":  token,
				"via":  "direct",
			}, nil
		}

		return map[string]interface{}{
			"type": "mp4",
			"url":  token,
			"via":  "direct",
		}, nil
	}
}

// 通过 parse_api 解析 token 获得直链
func resolveViaParseAPI(apiURL, token string) (map[string]interface{}, error) {
	// 构建请求 URL
	fullURL := apiURL + url.QueryEscape(token)
	fmt.Printf("[DEBUG] Calling parse_api: %s\n", fullURL[:min(100, len(fullURL))]+"...")

	// 发送请求
	client := &http.Client{Timeout: 10 * time.Second}
	resp, err := client.Get(fullURL)
	if err != nil {
		fmt.Printf("[DEBUG] parse_api request failed: %v\n", err)
		return nil, fmt.Errorf("parse_api request failed: %w", err)
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		fmt.Printf("[DEBUG] Failed to read response body: %v\n", err)
		return nil, err
	}

	bodyStr := strings.TrimSpace(string(body))
	fmt.Printf("[DEBUG] parse_api response (first 200 chars): %s\n", bodyStr[:min(200, len(bodyStr))])

	// 尝试解析 JSON 响应
	var result map[string]interface{}
	if err := json.Unmarshal(body, &result); err != nil {
		// 如果不是 JSON，可能是 Base64 编码的 RSA 密文
		ciphertext, err := base64.StdEncoding.DecodeString(bodyStr)
		if err == nil && len(ciphertext) > 0 {
			fmt.Printf("[DEBUG] Detected Base64-encoded RSA ciphertext, length: %d bytes\n", len(ciphertext))
			plaintext, err := decryptRSAChunked(ciphertext)
			if err == nil {
				fmt.Printf("[DEBUG] RSA decrypted plaintext: %s\n", plaintext[:min(100, len(plaintext))])
				// 尝试解析为 JSON
				if err := json.Unmarshal([]byte(plaintext), &result); err == nil {
					if playURL, ok := result["url"].(string); ok && playURL != "" {
						typeVal := "mp4"
						if strings.Contains(playURL, ".m3u8") {
							typeVal = "m3u8"
						}
						fmt.Printf("[DEBUG] Extracted URL from RSA-decrypted JSON: %s\n", playURL[:min(100, len(playURL))])
						return map[string]interface{}{
							"type": typeVal,
							"url":  playURL,
							"via":  "parse_api_rsa",
						}, nil
					}
				}
			}
		}

		// 如果不是 JSON，可能是直接的 URL
		if strings.HasPrefix(bodyStr, "http") {
			// 判断是 m3u8 还是 mp4
			typeVal := "mp4"
			if strings.Contains(bodyStr, ".m3u8") {
				typeVal = "m3u8"
			}
			fmt.Printf("[DEBUG] Returning direct URL from parse_api\n")
			return map[string]interface{}{
				"type": typeVal,
				"url":  bodyStr,
				"via":  "parse_api",
			}, nil
		}
		fmt.Printf("[DEBUG] Response is not valid JSON or URL: %s\n", bodyStr[:min(100, len(bodyStr))])
		return nil, fmt.Errorf("invalid response from parse_api: %s", bodyStr[:min(100, len(bodyStr))])
	}

	// 从 JSON 中提取 url 字段
	if playURL, ok := result["url"].(string); ok && playURL != "" {
		typeVal := "mp4"
		if strings.Contains(playURL, ".m3u8") {
			typeVal = "m3u8"
		}
		fmt.Printf("[DEBUG] Extracted URL from JSON: %s\n", playURL[:min(100, len(playURL))])
		return map[string]interface{}{
			"type": typeVal,
			"url":  playURL,
			"via":  "parse_api",
		}, nil
	}

	fmt.Printf("[DEBUG] No url field in JSON response\n")
	return nil, fmt.Errorf("no url in parse_api response: %v", result)
}

// RSA 分块解密 (RSA-1024, 128B 分块)
func decryptRSAChunked(ciphertext []byte) (string, error) {
	const chunkSize = 128
	var plaintext []byte

	for i := 0; i < len(ciphertext); i += chunkSize {
		end := i + chunkSize
		if end > len(ciphertext) {
			end = len(ciphertext)
		}

		chunk := ciphertext[i:end]
		decrypted, err := rsa.DecryptPKCS1v15(nil, PrivKey, chunk)
		if err != nil {
			fmt.Printf("[DEBUG] RSA chunk %d decryption failed: %v\n", i/chunkSize, err)
			// 继续尝试下一个分块
			continue
		}
		plaintext = append(plaintext, decrypted...)
	}

	if len(plaintext) == 0 {
		return "", fmt.Errorf("failed to decrypt any RSA chunks")
	}

	return string(plaintext), nil
}

func min(a, b int) int {
	if a < b {
		return a
	}
	return b
}
