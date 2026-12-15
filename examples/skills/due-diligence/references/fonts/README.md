# 字体：两条线，缺一不可

尽调出报告涉及**两个完全不同的运行环境**。字体不能只配一边。

```text
┌─────────────────────────────┐     ┌──────────────────────────────┐
│  Agent 沙箱（跑 skill）       │     │  OnlyOffice 容器（预览/编辑）   │
│  · 必须已 install 本 skill   │     │  · 独立容器，不跑 skill 代码    │
│  · .venv + references/fonts │     │  · deploy/.../fonts-bin 挂载   │
│  · render_report_pdf/docx   │     │  · 按字体「名」显示 docx        │
└─────────────────────────────┘     └──────────────────────────────┘
         │ 写出 pdf / docx                    │ 打开同一份 docx
         └──────────── 产物文件 ───────────────┘
```

| # | 环境 | 前提 | 字体放哪 | 谁负责装 |
|---|------|------|----------|----------|
| **1** | **沙箱** | 工作区已 **install 本 skill**（否则没脚本、没 venv） | skill 内 `references/fonts/NotoSansSC-*.otf` | `skill.install` → `scripts/install_deps.py` |
| **2** | **OnlyOffice 容器** | OO 服务已 up | 宿主机 `deploy/onlyoffice/fonts-bin/` → 挂进 OO | 运维挂载 + recreate 容器（**不 rebuild 镜像**） |

- 只配 OO、没装 skill → 沙箱根本跑不了 `render_report_*`。
- 只装 skill、OO 无仿宋/楷体 → PDF 可能正常，OO 里 Word 版式会被替换字体。
- 两边字体文件**不共享目录**；沙箱 snapshot 带不上宿主 `fonts-bin`，OO 也读不到 skill 树里的 Noto。

---

## 1) 沙箱（skill 才能用）

本目录**默认不打包字体**（体积 / 授权）。安装层约定：

| 文件 | `skill.install` 时 | 作用 |
|------|-------------------|------|
| `requirements.txt` | `uv pip install` → skill `.venv` | python-docx / reportlab / PyYAML |
| `scripts/install_deps.py` | 识别 `install_dep*`，跑 `--yes --all` | 下载 Noto → **本目录** |
| 本目录 `NotoSansSC-*.otf` | 进 skill snapshot | `render_report_pdf.py` 按**路径**嵌入 |

```bash
# install 应已跑过；补救：
python scripts/install_deps.py --yes --all
python scripts/check_env.py
```

**不要**在 skill 里 `apt-get install fonts-*`：沙箱常无 root；PDF 用文件路径即可。

---

## 2) OnlyOffice 容器（预览 Word）

`render_report_docx.py` 只写入字体**名**，不内嵌字形。OO 必须自己有同名字体。

| 用途 | 首选名 | 缺省回退 |
|------|--------|----------|
| 文题 | 华文中宋 | — |
| 正文 / `1.` | 仿宋_GB2312 | 华文仿宋 |
| 「（一）」 | 楷体_GB2312 | 华文楷体 |
| 「一、」/ 表题 | 黑体 | — |
| 页脚 | 宋体 | — |

操作（挂载，勿 rebuild OO 镜像）：

```bash
# 字体丢进仓库（与 skill 的 references/fonts 不是同一目录）
cp 仿宋.ttf 楷体.ttf …  <repo>/deploy/onlyoffice/fonts-bin/

docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml \
  -f docker-compose.dev-images.yml up -d --force-recreate onlyoffice
```

细节：仓库 `deploy/onlyoffice/fonts/README.md`。

---

## 自检

```bash
# 沙箱 / 本机 skill 树
python scripts/check_env.py

# OO 容器
docker exec WeKnora-onlyoffice ls /var/www/onlyoffice/Data/custom-fonts/weknora
```
