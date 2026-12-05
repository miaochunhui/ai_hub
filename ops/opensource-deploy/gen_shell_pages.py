#!/usr/bin/env python3
"""gen_shell_pages.py — deterministic minimal local site shell for AIHub pages.

The three AI pages are produced by gen_ai_pages.py. This generator writes only
the small navigational shell pages referenced by their local links:
  docs/opensource/index.html
  docs/opensource/harness/index.html
  docs/opensource/harness/dsh/index.html
  docs/opensource/harness/multilayer/index.html
  docs/opensource/model-compare.html

Usage:
  python3 -B ops/opensource-deploy/gen_shell_pages.py --check
  python3 -B ops/opensource-deploy/gen_shell_pages.py --write
"""
from __future__ import annotations
import argparse, hashlib, pathlib, sys
REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "opensource"
STYLE = ("body{margin:0;background:#f6f8f7;color:#17231c;font:16px/1.7 system-ui,-apple-system,'Segoe UI','Noto Sans CJK SC',sans-serif}"
         ".wrap{max-width:900px;margin:0 auto;padding:32px 20px}a{color:#0b6b4f}.card{background:#fff;border:1px solid #d8e2dc;"
         "border-radius:12px;padding:18px 20px;margin:14px 0}h1{font-size:1.5rem;margin:0 0 8px}")

def page(title, body):
    return ("<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{title}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n"
            "<div class=\"wrap\">\n" + body + "\n</div>\n</body>\n</html>\n")

PAGES = {
 "index.html": page("AIHub · 开源项目", (
   '<main id="ai"><h1>AI</h1>'
   '<nav aria-label="AI 板块"><a href="./aihub/index.html">AIHub 商业计划</a> · '
   '<a href="./ai/harness/index.html">harness 深度调研</a> · '
   '<a href="./ai/model/index.html">model 深度调研</a></nav>'
   '<section class="card"><h2>AIHub</h2><p>独立第三方 model×harness 评测与治理控制面商业计划与生态研究。</p></section>'
   '<section class="card"><h2>关联页面</h2><p><a href="./harness/index.html">Harness</a> · '
   '<a href="./model-compare.html">Model Compare</a></p></section></main>')),
 "harness/index.html": page("Harness · AIHub", (
   '<main><h1>Harness</h1><section class="card"><p>Harness 栏目入口（本地壳）。</p>'
   '<p><a href="../ai/harness/index.html">阅读 harness 深度调研</a> · '
   '<a href="../aihub/index.html">AIHub 商业计划</a> · <a href="./dsh/index.html">DSH</a></p></section></main>')),
 "harness/dsh/index.html": page("DSH · AIHub", (
   '<main><h1>Harness DSH</h1><section class="card"><p>DSH 页面入口（本地壳）。</p>'
   '<p><a href="../../ai/harness/index.html">harness 深度调研</a> · '
   '<a href="../../aihub/index.html">AIHub 商业计划</a></p></section></main>')),
 "harness/multilayer/index.html": page("Multilayer → AIHub", (
   '<main><h1>Multilayer 旧路径</h1><section class="card"><p>旧 Multilayer 路径已由 AIHub 取代。</p>'
   '<p><a href="../../aihub/index.html">前往 AIHub 商业计划</a></p></section></main>')),
 "model-compare.html": page("Model Compare · AIHub", (
   '<main><h1>Model Compare</h1><section class="card"><p>Model 比较页入口（本地壳）。</p>'
   '<p><a href="./ai/model/index.html">model 深度调研</a> · '
   '<a href="./aihub/index.html">AIHub 商业计划</a></p></section></main>')),
}

def build():
    return {OUT / rel: text for rel, text in PAGES.items()}

def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    pages = build()
    if a.write:
        for path, text in pages.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        print("OPENSOURCE_SHELL_GEN verdict=PASS mode=write pages=%d out_dir=%s" % (len(pages), OUT))
        return 0
    bad = []
    for path, text in pages.items():
        try:
            if path.read_text(encoding="utf-8") != text:
                bad.append(str(path.relative_to(REPO)))
        except OSError:
            bad.append(str(path.relative_to(REPO)) + ":missing")
    verdict = "PASS" if not bad else "STALE"
    print("OPENSOURCE_SHELL_GEN verdict=%s mode=check pages=%d stale=%d out_dir=%s" % (verdict, len(pages), len(bad), OUT))
    return 0 if not bad else 1

if __name__ == "__main__":
    raise SystemExit(main())
