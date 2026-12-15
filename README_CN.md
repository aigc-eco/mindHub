<p align="center">
  <h1 align="center">智枢 MindHub</h1>
  <p align="center">AI 对话 × 文档编辑，左右联动 — 让知识可问、可写、可协作</p>
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-b8863b?style=flat-square&labelColor=101f38"></a>
  <a href="https://github.com/hehe/mindhub/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/hehe/mindhub?style=flat-square&labelColor=101f38&color=b8863b"></a>
  <img alt="Go" src="https://img.shields.io/badge/Go-1.26-00ADD8?style=flat-square&labelColor=101f38&logo=go&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-4FC08D?style=flat-square&labelColor=101f38&logo=vue.js&logoColor=white">
</p>

<p align="center">
  <a href="README_CN.md">中文</a> | <a href="README.md">English</a>
</p>

---

## 预览

<p align="center">
  <img src="docs/wechat/尽调报告写作.png" alt="AI 对话 + OnlyOffice 左右联动 — 尽调报告写作" width="32%">
  <img src="docs/wechat/公文写作.png" alt="AI 对话 + OnlyOffice 左右联动 — 公文写作" width="32%">
  <img src="docs/wechat/ppt生成.png" alt="AI 对话 + OnlyOffice 左右联动 — PPT 生成" width="32%">
</p>

> **左侧 AI 对话 · 右侧文档编辑 · 实时联动** — 你跟 AI 讨论方案，AI 同时在 OnlyOffice 里帮你写出来、改出来。写报告、拟公文、生成 PPT，边说边写。

---

## 简介

**智枢（MindHub）** 融合了 AI 知识引擎与在线文档编辑，面向企业级的文档理解、智能写作与团队协作。

它不是"又一个 RAG 问答工具"——MindHub 的独特之处在于 **AI 对话与 OnlyOffice 文档编辑器左右联动**：

- 🗣️ **左侧对话**：跟 AI 讨论方案、下达指令、反复推敲
- 📝 **右侧编辑**：AI 在 OnlyOffice 里实时生成 / 修改文档，所见即所得
- 🔄 **双向协同**：改了文档可以继续聊，聊完继续改，像有个会写文档的 AI 同事坐在你旁边

核心能力：

- **RAG 问答** — 基于知识库的检索增强生成，答案可溯源，支持混合检索与多模态解析
- **Agent 推理** — 多步推理与工具调用，支持技能沙箱、浏览器操控、MCP 工具链
- **Wiki 整理** — 自动将文档整理成结构化 Wiki，带知识图谱可视化
- **在线文档编辑** — 深度集成 OnlyOffice，支持 Word / Excel / PPT 在线查看与编辑，AI 可直接操控文档

## 快速开始

