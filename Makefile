.PHONY: build build-linux run dev clean help deploy watch

# 编译参数
GO := go
LDFLAGS := -ldflags="-s -w"
OUTPUT := dsx-web
REMOTE_IP ?= 192.168.1.100
REMOTE_PATH := /www/dsx_kit

## 本地编译（开发用）
build:
	@echo "🔨 编译本地版本..."
	$(GO) build -o $(OUTPUT) ./cmd
	@echo "✅ 编译完成: ./$(OUTPUT)"

## Linux 编译（生产用）
build-linux:
	@echo "🔨 编译 Linux 版本 (amd64)..."
	CGO_ENABLED=0 GOOS=linux GOARCH=amd64 $(GO) build $(LDFLAGS) -o $(OUTPUT) ./cmd
	@ls -lh $(OUTPUT)
	@echo "✅ 编译完成"

## ARM64 编译（树莓派、M1 Mac）
build-arm64:
	@echo "🔨 编译 ARM64 版本..."
	CGO_ENABLED=0 GOOS=linux GOARCH=arm64 $(GO) build $(LDFLAGS) -o $(OUTPUT)-arm64 ./cmd
	@ls -lh $(OUTPUT)-arm64

## macOS 编译
build-mac:
	@echo "🔨 编译 macOS 版本..."
	GOOS=darwin GOARCH=amd64 $(GO) build -o $(OUTPUT)-mac ./cmd
	@ls -lh $(OUTPUT)-mac

## Windows 编译
build-windows:
	@echo "🔨 编译 Windows 版本..."
	GOOS=windows GOARCH=amd64 $(GO) build -o $(OUTPUT).exe ./cmd
	@ls -lh $(OUTPUT).exe

## 本地运行
run: build
	@echo "🚀 启动应用..."
	./$(OUTPUT)

## 开发模式（带热重载）
dev: build
	@echo "🚀 开发模式运行..."
	PORT=8080 DEBUG=true ./$(OUTPUT)

## 清理编译文件
clean:
	@echo "🧹 清理编译文件..."
	rm -f $(OUTPUT) $(OUTPUT)-*
	go clean
	@echo "✅ 清理完成"

## 下载依赖
deps:
	@echo "📦 下载依赖..."
	$(GO) mod download
	$(GO) mod tidy
	@echo "✅ 依赖更新完成"

## 编译并部署到服务器
deploy: build-linux
	@echo "📤 上传到服务器 $(REMOTE_IP)..."
	scp $(OUTPUT) root@$(REMOTE_IP):$(REMOTE_PATH)/
	@echo "🔄 重启服务..."
	ssh root@$(REMOTE_IP) 'chmod +x $(REMOTE_PATH)/$(OUTPUT) && sudo systemctl restart dsx-web'
	@echo "✅ 部署完成"
	@echo ""
	@echo "   验证: ssh root@$(REMOTE_IP) 'sudo systemctl status dsx-web'"

## 快速部署（需 REMOTE_IP）
deploy-quick:
	@if [ -z "$(REMOTE_IP)" ]; then \
		echo "❌ 请指定服务器: REMOTE_IP=x.x.x.x make deploy-quick"; \
		exit 1; \
	fi
	@make build-linux
	@scp $(OUTPUT) root@$(REMOTE_IP):$(REMOTE_PATH)/
	@ssh root@$(REMOTE_IP) 'chmod +x $(REMOTE_PATH)/$(OUTPUT) && sudo systemctl restart dsx-web'
	@echo "✅ 部署完成! 访问: http://$(REMOTE_IP):8080"

## 监控日志
logs:
	@echo "📋 实时日志 (Ctrl+C 退出)..."
	@ssh root@$(REMOTE_IP) 'sudo journalctl -u dsx-web -f' 2>/dev/null || echo "连接失败，请检查 REMOTE_IP"

## 检查服务状态
status:
	@ssh root@$(REMOTE_IP) 'sudo systemctl status dsx-web' 2>/dev/null || echo "连接失败"

## 生成 API 文档（可选）
docs:
	@echo "📖 生成 API 文档..."
	@echo "API 端点列表："
	@echo "  GET  /              - 主页"
	@echo "  GET  /api/list      - 分类片单"
	@echo "  GET  /api/search    - 搜索"
	@echo "  GET  /api/detail    - 片剧详情"
	@echo "  POST /api/resolve   - 解析播放源"
	@echo "  GET  /health        - 健康检查"

## 格式化代码
fmt:
	@echo "🎨 格式化代码..."
	$(GO) fmt ./...
	@echo "✅ 完成"

## 代码检查
lint:
	@echo "🔍 代码检查..."
	@if command -v golangci-lint >/dev/null 2>&1; then \
		golangci-lint run ./...; \
	else \
		echo "⚠️  golangci-lint 未安装，跳过检查"; \
		echo "   安装: curl -sSfL https://raw.githubusercontent.com/golangci/golangci-lint/master/install.sh | sh -s -- -b \$$(go env GOPATH)/bin"; \
	fi

## 单元测试
test:
	@echo "🧪 运行测试..."
	$(GO) test -v -race -coverprofile=coverage.out ./...
	$(GO) tool cover -html=coverage.out -o coverage.html
	@echo "✅ 测试完成，覆盖率报告: coverage.html"

## 显示帮助
help:
	@echo ""
	@echo "╔════════════════════════════════════════════════════════════╗"
	@echo "║            DSX Web Go 版 - 编译脚本                       ║"
	@echo "╚════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "📦 编译目标:"
	@echo "  make build          - 本地编译（开发用）"
	@echo "  make build-linux    - 编译 Linux 版本（生产用）"
	@echo "  make build-arm64    - 编译 ARM64 版本（树莓派）"
	@echo "  make build-mac      - 编译 macOS 版本"
	@echo "  make build-windows  - 编译 Windows 版本"
	@echo ""
	@echo "🚀 运行:"
	@echo "  make run            - 本地运行"
	@echo "  make dev            - 开发模式运行"
	@echo ""
	@echo "🔧 部署:"
	@echo "  make deploy         - 编译并部署（需 REMOTE_IP 环境变量）"
	@echo "  make deploy-quick   - 快速部署"
	@echo "  make logs           - 查看服务日志"
	@echo "  make status         - 检查服务状态"
	@echo ""
	@echo "  示例: REMOTE_IP=192.168.1.100 make deploy"
	@echo ""
	@echo "📚 其他:"
	@echo "  make deps           - 下载/更新依赖"
	@echo "  make fmt            - 格式化代码"
	@echo "  make lint           - 代码检查"
	@echo "  make test           - 运行测试"
	@echo "  make docs           - 显示 API 文档"
	@echo "  make clean          - 清理编译文件"
	@echo "  make help           - 显示此帮助信息"
	@echo ""

.DEFAULT_GOAL := help
