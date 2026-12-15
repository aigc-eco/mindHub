# OnlyOffice Document Builder HTTP API（路径 C）

新建正规 docx 用 `SKILL.md` 路径 A（`render_gbt_docx.py`）；改稿用路径 B。本文仅路径 C。

## Base URL

```text
Docker 内:  http://onlyoffice
环境变量:   $ONLYOFFICE_INTERNAL_URL
浏览器代理: {站点}/onlyoffice
直连端口:   http://localhost:8088   # 若 compose 映射了 ONLYOFFICE_PORT
```

```text
POST {BASE}/docbuilder
POST {BASE}/docbuilder/from-file
```

## Body

### `/docbuilder`（JSON）

```json
{ "async": false, "url": "https://example.com/script.js" }
```

`url` = **Builder 脚本**地址；docx 在脚本里 `builder.OpenFile("https://...")`。

### `/docbuilder/from-file`（multipart）

- `params`: `{"async":false}`
- `file`: 脚本文件（由 `scripts/docbuilder/*.docbuilder` 填空得到）

## 替换类模板在做什么

```javascript
builder.OpenFile("https://可被onlyoffice访问/源.docx");
var doc = Api.GetDocument();
doc.SearchAndReplace({
  searchString: "旧",
  replaceString: "新",
  matchCase: true
});
builder.SaveFile("docx", "output.docx");
builder.CloseFile();
```

第 N 处命中：见 `search_replace.docbuilder`（`Search` + `ReplaceTextSmart`）。

## 响应

成功：`end: true` 且带 `urls`。  
`end: false` 时用同一 `key` 轮询。

| 码 | 常见含义 |
|----|----------|
| `-4` | 下载源文件/脚本 URL 失败 |
| `-8` | JWT 无效 |
| `-3` / `-80` | 脚本运行失败（OO 日志里常有具体 TypeError / Error） |

沙箱自检：`curl -sS "$ONLYOFFICE_INTERNAL_URL/healthcheck"`。

## 官方文档

https://api.onlyoffice.com/docs/docs-api/additional-api/document-builder-api/
