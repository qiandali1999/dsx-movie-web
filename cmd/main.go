package main

import (
	"embed"
	"io"
	"log"
	"net/http"
	neturl "net/url"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/gin-gonic/gin"
	"dsx-web/dsx"
)

//go:embed static/index.html
var indexHTML embed.FS

type APIResponse struct {
	Code int         `json:"code"`
	Msg  string      `json:"msg"`
	Data interface{} `json:"data,omitempty"`
}

func main() {
	// 生产环境关闭 debug
	gin.SetMode(gin.ReleaseMode)

	router := gin.Default()

	// 中间件：CORS
	router.Use(func(c *gin.Context) {
		c.Writer.Header().Set("Access-Control-Allow-Origin", "*")
		c.Writer.Header().Set("Access-Control-Allow-Credentials", "true")
		c.Writer.Header().Set("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
		c.Writer.Header().Set("Access-Control-Allow-Headers", "Content-Type")

		if c.Request.Method == "OPTIONS" {
			c.AbortWithStatus(204)
			return
		}

		c.Next()
	})

	// 路由

	// 主页
	router.GET("/", func(c *gin.Context) {
		html, _ := indexHTML.ReadFile("static/index.html")
		c.Header("Content-Type", "text/html; charset=utf-8")
		c.String(200, string(html))
	})

	// API: 分类片单
	router.GET("/api/list", func(c *gin.Context) {
		tid := c.DefaultQuery("tid", "1")
		pg, _ := strconv.Atoi(c.DefaultQuery("pg", "1"))

		result, err := dsx.VideoList(tid, pg)
		if err != nil || result == nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "源不可达"})
			return
		}

		c.JSON(200, result)
	})

	// API: 搜索
	router.GET("/api/search", func(c *gin.Context) {
		q := strings.TrimSpace(c.Query("q"))
		if q == "" {
			c.JSON(200, APIResponse{Code: 0, Msg: "empty"})
			return
		}

		pg, _ := strconv.Atoi(c.DefaultQuery("pg", "1"))
		result, err := dsx.Search(q, pg)
		if err != nil || result == nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "源不可达"})
			return
		}

		c.JSON(200, result)
	})

	// API: 详情
	router.GET("/api/detail", func(c *gin.Context) {
		id := c.Query("id")
		if id == "" {
			c.JSON(200, APIResponse{Code: 0, Msg: "no id"})
			return
		}

		result, err := dsx.VideoDetail(id)
		if err != nil || result == nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "源不可达"})
			return
		}

		c.JSON(200, result)
	})

	// API: 解析播放源
	router.POST("/api/resolve", func(c *gin.Context) {
		var body struct {
			Item map[string]interface{} `json:"item"`
		}

		if err := c.BindJSON(&body); err != nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "invalid request"})
			return
		}

		result, err := dsx.ResolveStream(body.Item)
		if err != nil || result == nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "resolve failed"})
			return
		}

		// 如果是 m3u8，通过代理来解决防盗链问题
		if url, ok := result["url"].(string); ok {
			if strings.Contains(url, ".m3u8") {
				// 使用本地代理 URL 而不是直接 URL
				result["url"] = "/api/m3u8?url=" + neturl.QueryEscape(url)
			}
		}

		c.JSON(200, result)
	})

	// API: M3U8 代理（解决防盗链）
	router.GET("/api/m3u8", func(c *gin.Context) {
		urlParam := c.Query("url")
		if urlParam == "" {
			c.JSON(200, APIResponse{Code: 0, Msg: "no url"})
			return
		}

		// 获取 m3u8 文件
		client := &http.Client{Timeout: 10 * time.Second}
		req, _ := http.NewRequest("GET", urlParam, nil)

		// 设置各种 Header 来绕过防盗链
		req.Header.Set("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
		req.Header.Set("Referer", "https://www.iqiyi.com/")
		req.Header.Set("Origin", "https://www.iqiyi.com")
		req.Header.Set("Accept", "*/*")
		req.Header.Set("Accept-Language", "zh-CN,zh;q=0.9")
		req.Header.Set("Accept-Encoding", "gzip, deflate, br")

		resp, err := client.Do(req)
		if err != nil {
			c.JSON(200, APIResponse{Code: 0, Msg: "fetch failed"})
			return
		}
		defer resp.Body.Close()

		body, _ := io.ReadAll(resp.Body)
		content := string(body)

		// 替换 m3u8 中的分片 URL 为本地代理 URL
		// 这样播放器会通过我们的代理来加载分片，可以处理 Referer 等问题
		lines := strings.Split(content, "\n")
		for i, line := range lines {
			line = strings.TrimSpace(line)
			// 检查是否是 URL 行（以 http 开头或者相对路径）
			if strings.HasPrefix(line, "http") {
				// 是完整 URL，转为代理 URL
				lines[i] = "/api/ts?url=" + neturl.QueryEscape(line)
			} else if !strings.HasPrefix(line, "#") && line != "" && !strings.HasSuffix(line, ".m3u8") {
				// 相对路径，转为完整 URL 后再代理
				if !strings.HasPrefix(line, "/") {
					// 获取 base URL
					baseURL := urlParam
					if idx := strings.LastIndex(baseURL, "/"); idx >= 0 {
						baseURL = baseURL[:idx+1]
					}
					line = baseURL + line
					lines[i] = "/api/ts?url=" + neturl.QueryEscape(line)
				}
			}
		}
		content = strings.Join(lines, "\n")

		c.Header("Content-Type", "application/vnd.apple.mpegurl; charset=utf-8")
		c.Writer.WriteString(content)
	})

	// API: TS 分片代理
	router.GET("/api/ts", func(c *gin.Context) {
		urlParam := c.Query("url")
		if urlParam == "" {
			c.AbortWithStatus(400)
			return
		}

		// 获取 TS 分片
		client := &http.Client{Timeout: 30 * time.Second}
		req, _ := http.NewRequest("GET", urlParam, nil)

		// 设置各种 Header 来绕过防盗链
		req.Header.Set("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
		req.Header.Set("Referer", "https://www.iqiyi.com/")
		req.Header.Set("Origin", "https://www.iqiyi.com")
		req.Header.Set("Accept", "*/*")
		req.Header.Set("Accept-Language", "zh-CN,zh;q=0.9")
		req.Header.Set("Accept-Encoding", "gzip, deflate, br")
		req.Header.Set("Sec-Fetch-Dest", "empty")
		req.Header.Set("Sec-Fetch-Mode", "cors")
		req.Header.Set("Sec-Fetch-Site", "cross-site")

		resp, err := client.Do(req)
		if err != nil {
			c.AbortWithStatus(502)
			return
		}
		defer resp.Body.Close()

		c.Header("Content-Type", resp.Header.Get("Content-Type"))
		c.Header("Access-Control-Allow-Origin", "*")
		c.Header("Cache-Control", "max-age=3600")
		io.Copy(c.Writer, resp.Body)
	})

	// 健康检查
	router.GET("/health", func(c *gin.Context) {
		c.JSON(200, gin.H{"status": "ok"})
	})

	// 启动服务
	bind := os.Getenv("BIND")
	if bind == "" {
		bind = "0.0.0.0"
	}
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	addr := bind + ":" + port
	log.Printf("🚀 DSX Web running on http://%s\n", addr)
	log.Printf("🔑 AES Key: %x\n", dsx.AESKey())

	if err := router.Run(addr); err != nil {
		log.Fatal(err)
	}
}
