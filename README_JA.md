<p align="center">
  <h1 align="center">智枢 MindHub</h1>
  <p align="center">AI チャット × ドキュメント編集、サイドバイサイド — 質問、作成、コラボレーション</p>
</p>

<p align="center">
  <a href="README_JA.md">日本語</a> | <a href="README.md">English</a> | <a href="README_CN.md">中文</a>
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-b8863b?style=flat-square&labelColor=101f38"></a>
  <a href="https://github.com/hehe/mindhub/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/hehe/mindhub?style=flat-square&labelColor=101f38&color=b8863b"></a>
  <img alt="Go" src="https://img.shields.io/badge/Go-1.26-00ADD8?style=flat-square&labelColor=101f38&logo=go&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-4FC08D?style=flat-square&labelColor=101f38&logo=vue.js&logoColor=white">
</p>

---

## プレビュー

<p align="center">
  <img src="docs/wechat/尽调报告写作.png" alt="AI チャット + OnlyOffice — デューデリジェンスレポート" width="32%">
  <img src="docs/wechat/公文写作.png" alt="AI チャット + OnlyOffice — 文書作成" width="32%">
  <img src="docs/wechat/ppt生成.png" alt="AI チャット + OnlyOffice — PPT 生成" width="32%">
</p>

> **左側で AI と会話 · 右側でドキュメント編集 · リアルタイム連動** — 左側で AI と相談しながら、右側の OnlyOffice で AI が文書を作成・編集します。レポート、提案書、プレゼン資料 — 話しながら、その場で形に。

---

## 概要

**MindHub（智枢）** は、AI 知識エンジンとオンラインドキュメント編集を組み合わせた、エンタープライズ向けのドキュメント理解・インテリジェントライティング・チームコラボレーションプラットフォームです。

MindHub の最大の特徴は「**AI チャット + OnlyOffice エディタのサイドバイサイド連動**」です：

- 🗣️ **左パネル**：AI と会話 — ブレインストーミング、指示、反復
- 📝 **右パネル**：AI が OnlyOffice でリアルタイムに文書を作成・編集
- 🔄 **双方向**：ドキュメントを編集しながら会話を続け、会話しながら編集を続ける — まるで一緒に文書を書いてくれる AI の同僚が隣にいるような体験

主な機能：

- **RAG Q&A** — ソーストレース付きの検索拡張生成、ハイブリッド検索とマルチモーダル解析に対応
- **エージェント推論** — マルチステップ推論とツール使用、スキルサンドボックス、ブラウザ制御、MCP ツールチェーン
- **Wiki 整理** — ドキュメントを構造化 Wiki に自動整理、ナレッジグラフ可視化
- **オンラインドキュメント編集** — OnlyOffice を深く統合し、Word / Excel / PPT の表示・編集が可能

## クイックスタート

