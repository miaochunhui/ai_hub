# opensource-deploy

一句话用途：AIHub 主页面、六个一级详细子页及其全部二级子页（共 121 页，每页 ≤2 页 A4）与 harness/model 两页的确定性生成器、Markdown 内容源、发布模块与 registry 元数据契约。

用法（仓库根）：

```bash
python3 -B ops/opensource-deploy/gen_ai_pages.py --selftest
python3 -B ops/opensource-deploy/gen_ai_pages.py --check
python3 -B ops/opensource-deploy/gen_ai_pages.py --write
```

背景：生成器从 `ai-content/` 生成 `docs/opensource/` 下的 AI 主页面、AIHub 的 121 个页面（1 总览 + 6 个一级页及其 114 个子页）和 harness/model 两页，共 123 个 AI 页面；全部 AIHub 页面经 Chrome print-to-PDF 实测 ≤2 页 A4；三个 module 的 `pages.source` 与 `projects/` 元数据供外部 opensource 发布系统使用，禁止手改生成 HTML。发布到站点需在发布系统仓库执行模块发布与 index 组合，不在本仓执行。
