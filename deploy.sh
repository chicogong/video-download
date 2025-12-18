#!/bin/bash

# 部署视频下载服务到 SCF（云函数）
set -e

# 加载配置（支持 .env.deploy 或 .env）
if [ -f ".env.deploy" ]; then
    set -a
    source ".env.deploy"
    set +a
elif [ -f ".env" ]; then
    set -a
    source ".env"
    set +a
fi

# 配置变量（从环境变量或使用默认值）
FUNCTION_NAME=${FUNCTION_NAME:-"video-download-api"}
SCF_REGION=${SCF_REGION:-${REGION:-"ap-beijing"}}
IMAGE_TAG=${IMAGE_TAG:-"latest"}
REGISTRY_URL=${REGISTRY:-"ccr.ccs.tencentyun.com"}
PORT="9000"

# 检查必要配置
[ -n "$NAMESPACE" ] || { echo "Error: Missing NAMESPACE"; exit 1; }
[ -n "$USERNAME" ] || { echo "Error: Missing USERNAME"; exit 1; }
[ -n "$PASSWORD" ] || { echo "Error: Missing PASSWORD"; exit 1; }
[ -f "Dockerfile" ] || { echo "Error: Dockerfile not found"; exit 1; }

echo ""
echo "🚀 开始部署视频下载服务到 SCF"
echo ""

# 从 .env 读取并构建环境变量
if [ ! -f ".env" ]; then
    echo "⚠️ 未找到 .env 文件，将只使用默认环境变量"
    ENV_VARS_JSON="[]"
