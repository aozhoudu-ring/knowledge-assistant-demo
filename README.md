# 企业研发知识库助手（Agent + RAG）｜面试演示 Demo

面向研发团队的企业知识库问答助手：**先取证再回答**，答案必须给出可追溯引用；证据不足时明确不确定并给出下一步动作。配套 **可观测指标体系**（工具调用/空检索率/引用命中率/结构合规率等），支持 **Docker Compose 一键起全栈**（Milvus + Postgres + API）。

---

## 面试现场演示（1 分钟流程）

1. 一键起服务：Milvus + Postgres + API  
2. 在网页输入问题 → 返回结构化 JSON（带 tool_trace）  
3. citations 列表可点击 → 弹窗展示原文（可审计）  
4. 点击“指标面板” → 看到空检索率/引用命中率/工具分布等

---

## 核心能力（简历对应）

- **“先取证再回答”策略框架**：必检索、最多 3 轮、引用溯源、结构化输出、证据不足不硬答
- **可观测体系**：tool_trace/命中/反馈落库 + 指标白名单统计（空检索率/引用命中率/工具分布等）
- **目的**：验证 RAG 可信度优化方案，沉淀可复用评测与迭代方法论

---

## 技术栈

- API：FastAPI + Uvicorn
- 向量检索：Milvus（RAG backend）
- 结构化/日志/指标：PostgreSQL
- 部署：Docker Compose（全栈一键起）
- 测试：pytest
- 备注：embedding 支持 **hash（演示/离线稳定）**，可扩展到 bge 等真实模型

---

## 快速开始（推荐：Docker 方式）

> 前提：Docker Desktop + WSL2 集成已可用；网络需要代理时请先在 Docker Desktop 配置 HTTPS Proxy。

### 1) 启动全栈（Milvus + Postgres + API）

```bash
docker compose up -d --build
```

### 2) 初始化数据库 + 入库 + Milvus 灌向量 + 冒烟测试（一次完成）

```bash
./scripts/bootstrap_docker.sh
```

### 3) 打开网页

- 浏览器访问：`http://localhost:8000/`

---

## 本地开发（venv 方式）

### 1) 启动依赖

```bash
docker compose up -d
```

### 2) 激活环境并启动 API

```bash
source .venv_demo/bin/activate
DEMO_RETRIEVER_BACKEND=milvus ./scripts/dev.sh
```

---

## 关键接口（面试时可讲）

### 健康检查

- `GET /healthz`
- `GET /db/healthz`

### 对话（固定 JSON 输出）

- `POST /chat`

```json
{
  "query": "为什么必须先检索再回答？",
  "category": "all"
}
```

返回关键字段：

- `citations[]`：`source_file + page + chunk_id`
- `tool_trace[]`：工具调用轨迹（含 backend、分数、门控策略）
- `uncertainty`：证据不足时为 true，并返回 `missing_info/next_actions`

### 打开引用原文（用于前端弹窗）

- `GET /citations/open?doc_id=...&chunk_id=...`

### 指标白名单

- `GET /metrics?metric_key=...&days=7`（days 范围建议 1–90）

常用 metric_key：

- `tool_usage_by_tool`
- `empty_retrieval_rate_overall`
- `citation_hit_rate`
- `json_compliance_rate`

---

## Repo 结构

- `app/`：FastAPI + Agent/RAG 核心逻辑
- `static/`：极简前端（citations 可点击 + 指标面板）
- `scripts/`：入库、迁移、Docker bootstrap 等脚本
- `db/`：schema / 迁移 SQL
- `data/raw/`：示例知识库文档
- `tests/`：轻量回归测试

---

## 常见问题排查

### 1) 拉镜像超时 / 不能访问 Docker Hub

- 现象：`failed to resolve source metadata ... Docker Desktop has no HTTPS proxy`
- 处理：Docker Desktop → Settings → Proxies，配置 HTTP/HTTPS Proxy（与你系统代理一致），Apply & Restart

### 2) 访问 localhost 被系统代理拦截（偶发 502/无响应）

- 建议浏览器用：`http://localhost:8000/`
- 终端 curl 建议加：`--noproxy '*'`

### 3) 端口 8000 占用

```bash
sudo lsof -nP -iTCP:8000 -sTCP:LISTEN || true
```

### 4) 重新初始化（清库重来）

> 会删除 volumes 数据（谨慎使用）

```bash
docker compose down -v
docker compose up -d --build
./scripts/bootstrap_docker.sh
```