需要 [Docker](https://www.docker.com/) 和 [Git](https://git-scm.com/)。

```bash
git clone https://github.com/hehe/mindhub.git
cd mindhub
cp .env.example .env
docker compose pull
docker compose up -d
```

打开 **http://localhost**，按引导完成初始化。

| 服务 | 地址 |
|------|------|
| Web UI | `http://localhost` |
| 后端 API | `http://localhost:8080` |
| 追踪面板 | `http://localhost:3000` |

### 可选组件

```bash
# 启用 OnlyOffice 在线文档编辑
docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml up -d

# 启用知识图谱
docker compose --profile neo4j up -d

# 启用对象存储
docker compose --profile minio up -d
```

## 功能特性

| 模块 | 说明 |
|------|------|
| 📝 在线文档编辑 | 深度集成 OnlyOffice，Word / Excel / PPT 在线编辑；AI 对话与编辑器左右联动，边说边写 |
| 知识库 | 支持文档、FAQ、Wiki 三种类型；文件夹树管理；分块编辑与版本回滚 |
| 检索 | 关键词 + 向量混合检索；重排序；父子分块；GraphRAG（Neo4j） |
| Agent | ReAct 推理；工具调用（搜索、文档读取、技能、浏览器、MCP）；多智能体协作 |
| 沙箱 | Docker / E2B / Cube 运行时；交互终端 + 图形桌面；技能市场安装 |
| 数据源 | Feishu / Confluence / GitLab / Notion / Yuque / DingTalk / Seafile / RSS 自动同步 |
| 文档解析 | PDF / Word / PPT / Excel / CSV / Markdown / HTML / EPUB / XMind / 图片 |
| 模型 | 29 个内置供应商：OpenAI / DeepSeek / Qwen / Zhipu / Hunyuan / Gemini / Ollama 等 |
| 权限 | 多工作空间 RBAC（4 级角色）；API Key 权限范围；OIDC；审计日志 |
| 可观测 | Langfuse 追踪；文档解析时间线；任务队列看板 |
| 部署 | Docker Compose / Kubernetes (Helm) / Lite 单文件 / 桌面应用 |

## 🔧 知识引擎深度可扩展

MindHub 的知识管线每一个环节都可以按需替换，从文档解析到向量存储、从模型供应商到底层数据库，企业可以根据自己的基础设施自由组合。

### 文档解析引擎（8 种可选）

| 引擎 | 说明 | 适用场景 |
|------|------|----------|
| **MinerU** | 自部署的高精度 PDF 解析（版面分析 + OCR + 公式识别），支持表格还原与阅读顺序排序 | 高质量 PDF 扫描件、学术论文、财报 |
| **MinerU Cloud** | MinerU 云端 API，免运维 | 同上，不想自己维护 MinerU 服务 |
| **PaddleOCR-VL** | 自部署的 OCR + 视觉语言模型流水线，中文识别能力突出 | 中文扫描文档、票据、手写体 |
| **PaddleOCR-VL Cloud** | PaddleOCR-VL AI Studio 云端 API | 同上，快速接入 |
| **anydoc** | Go 原生集成的 Office 文档转换器，进程内运行无 Python 开销 | Word / PPT / Excel 转 Markdown |
| **MarkItDown** | 微软开源的全能文档转换库，PDF / Word / PPT / Excel / Markdown / HTML 多格式覆盖 | 通用文档转换的兜底引擎 |
| **OpenDataLoader** | PDF 版面分析引擎（需 Java 11+），擅长复杂版面的结构化提取 | 双栏论文、杂志排版、复杂表格 |
| **Builtin** | 内置 Python 解析套件，支持 OCR + VLM 多模态增强 | 默认引擎，开箱即用 |

> 每种知识库都可以独立指定解析引擎，并配置引擎级参数（如 MinerU endpoint、API Key、超时时间等）。

### 向量存储（7 种可选）

| 引擎 | 适用规模 | 特点 |
|------|----------|------|
| **PostgreSQL (pgvector)** | 中小规模 | 默认引擎，零额外依赖，与业务库同库 |
| **Elasticsearch v7/v8** | 大规模 | 成熟的全文检索 + 向量混合搜索 |
| **OpenSearch** | 大规模 | Elasticsearch 的开源分支，AWS 托管友好 |
| **Milvus** | 超大规模 | 专业向量数据库，十亿级向量检索 |
| **Qdrant** | 中等规模 | Rust 编写，高性能，API 简洁 |
| **Weaviate** | 中等规模 | GraphQL 原生支持，自带向量+对象混合存储 |
| **SQLite-vec** | 嵌入式 | 单文件部署，Lite 模式首选，零运维 |

### 模型供应商（30+ 内置）

LLM / Embedding / Rerank / VLM / ASR 全覆盖，支持 OpenAI 兼容协议：

`OpenAI` · `DeepSeek` · `Anthropic` · `Gemini` · `Qwen / 通义千问` · `智谱 GLM` · `混元 Hunyuan` · `Moonshot` · `MiniMax` · `SiliconFlow` · `火山引擎` · `阿里云百炼` · `ModelScope` · `NVIDIA` · `Cohere` · `Jina` · `Pinecone` · `OpenRouter` · `LiteLLM` · `Ollama`（本地部署）· `Azure OpenAI` · `千帆 Qianfan` · `七牛 Qiniu` · `GpuStack` · `LongCat` · `Mimo` · `Novita` · `Requesty` · `LKEAP` · `HuggingFace TEI` 等

### 数据库支持

| 数据库 | 说明 |
|--------|------|
| **PostgreSQL** | 默认数据库，支持 pgvector 向量插件 |
| **MySQL** | 传统关系型数据库，适合已有 MySQL 基础设施的团队 |
| **SQLite** | 嵌入式数据库，Lite 单文件模式使用，零配置 |
| **DuckDB** | 列式分析数据库，用于数据集的本地 OLAP 查询 |

### 数据源连接器（8 种）

`飞书` · `Confluence` · `GitLab` · `Notion` · `语雀` · `钉钉` · `Seafile` · `RSS` — 支持定时自动同步、增量更新、凭证管理。

---

## 架构

```
客户端/IM 渠道  →  MindHub 应用
                     ├── RAG 问答
                     ├── Agent 推理
                     ├── Wiki 整理
                     └── 在线文档编辑 (OnlyOffice)
                          │
                    共享知识管线
                     ├── 文档解析 (anydoc)
                     ├── 向量化
                     └── 检索
                          │
                    运行时服务
                     ├── PostgreSQL (pgvector)
                     ├── Redis
                     ├── OnlyOffice Document Server
                     └── 对象存储 (可选)
```

每个组件都可以替换或扩展，支持本地或私有云部署。

## 开发

```bash
make dev-start      # 启动基础设施
make dev-app        # 启动后端（新终端）
make dev-frontend   # 启动前端（新终端）
```

- 前端修改自动热重载
- 后端修改快速重启（5-10秒）
- 无需重建 Docker 镜像

## 贡献

欢迎提 Issue 和 Pull Request。

1. Fork → 创建分支 → 提交修改 → 开 PR
2. Go 代码使用 `gofmt` 格式化
3. 遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范

```bash
make fmt      # 格式化
make lint     # 检查
make test     # 测试
```

## 站在巨人的肩膀上

智枢（MindHub）建立在以下优秀开源项目之上：

| 项目 | 角色 | 许可证 |
|------|------|--------|
| [WeKnora](https://github.com/Tencent/WeKnora) | AI 知识引擎（RAG + Agent + Wiki 核心） | MIT |
| [OnlyOffice](https://github.com/ONLYOFFICE/DocumentServer) | 在线文档编辑器 | AGPL-3.0 |

MindHub 在 WeKnora 的基础上做了大量扩展，其中最核心的是 **OnlyOffice 深度集成**——让 AI 不仅能搜索知识，还能在文档编辑器里直接帮你写、帮你改。同时我们也做了性能优化、部署加固、中文本地化等工作。

感谢所有上游项目的贡献者。

## 联系作者

<p align="center">
  <img src="docs/wechat/联系作者.jpg" alt="联系作者" width="280">
</p>

---

## 许可证

[MIT License](./LICENSE)