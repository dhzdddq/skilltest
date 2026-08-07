# Dockerfile —— 测试服务容器化
#
# 面试讲点:
# 1. 容器化保证测试环境一致性,消除"在我机器上能跑"问题
# 2. 多阶段构建:builder 安装依赖,runner 只保留运行时
# 3. docker-compose 一键启动 AI 服务 + RAG 服务 + 跑测试

# ============ 构建阶段 ============
FROM python:3.12-slim AS builder

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ && \
    rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ============ 运行阶段 ============
FROM python:3.12-slim AS runner

WORKDIR /app

# 从 builder 复制已安装的包
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# 复制项目代码
COPY . .

# 暴露端口(AI 服务 8000,RAG 服务 8001)
EXPOSE 8000 8001

# 默认启动 AI 服务(可通过 docker-compose 覆盖)
CMD ["uvicorn", "target_app.app:app", "--host", "0.0.0.0", "--port", "8000"]
