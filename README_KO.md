<p align="center">
  <h1 align="center">智枢 MindHub</h1>
  <p align="center">AI 채팅 × 문서 편집, 나란히 — 질문하고, 작성하고, 협업하세요</p>
</p>

<p align="center">
  <a href="README_KO.md">한국어</a> | <a href="README.md">English</a> | <a href="README_CN.md">中文</a>
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-b8863b?style=flat-square&labelColor=101f38"></a>
  <a href="https://github.com/hehe/mindhub/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/hehe/mindhub?style=flat-square&labelColor=101f38&color=b8863b"></a>
  <img alt="Go" src="https://img.shields.io/badge/Go-1.26-00ADD8?style=flat-square&labelColor=101f38&logo=go&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-4FC08D?style=flat-square&labelColor=101f38&logo=vue.js&logoColor=white">
</p>

---

## 미리보기

<p align="center">
  <img src="docs/wechat/尽调报告写作.png" alt="AI 채팅 + OnlyOffice — 실사 보고서" width="32%">
  <img src="docs/wechat/公文写作.png" alt="AI 채팅 + OnlyOffice — 문서 작성" width="32%">
  <img src="docs/wechat/ppt生成.png" alt="AI 채팅 + OnlyOffice — PPT 생성" width="32%">
</p>

> **왼쪽에서 AI와 대화 · 오른쪽에서 문서 편집 · 실시간 연동** — 왼쪽에서 AI와 상담하면서 오른쪽 OnlyOffice에서 AI가 문서를 작성하고 편집합니다. 보고서, 제안서, 프레젠테이션 — 대화하면서 실시간으로 완성하세요.

---

## 소개

**MindHub（智枢）**는 AI 지식 엔진과 온라인 문서 편집을 결합한, 엔터프라이즈급 문서 이해・지능형 작성・팀 협업 플랫폼입니다.

MindHub의 핵심 차별점은 「**AI 채팅 + OnlyOffice 에디터의 나란히 연동**」입니다：

- 🗣️ **왼쪽 패널**: AI와 대화 — 브레인스토밍, 지시, 반복
- 📝 **오른쪽 패널**: AI가 OnlyOffice에서 실시간으로 문서 작성・편집
- 🔄 **양방향**: 문서 편집하면서 대화 계속, 대화하면서 편집 계속 — 마치 함께 문서를 작성해 주는 AI 동료가 옆에 있는 듯한 경험

주요 기능：

- **RAG Q&A** — 소스 추적이 가능한 검색 증강 생성, 하이브리드 검색 및 멀티모달 분석 지원
- **에이전트 추론** — 멀티스텝 추론과 도구 사용, 스킬 샌드박스, 브라우저 제어, MCP 도구 체인
- **Wiki 정리** — 문서를 구조화된 Wiki로 자동 정리, 지식 그래프 시각화
- **온라인 문서 편집** — OnlyOffice 심층 통합, Word / Excel / PPT 온라인 보기 및 편집

## 빠른 시작