else
    echo "📖 读取 .env 环境变量..."
    ENV_VARS_JSON="["
    FIRST=true

    while IFS='=' read -r key value || [ -n "$key" ]; do
        # 跳过注释和空行
        [[ "$key" =~ ^#.*$ ]] && continue
        [[ -z "$key" ]] && continue

        # 移除前后空格和换行符
        key=$(echo "$key" | xargs)
        value=$(echo "$value" | xargs)

        # 再次检查 key 是否为空
        [[ -z "$key" ]] && continue

        # 跳过 SCF 保留前缀和部署相关配置
        [[ "$key" =~ ^(SCF_|QCLOUD_|TENCENTCLOUD_) ]] && continue
        [[ "$key" =~ ^(REGISTRY|NAMESPACE|USERNAME|PASSWORD|IMAGE_TAG|FUNCTION_NAME|SECRET_ID|SECRET_KEY|REGION)$ ]] && continue

        # 转义 JSON 特殊字符
        value="${value//\\/\\\\}"
        value="${value//\"/\\\"}"

        # 构建 JSON
        if [ "$FIRST" = true ]; then
            ENV_VARS_JSON="${ENV_VARS_JSON}{\"Key\":\"${key}\",\"Value\":\"${value}\"}"
            FIRST=false
        else
            ENV_VARS_JSON="${ENV_VARS_JSON},{\"Key\":\"${key}\",\"Value\":\"${value}\"}"
        fi
    done < .env

    ENV_VARS_JSON="${ENV_VARS_JSON}]"
    echo "✅ 已读取环境变量"
fi

ENV_VARS="{\"Variables\":${ENV_VARS_JSON}}"

# 构建镜像
echo ""
echo "📦 构建 Docker 镜像..."
docker build --platform linux/amd64 -t ${NAMESPACE}/video-download:${IMAGE_TAG} . || { echo "❌ 构建失败"; exit 1; }
echo "✅ 构建完成"
echo ""

# 登录并推送
echo "🔐 登录容器镜像服务..."
echo "$PASSWORD" | docker login ${REGISTRY_URL} --username=${USERNAME} --password-stdin || { echo "❌ 登录失败"; exit 1; }
echo "✅ 登录成功"
echo ""

echo "📤 推送镜像..."
docker tag ${NAMESPACE}/video-download:${IMAGE_TAG} ${REGISTRY_URL}/${NAMESPACE}/video-download:${IMAGE_TAG}
docker push ${REGISTRY_URL}/${NAMESPACE}/video-download:${IMAGE_TAG} || { echo "❌ 推送失败"; exit 1; }
echo "✅ 推送完成"
echo ""

# 部署到 SCF
echo "☁️ 部署到 SCF..."
IMAGE_URI="${REGISTRY_URL}/${NAMESPACE}/video-download:${IMAGE_TAG}"

if tccli scf GetFunction --FunctionName ${FUNCTION_NAME} --region ${SCF_REGION} >/dev/null 2>&1; then
    echo "📝 更新现有函数..."
    
    # 更新代码
    tccli scf UpdateFunctionCode \
        --FunctionName ${FUNCTION_NAME} \
        --region ${SCF_REGION} \
        --Code "{\"ImageConfig\":{\"ImageType\":\"personal\",\"ImageUri\":\"${IMAGE_URI}\"}}"
    
    # 更新配置（环境变量等）
    tccli scf UpdateFunctionConfiguration \
        --FunctionName ${FUNCTION_NAME} \
        --region ${SCF_REGION} \
        --Environment "${ENV_VARS}" \
        --MemorySize 1024 \
        --Timeout 300
else
    echo "🆕 创建新函数..."
    tccli scf CreateFunction \
        --FunctionName ${FUNCTION_NAME} \
        --Runtime CustomImage \
        --Type HTTP \
        --Handler "not-used" \
        --Namespace default \
        --MemorySize 1024 \
        --Timeout 300 \
        --InitTimeout 60 \
        --Description "Video Download API - Download videos from Bilibili, YouTube, TikTok" \
        --region ${SCF_REGION} \
        --Environment "${ENV_VARS}" \
        --Code "{\"ImageConfig\":{\"ImageType\":\"personal\",\"ImageUri\":\"${IMAGE_URI}\",\"Command\":\"uvicorn\",\"Args\":\"app.main:app --host 0.0.0.0 --port 9000\",\"ContainerImageAccelerate\":true}}"
fi

echo "✅ SCF 部署完成"
echo ""

# 等待函数就绪
echo "⏳ 等待函数就绪..."
sleep 5

# 获取函数信息
echo "📋 获取函数信息..."
FUNCTION_INFO=$(tccli scf GetFunction --FunctionName ${FUNCTION_NAME} --region ${SCF_REGION} 2>/dev/null)

# 检查是否有触发器，没有则创建
if ! echo "$FUNCTION_INFO" | grep -q "apigw"; then
    echo "🔗 创建 API 网关触发器..."
    tccli scf CreateTrigger \
        --FunctionName ${FUNCTION_NAME} \
        --region ${SCF_REGION} \
        --TriggerName "video-download-api-trigger" \
        --Type "apigw" \
        --TriggerDesc "{\"api\":{\"authRequired\":\"FALSE\",\"requestConfig\":{\"method\":\"ANY\"},\"isIntegratedResponse\":\"TRUE\"},\"service\":{\"serviceName\":\"SCF_API_SERVICE\"},\"release\":{\"environmentName\":\"release\"}}" \
        2>/dev/null || echo "触发器可能已存在"
fi

# 再次获取函数信息以获取 URL
sleep 3
FUNCTION_INFO=$(tccli scf GetFunction --FunctionName ${FUNCTION_NAME} --region ${SCF_REGION} 2>/dev/null)

# 完成
echo ""
echo "=========================================="
echo "🎉 部署完成！"
echo "=========================================="
echo ""
echo "📍 函数名称: ${FUNCTION_NAME}"
echo "🌍 区域: ${SCF_REGION}"
echo "🐳 镜像: ${IMAGE_URI}"
echo ""
echo "📝 API 端点:"
echo "   - GET  /api/v1/health  - 健康检查"
echo "   - POST /api/v1/info    - 获取视频信息"
echo "   - POST /api/v1/download - 下载视频并上传 COS"
echo ""
echo "🧪 测试命令:"
echo "   curl <FUNCTION_URL>/api/v1/health"
echo ""
echo "💡 提示: 请在 SCF 控制台查看完整的函数 URL"
echo ""