[Docker](https://www.docker.com/) と [Git](https://git-scm.com/) が必要です。

```bash
git clone https://github.com/hehe/mindhub.git
cd mindhub
cp .env.example .env
docker compose pull
docker compose up -d
```

**http://localhost** を開き、セットアップウィザードに従ってください。

| サービス | URL |
|---------|-----|
| Web UI | `http://localhost` |
| バックエンド API | `http://localhost:8080` |
| トレーシングダッシュボード | `http://localhost:3000` |

### オプションコンポーネント

```bash
# OnlyOffice オンラインドキュメント編集を有効化
docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml up -d

# ナレッジグラフを有効化
docker compose --profile neo4j up -d

# オブジェクトストレージを有効化
docker compose --profile minio up -d
```

## 機能

| モジュール | 説明 |
|--------|-------------|
| 📝 オンライン編集 | OnlyOffice を深く統合 — Word / Excel / PPT インライン編集、AI チャット + エディタのサイドバイサイド連動 |
| ナレッジベース | ドキュメント、FAQ、Wiki の 3 タイプ；フォルダツリー管理；チャンク編集とバージョンロールバック |
| 検索 | キーワード + ベクトルハイブリッド検索；リランキング；親子チャンキング；GraphRAG（Neo4j） |
| エージェント | ReAct 推論；ツール使用（検索、ドキュメント読込、スキル、ブラウザ、MCP）；マルチエージェント協調 |
| サンドボックス | Docker / E2B / Cube ランタイム；インタラクティブ端末 + GUI デスクトップ；スキルマーケットプレイス |
| データソース | Feishu / Confluence / GitLab / Notion / Yuque / DingTalk / Seafile / RSS 自動同期 |
| ドキュメント解析 | PDF / Word / PPT / Excel / CSV / Markdown / HTML / EPUB / XMind / 画像 |
| モデル | 30+ の組み込みプロバイダー：OpenAI / DeepSeek / Qwen / Zhipu / Hunyuan / Gemini / Ollama など |
| 権限 | マルチワークスペース RBAC（4 段階のロール）；API キースコープ；OIDC；監査ログ |
| 可観測性 | Langfuse トレーシング；ドキュメント解析タイムライン；タスクキューダッシュボード |
| デプロイ | Docker Compose / Kubernetes（Helm）/ Lite シングルバイナリ / デスクトップアプリ |

## 🔧 深く拡張可能な知識エンジン

MindHub の知識パイプラインのすべての要素は交換可能です — ドキュメント解析からベクトルストレージ、モデルプロバイダーから基盤データベースまで。

### ドキュメント解析エンジン（8 種類）

| エンジン | 説明 | 最適な用途 |
|--------|-------------|----------|
| **MinerU** | セルフホストの高精度 PDF 解析（レイアウト分析 + OCR + 数式認識） | スキャン PDF、学術論文、財務報告書 |
| **MinerU Cloud** | MinerU クラウド API — 運用不要 | 同上（セルフホスト不要） |
| **PaddleOCR-VL** | セルフホストの OCR + 視覚言語モデルパイプライン、中国語テキスト認識に強み | 中国語スキャン文書、領収書、手書き |
| **PaddleOCR-VL Cloud** | PaddleOCR-VL AI Studio クラウド API | 中国語 OCR のクイック導入 |
| **anydoc** | Go ネイティブの Office ドキュメント変換、インメモリで Python 不要 | Word / PPT / Excel → Markdown |
| **MarkItDown** | Microsoft のユニバーサルドキュメント変換 — PDF、Word、PPT、Excel、Markdown、HTML | 汎用フォールバックエンジン |
| **OpenDataLoader** | PDF レイアウト分析エンジン（Java 11+ 必須）、複雑なレイアウト抽出に強み | 段組み論文、雑誌、複雑な表 |
| **Builtin** | Python ベースのパーサースイート、OCR + VLM マルチモーダル強化 | デフォルトエンジン、すぐに使える |

### ベクトルストア（7 種類）

| エンジン | スケール | 特徴 |
|--------|-------|------------|
| **PostgreSQL（pgvector）** | 小〜中規模 | デフォルトエンジン、追加依存なし |
| **Elasticsearch v7/v8** | 大規模 | 成熟した全文検索 + ベクトルハイブリッド |
| **OpenSearch** | 大規模 | Elasticsearch の OSS フォーク、AWS マネージド対応 |
| **Milvus** | 超大規模 | 専用ベクトル DB、10 億規模の検索 |
| **Qdrant** | 中規模 | Rust 製、高性能、シンプルな API |
| **Weaviate** | 中規模 | GraphQL ネイティブ、ベクトル + オブジェクト混合ストレージ |
| **SQLite-vec** | 組み込み | シングルファイル配置、Lite モードに最適 |

### モデルプロバイダー（30+ 組み込み）

LLM / Embedding / Rerank / VLM / ASR をフルカバー、OpenAI 互換プロトコル：

`OpenAI` · `DeepSeek` · `Anthropic` · `Gemini` · `Qwen` · `Zhipu GLM` · `Hunyuan` · `Moonshot` · `MiniMax` · `SiliconFlow` · `Volcengine` · `Alibaba Bailian` · `ModelScope` · `NVIDIA` · `Cohere` · `Jina` · `Pinecone` · `OpenRouter` · `LiteLLM` · `Ollama`（ローカル）· `Azure OpenAI` · `Qianfan` · `Qiniu` · `GpuStack` · `LongCat` · `Mimo` · `Novita` · `Requesty` · `LKEAP` · `HuggingFace TEI` など

### データベースサポート

| データベース | 備考 |
|----------|-------|
| **PostgreSQL** | デフォルト、pgvector 拡張付き |
| **MySQL** | 従来の RDBMS、既存の MySQL インフラを持つチーム向け |
| **SQLite** | 組み込み、Lite シングルファイルモード、設定不要 |
| **DuckDB** | カラムナ分析 DB、データセットのローカル OLAP クエリに対応 |

### データソースコネクタ（8 種類）

`Feishu` · `Confluence` · `GitLab` · `Notion` · `Yuque` · `DingTalk` · `Seafile` · `RSS` — 定期自動同期、増分更新、認証情報管理。

---

## アーキテクチャ

```
クライアント / IM チャネル  →  MindHub アプリケーション
                              ├── RAG Q&A
                              ├── エージェント推論
                              ├── Wiki 整理
                              └── オンライン編集（OnlyOffice）
                                   │
                             共有知識パイプライン
                              ├── ドキュメント解析（anydoc）
                              ├── ベクトル埋め込み
                              └── 検索
                                   │
                             ランタイムサービス
                              ├── PostgreSQL（pgvector）
                              ├── Redis
                              ├── OnlyOffice Document Server
                              └── オブジェクトストレージ（オプション）
```

各コンポーネントは交換・拡張可能です。オンプレミスまたはプライベートクラウドで動作します。

## 開発

```bash
make dev-start      # インフラストラクチャの起動
make dev-app        # バックエンドの起動（新しい端末で）
make dev-frontend   # フロントエンドの起動（新しい端末で）
```

- フロントエンドの変更は自動ホットリロード
- バックエンドの変更は 5〜10 秒で再起動
- Docker イメージの再ビルドは不要

## コントリビューション

Issue やプルリクエストを歓迎します。

1. Fork → ブランチ作成 → 変更をコミット → PR を開く
2. Go コードは `gofmt` でフォーマット
3. [Conventional Commits](https://www.conventionalcommits.org/) に従ってください

```bash
make fmt      # フォーマット
make lint     # リント
make test     # テスト
```

## 基盤となるプロジェクト

MindHub（智枢）は以下の優れたオープンソースプロジェクトの上に構築されています：

| プロジェクト | 役割 | ライセンス |
|---------|------|---------|
| [WeKnora](https://github.com/Tencent/WeKnora) | AI 知識エンジン（RAG + Agent + Wiki コア） | MIT |
| [OnlyOffice](https://github.com/ONLYOFFICE/DocumentServer) | オンラインドキュメントエディタ | AGPL-3.0 |

MindHub は WeKnora を OnlyOffice との深い統合で拡張し、AI が知識を検索するだけでなく、エディタ内で直接ドキュメントを作成・編集できるようにしました。パフォーマンス改善、デプロイの堅牢化、中国語ローカライゼーションの強化も行っています。

すべてのアップストリームコントリビューターに感謝します。

## お問い合わせ

<p align="center">
  <img src="docs/wechat/联系作者.jpg" alt="作者に連絡" width="280">
</p>

---

## ライセンス

[MIT License](./LICENSE)