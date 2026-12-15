<p align="center">
  <h1 align="center">智枢 MindHub</h1>
  <p align="center">AI Chat × Document Editing, Side by Side — Ask, Write, Collaborate</p>
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-b8863b?style=flat-square&labelColor=101f38"></a>
  <a href="https://github.com/hehe/mindhub/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/hehe/mindhub?style=flat-square&labelColor=101f38&color=b8863b"></a>
  <img alt="Go" src="https://img.shields.io/badge/Go-1.26-00ADD8?style=flat-square&labelColor=101f38&logo=go&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-4FC08D?style=flat-square&labelColor=101f38&logo=vue.js&logoColor=white">
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_CN.md">中文</a>
</p>

---

## Preview

<p align="center">
  <img src="docs/wechat/尽调报告写作.png" alt="AI Chat + OnlyOffice — Due Diligence Report" width="32%">
  <img src="docs/wechat/公文写作.png" alt="AI Chat + OnlyOffice — Document Drafting" width="32%">
  <img src="docs/wechat/ppt生成.png" alt="AI Chat + OnlyOffice — PPT Generation" width="32%">
</p>

> **Chat on the left, document editor on the right, working together in real time** — discuss with AI on one side while it writes and revises your document in OnlyOffice on the other. Reports, proposals, presentations — talk it through, watch it happen.

---

## Introduction

**MindHub（智枢）** combines an AI knowledge engine with online document editing — built for enterprise-grade document understanding, intelligent writing, and team collaboration.

It's not "yet another RAG Q&A tool." MindHub's killer feature is the **side-by-side AI chat + OnlyOffice editor**:

- 🗣️ **Left panel**: Chat with AI — brainstorm, give instructions, iterate
- 📝 **Right panel**: AI writes and edits in OnlyOffice in real time — what you see is what you get
- 🔄 **Bidirectional**: Edit the doc, keep chatting. Chat more, keep editing. Like having an AI coworker who actually writes documents with you.

Core capabilities:

- **RAG Q&A** — Retrieval-augmented generation with source tracing, hybrid search, and multimodal parsing
- **Agent Reasoning** — Multi-step reasoning with tool use, skill sandboxes, browser control, and MCP toolchain
- **Wiki Organization** — Auto-structure documents into wikis with knowledge graph visualization
- **Online Document Editing** — Deep OnlyOffice integration: view and edit Word / Excel / PPT inline, with AI-driven document manipulation

## Quick Start