[Docker](https://www.docker.com/)와 [Git](https://git-scm.com/)이 필요합니다.

```bash
git clone https://github.com/hehe/mindhub.git
cd mindhub
cp .env.example .env
docker compose pull
docker compose up -d
```

**http://localhost**를 열고 설정 마법사를 따르세요.

| 서비스 | URL |
|---------|-----|
| Web UI | `http://localhost` |
| 백엔드 API | `http://localhost:8080` |
| 트레이싱 대시보드 | `http://localhost:3000` |

### 선택적 구성 요소

```bash
# OnlyOffice 온라인 문서 편집 활성화
docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml up -d

# 지식 그래프 활성화
docker compose --profile neo4j up -d

# 객체 스토리지 활성화
docker compose --profile minio up -d
```

## 기능

| 모듈 | 설명 |
|--------|-------------|
| 📝 온라인 편집 | OnlyOffice 심층 통합 — Word / Excel / PPT 인라인 편집, AI 채팅 + 에디터 나란히 실시간 연동 |
| 지식 베이스 | 문서, FAQ, Wiki 3가지 유형；폴더 트리 관리；청크 편집 및 버전 롤백 |
| 검색 | 키워드 + 벡터 하이브리드 검색；재정렬；부모-자식 청킹；GraphRAG（Neo4j） |
| 에이전트 | ReAct 추론；도구 사용（검색, 문서 읽기, 스킬, 브라우저, MCP）；멀티 에이전트 협업 |
| 샌드박스 | Docker / E2B / Cube 런타임；대화형 터미널 + GUI 데스크톱；스킬 마켓플레이스 |
| 데이터 소스 | Feishu / Confluence / GitLab / Notion / Yuque / DingTalk / Seafile / RSS 자동 동기화 |
| 문서 분석 | PDF / Word / PPT / Excel / CSV / Markdown / HTML / EPUB / XMind / 이미지 |
| 모델 | 30+ 내장 제공업체：OpenAI / DeepSeek / Qwen / Zhipu / Hunyuan / Gemini / Ollama 등 |
| 권한 | 멀티 워크스페이스 RBAC（4단계 역할）；API 키 범위；OIDC；감사 로그 |
| 관측 가능성 | Langfuse 트레이싱；문서 분석 타임라인；작업 큐 대시보드 |
| 배포 | Docker Compose / Kubernetes（Helm）/ Lite 단일 바이너리 / 데스크톱 앱 |

## 🔧 깊이 확장 가능한 지식 엔진

MindHub의 지식 파이프라인의 모든 요소는 교체 가능합니다 — 문서 분석부터 벡터 스토리지, 모델 제공업체부터 기반 데이터베이스까지.

### 문서 분석 엔진（8가지 선택）

| 엔진 | 설명 | 최적 용도 |
|--------|-------------|----------|
| **MinerU** | 자체 호스팅 고정밀 PDF 분석（레이아웃 분석 + OCR + 수식 인식） | 스캔 PDF, 학술 논문, 재무 보고서 |
| **MinerU Cloud** | MinerU 클라우드 API — 운영 불필요 | 상동（자체 호스팅 불필요） |
| **PaddleOCR-VL** | 자체 호스팅 OCR + 비전 언어 모델 파이프라인, 중국어 텍스트 인식 강점 | 중국어 스캔 문서, 영수증, 필기 |
| **PaddleOCR-VL Cloud** | PaddleOCR-VL AI Studio 클라우드 API | 중국어 OCR 빠른 도입 |
| **anydoc** | Go 네이티브 Office 문서 변환기, 인메모리에서 Python 불필요 | Word / PPT / Excel → Markdown |
| **MarkItDown** | Microsoft의 유니버설 문서 변환 — PDF, Word, PPT, Excel, Markdown, HTML | 범용 폴백 엔진 |
| **OpenDataLoader** | PDF 레이아웃 분석 엔진（Java 11+ 필요）, 복잡한 레이아웃 추출에 강점 | 다단 논문, 잡지, 복잡한 표 |
| **Builtin** | Python 기반 파서 제품군, OCR + VLM 멀티모달 강화 | 기본 엔진, 바로 사용 가능 |

### 벡터 스토어（7가지 선택）

| 엔진 | 규모 | 특징 |
|--------|-------|------------|
| **PostgreSQL（pgvector）** | 소~중규모 | 기본 엔진, 추가 종속성 없음 |
| **Elasticsearch v7/v8** | 대규모 | 성숙한 전문 검색 + 벡터 하이브리드 |
| **OpenSearch** | 대규모 | Elasticsearch의 OSS 포크, AWS 관리형 지원 |
| **Milvus** | 초대규모 | 전용 벡터 DB, 10억 규모 검색 |
| **Qdrant** | 중규모 | Rust 기반, 고성능, 간결한 API |
| **Weaviate** | 중규모 | GraphQL 네이티브, 벡터 + 객체 혼합 스토리지 |
| **SQLite-vec** | 임베디드 | 단일 파일 배포, Lite 모드에 최적 |

### 모델 제공업체（30+ 내장）

LLM / Embedding / Rerank / VLM / ASR 전체 커버, OpenAI 호환 프로토콜：

`OpenAI` · `DeepSeek` · `Anthropic` · `Gemini` · `Qwen` · `Zhipu GLM` · `Hunyuan` · `Moonshot` · `MiniMax` · `SiliconFlow` · `Volcengine` · `Alibaba Bailian` · `ModelScope` · `NVIDIA` · `Cohere` · `Jina` · `Pinecone` · `OpenRouter` · `LiteLLM` · `Ollama`（로컬）· `Azure OpenAI` · `Qianfan` · `Qiniu` · `GpuStack` · `LongCat` · `Mimo` · `Novita` · `Requesty` · `LKEAP` · `HuggingFace TEI` 등

### 데이터베이스 지원

| 데이터베이스 | 비고 |
|----------|-------|
| **PostgreSQL** | 기본, pgvector 확장 포함 |
| **MySQL** | 전통적인 RDBMS, 기존 MySQL 인프라를 보유한 팀에 적합 |
| **SQLite** | 임베디드, Lite 단일 파일 모드, 설정 불필요 |
| **DuckDB** | 컬럼형 분석 DB, 데이터셋의 로컬 OLAP 쿼리 지원 |

### 데이터 소스 커넥터（8가지 유형）

`Feishu` · `Confluence` · `GitLab` · `Notion` · `Yuque` · `DingTalk` · `Seafile` · `RSS` — 정기 자동 동기화, 증분 업데이트, 자격 증명 관리.

---

## 아키텍처

```
클라이언트 / IM 채널  →  MindHub 애플리케이션
                         ├── RAG Q&A
                         ├── 에이전트 추론
                         ├── Wiki 정리
                         └── 온라인 편집（OnlyOffice）
                              │
                         공유 지식 파이프라인
                         ├── 문서 분석（anydoc）
                         ├── 벡터 임베딩
                         └── 검색
                              │
                         런타임 서비스
                         ├── PostgreSQL（pgvector）
                         ├── Redis
                         ├── OnlyOffice Document Server
                         └── 객체 스토리지（선택 사항）
```

각 구성 요소는 교체 및 확장 가능합니다. 온프레미스 또는 프라이빗 클라우드에서 실행됩니다.

## 개발

```bash
make dev-start      # 인프라스트럭처 시작
make dev-app        # 백엔드 시작（새 터미널에서）
make dev-frontend   # 프론트엔드 시작（새 터미널에서）
```

- 프론트엔드 변경 사항은 자동 핫 리로드
- 백엔드 변경 사항은 5~10초 내 재시작
- Docker 이미지 재빌드 불필요

## 기여

이슈와 풀 리퀘스트를 환영합니다.

1. Fork → 브랜치 생성 → 변경 사항 커밋 → PR 열기
2. Go 코드는 `gofmt`로 포맷
3. [Conventional Commits](https://www.conventionalcommits.org/)를 따르세요

```bash
make fmt      # 포맷
make lint     # 린트
make test     # 테스트
```

## 기반 프로젝트

MindHub（智枢）는 다음의 뛰어난 오픈소스 프로젝트 위에 구축되었습니다：

| 프로젝트 | 역할 | 라이선스 |
|---------|------|---------|
| [WeKnora](https://github.com/Tencent/WeKnora) | AI 지식 엔진（RAG + Agent + Wiki 코어） | MIT |
| [OnlyOffice](https://github.com/ONLYOFFICE/DocumentServer) | 온라인 문서 편집기 | AGPL-3.0 |

MindHub는 WeKnora를 OnlyOffice와의 깊은 통합으로 확장하여, AI가 지식을 검색할 뿐만 아니라 편집기 내에서 직접 문서를 작성하고 편집할 수 있도록 했습니다. 성능 개선, 배포 안정화, 중국어 로컬라이제이션 강화도 함께 이루어졌습니다.

모든 업스트림 기여자분들께 감사드립니다.

## 문의

<p align="center">
  <img src="docs/wechat/联系作者.jpg" alt="제작자에게 연락" width="280">
</p>

---

## 라이선스

[MIT License](./LICENSE)