FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# 使用清华镜像源安装依赖
RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple --upgrade pip

# 复制 requirements 并安装
COPY backend/requirements.txt /app/requirements.txt
RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 复制应用代码
COPY backend/ /app/backend/
COPY frontend/ /app/frontend/

# 暴露端口
EXPOSE 8800

# 启动命令
CMD ["python", "backend/main.py"]
