# OnlyOffice 中文字体（挂载，不 rebuild 镜像）

**范围**：只解决 **OnlyOffice 容器**里打开/预览 Word 的字形。  
**不是** Agent 沙箱：沙箱要先 **install 尽调 skill**，PDF/脚本字体走 skill 内 `references/fonts/`（`install_deps.py`）。两边目录不共享，须分别配置——见 `examples/skills/due-diligence/references/fonts/README.md`。

**不要**为字体去 `docker build` OnlyOffice。容器用官方镜像即可；字体放宿主机目录，重启容器生效。

## 怎么挂

`docker-compose.onlyoffice.yml` 已把宿主目录挂进容器两处：

| 宿主机 | 容器内 | 作用 |
|--------|--------|------|
| `deploy/onlyoffice/fonts-bin/` | `/var/www/onlyoffice/Data/custom-fonts/weknora` | OO 官方 custom-fonts（`allfontsgen` 必扫） |
| 同上 | `/usr/share/fonts/truetype/weknora-zh` | `--use-system=true` 补充 |

启动时 `GENERATE_FONTS=true`，会重生成 `AllFonts.js` / `font_selection.bin`。

## 操作

```bash
# 1) 简体名文泉驿（可选）
./deploy/onlyoffice/fonts/prepare-sc-fonts.sh

# 2) 公文名（docx 要的 华文仿宋/楷体/中宋、黑体、宋体、*_GB2312）
#    macOS：用本机 Songti/Heiti 改名写入 fonts-bin（字形近似，名字对齐）
./deploy/onlyoffice/fonts/prepare-gb-fonts.sh
#    或手动丢真·仿宋_GB2312.ttf / 楷体_GB2312.ttf / simhei.ttf …

# 3) 只重建 OO 容器（秒级，不编镜像）
docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml \
  -f docker-compose.dev-images.yml up -d --force-recreate onlyoffice
```

说明：`prepare-gb-fonts.sh` 产出的「华文仿宋/楷体」目前是 **宋体字形 + 公文字体名**（本机没有真仿宋/楷体文件时的 OO 预览兜底）。有正版公文字体时直接覆盖 `fonts-bin` 同名文件即可。

日志里应看到：`[weknora-oo] custom fonts mounted: N file(s)`，随后 `Generating AllFonts.js…`。

## 和尽调 skill 的关系

| 场景 | 字体在哪 |
|------|----------|
| 沙箱 `render_report_pdf.py` | skill 内 `references/fonts/`（`install_deps.py`） |
| OO 预览 / 编辑 docx | **本目录 `fonts-bin`**（本 README） |
| 本机 Word / WPS | 系统已装仿宋/楷体即可 |

docx 只写入字体**名**；OO 里没有同名字体就会替换。公文建议至少备：仿宋或华文仿宋、楷体或华文楷体、黑体、宋体/华文中宋。

## 自检

```bash
docker exec WeKnora-onlyoffice ls -la /var/www/onlyoffice/Data/custom-fonts/weknora
docker exec WeKnora-onlyoffice bash -lc \
  'grep -aE "文泉|仿宋|楷体|黑体|华文|NotoSansSC|FangSong|KaiTi" \
   /var/www/onlyoffice/documentserver/sdkjs/common/AllFonts.js | head'
```
