# Interview Demo - 企业研发知识助手（Agent + RAG）

## 环境
- Python 3.10
- Docker Desktop + WSL2 Integration
- venv: .venv_demo

## 启动依赖服务（Milvus + Postgres）
~~~bash
docker compose up -d
curl -sSf http://127.0.0.1:9091/healthz && echo
~~~

## 启动 API（开发模式）
~~~bash
./scripts/dev.sh
~~~

## 测试
~~~bash
pytest -q
~~~