Requires [Docker](https://www.docker.com/) and [Git](https://git-scm.com/).

```bash
git clone https://github.com/hehe/mindhub.git
cd mindhub
cp .env.example .env
docker compose pull
docker compose up -d
```

Open **http://localhost** and follow the setup wizard.

| Service | URL |
|---------|-----|
| Web UI | `http://localhost` |
| Backend API | `http://localhost:8080` |
| Tracing Dashboard | `http://localhost:3000` |

### Optional Components

```bash
# Enable OnlyOffice online document editing
docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml up -d

# Enable knowledge graph
docker compose --profile neo4j up -d

# Enable object storage
docker compose --profile minio up -d
```

## Features

| Module | Description |
|--------|-------------|
| 📝 Online Editing | Deep OnlyOffice integration — Word / Excel / PPT inline editing; AI chat + editor side-by-side with real-time linked editing |
| Knowledge Base | Document, FAQ, and Wiki types; folder tree management; chunk editing and version rollback |
| Search | Keyword + vector hybrid search; reranking; parent-child chunking; GraphRAG (Neo4j) |
| Agent | ReAct reasoning; tool use (search, doc read, skills, browser, MCP); multi-agent collaboration |
| Sandbox | Docker / E2B / Cube runtimes; interactive terminal + graphical desktop; skill marketplace |
| Data Sources | Feishu / Confluence / GitLab / Notion / Yuque / DingTalk / Seafile / RSS auto-sync |
| Doc Parsing | PDF / Word / PPT / Excel / CSV / Markdown / HTML / EPUB / XMind / images |
| Models | 29 built-in providers: OpenAI / DeepSeek / Qwen / Zhipu / Hunyuan / Gemini / Ollama and more |
| Permissions | Multi-workspace RBAC (4 roles); API key scopes; OIDC; audit logging |
| Observability | Langfuse tracing; document parsing timeline; task queue dashboard |
| Deployment | Docker Compose / Kubernetes (Helm) / Lite single binary / Desktop app |

## 🔧 Deeply Extensible Knowledge Engine

Every link in MindHub's knowledge pipeline is swappable — from document parsing to vector storage, from model providers to the underlying database. Mix and match to fit your infrastructure.

### Document Parsing Engines (8 options)

| Engine | Description | Best For |
|--------|-------------|----------|
| **MinerU** | Self-hosted high-precision PDF parsing (layout analysis + OCR + formula recognition), with table reconstruction and reading-order sorting | Scanned PDFs, academic papers, financial reports |
| **MinerU Cloud** | MinerU cloud API — no ops required | Same as above, without self-hosting |
| **PaddleOCR-VL** | Self-hosted OCR + vision-language model pipeline, strong Chinese text recognition | Chinese scanned docs, receipts, handwriting |
| **PaddleOCR-VL Cloud** | PaddleOCR-VL AI Studio cloud API | Quick onboarding for Chinese OCR |
| **anydoc** | Go-native Office document converter, in-process with zero Python overhead | Word / PPT / Excel → Markdown |
| **MarkItDown** | Microsoft's universal document converter — PDF, Word, PPT, Excel, Markdown, HTML | General-purpose fallback engine |
| **OpenDataLoader** | PDF layout analysis engine (Java 11+), excels at complex layout extraction | Multi-column papers, magazines, complex tables |
| **Builtin** | Python-based parser suite with OCR + VLM multimodal enhancement | Default engine, works out of the box |

> Each knowledge base can independently specify a parser engine with per-engine configuration (endpoint, API key, timeouts, etc.).

### Vector Stores (7 options)

| Engine | Scale | Highlights |
|--------|-------|------------|
| **PostgreSQL (pgvector)** | Small–Medium | Default engine, zero extra dependencies, co-located with app DB |
| **Elasticsearch v7/v8** | Large | Mature full-text + vector hybrid search |
| **OpenSearch** | Large | Open-source Elasticsearch fork, AWS-managed friendly |
| **Milvus** | Very Large | Purpose-built vector DB, billion-scale retrieval |
| **Qdrant** | Medium | Rust-based, high-performance, clean API |
| **Weaviate** | Medium | GraphQL-native, combined vector + object storage |
| **SQLite-vec** | Embedded | Single-file deployment, ideal for Lite mode, zero ops |

### Model Providers (30+ built-in)

LLM / Embedding / Rerank / VLM / ASR — full coverage, OpenAI-compatible protocol:

`OpenAI` · `DeepSeek` · `Anthropic` · `Gemini` · `Qwen` · `Zhipu GLM` · `Hunyuan` · `Moonshot` · `MiniMax` · `SiliconFlow` · `Volcengine` · `Alibaba Bailian` · `ModelScope` · `NVIDIA` · `Cohere` · `Jina` · `Pinecone` · `OpenRouter` · `LiteLLM` · `Ollama` (local) · `Azure OpenAI` · `Qianfan` · `Qiniu` · `GpuStack` · `LongCat` · `Mimo` · `Novita` · `Requesty` · `LKEAP` · `HuggingFace TEI` and more

### Database Support

| Database | Notes |
|----------|-------|
| **PostgreSQL** | Default, with pgvector extension |
| **MySQL** | Traditional RDBMS, fits teams with existing MySQL infrastructure |
| **SQLite** | Embedded, used in Lite single-file mode, zero config |
| **DuckDB** | Columnar analytical DB, powers local OLAP queries for datasets |

### Data Source Connectors (8 types)

`Feishu` · `Confluence` · `GitLab` · `Notion` · `Yuque` · `DingTalk` · `Seafile` · `RSS` — scheduled auto-sync, incremental updates, credential management.

---

## Architecture

```
Clients / IM Channels  →  MindHub Application
                           ├── RAG Q&A
                           ├── Agent Reasoning
                           ├── Wiki Organization
                           └── Online Editing (OnlyOffice)
                                │
                          Shared Knowledge Pipeline
                           ├── Document Parsing (anydoc)
                           ├── Vector Embedding
                           └── Search
                                │
                          Runtime Services
                           ├── PostgreSQL (pgvector)
                           ├── Redis
                           ├── OnlyOffice Document Server
                           └── Object Storage (optional)
```

Every component is replaceable or extensible. Runs on-prem or in private cloud.

## Development

```bash
make dev-start      # Start infrastructure
make dev-app        # Start backend (new terminal)
make dev-frontend   # Start frontend (new terminal)
```

- Frontend changes hot-reload automatically
- Backend changes restart in 5-10 seconds
- No Docker image rebuilds needed

## Contributing

Issues and pull requests are welcome.

1. Fork → create branch → commit changes → open PR
2. Format Go code with `gofmt`
3. Follow [Conventional Commits](https://www.conventionalcommits.org/)

```bash
make fmt      # Format
make lint     # Lint
make test     # Test
```

## Built On

MindHub（智枢）is built on top of these excellent open-source projects:

| Project | Role | License |
|---------|------|---------|
| [WeKnora](https://github.com/Tencent/WeKnora) | AI knowledge engine (RAG + Agent + Wiki core) | MIT |
| [OnlyOffice](https://github.com/ONLYOFFICE/DocumentServer) | Online document editor | AGPL-3.0 |

MindHub extends WeKnora with deep OnlyOffice integration — so AI doesn't just search your knowledge, it writes and edits documents for you right inside the editor. We've also made performance improvements, deployment hardening, and Chinese localization enhancements.

Thank you to all upstream contributors.

## Contact

<p align="center">
  <img src="docs/wechat/联系作者.jpg" alt="Contact Author" width="280">
</p>

---

## License

[MIT License](./LICENSE)