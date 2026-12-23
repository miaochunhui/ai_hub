#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_ai_pages.py -- deterministic renderer for the public AI pages.

Markdown + tiny front matter under ops/opensource-deploy/ai-content/ -> three
self-contained HTML pages under docs/opensource/. Raw HTML is escaped; only
https/http anchors are allowed externally; resources stay inline.  Generation is
deterministic for fixed --now (only the footer timestamp changes).
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import posixpath
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlsplit

REPO = pathlib.Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO / "ops" / "opensource-deploy" / "ai-content"
OUT_DIR_DEFAULT = REPO / "docs" / "opensource"
PAGE_CHANGELOG_PATH = REPO / "ops" / "opensource-deploy" / "aihub-page-changelog.json"
PRINT_HIDE_CHANGELOG = frozenset(("aihub/architecture/benchmarks/index.html", "aihub/architecture/part-15/index.html", "aihub/business/part-12/index.html", "aihub/competitive/control-planes/matrix-1/index.html"))
_PAGE_CHANGELOG = None


def page_changelog():
    global _PAGE_CHANGELOG
    if _PAGE_CHANGELOG is None:
        data = json.loads(PAGE_CHANGELOG_PATH.read_text(encoding="utf-8"))
        if data.get("schema") != "aihub.page-changelog.v1" or not isinstance(data.get("pages"), dict):
            raise GenError("changelog_registry_invalid", str(PAGE_CHANGELOG_PATH))
        _PAGE_CHANGELOG = data["pages"]
    return _PAGE_CHANGELOG
CST = timezone(timedelta(hours=8))
FORMAT_TS = "%Y-%m-%d %H:%M:%S +08:00"
TS_RE = re.compile(r"最后修改：\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \+08:00")
VERDICT = "OPENSOURCE_AI_GEN"
MAX_SOURCE = 2 * 1024 * 1024
BT = chr(96)
FENCE = BT * 3
CODE_SPAN_RE = re.compile(BT + r"([^" + BT + r"]+)" + BT)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*|__([^_]+)__")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
PAGES = (
    {"out": "aihub/index.html", "source": "aihub.md", "section": "aihub"},
    {"out": "aihub/positioning/index.html", "source": "aihub/positioning/index.md", "section": "aihub"},
    {"out": "aihub/technical/index.html", "source": "aihub/technical/index.md", "section": "aihub"},
    {"out": "aihub/technical/mesh-10m/index.html", "source": "aihub/technical/mesh-10m/index.md", "section": "aihub"},
    {"out": "aihub/technical/mesh-30m/index.html", "source": "aihub/technical/mesh-30m/index.md", "section": "aihub"},
    {"out": "aihub/competitive/index.html", "source": "aihub/competitive.md", "section": "aihub"},
    {"out": "aihub/competitive/skill-tests/index.html", "source": "aihub/competitive/skill-tests/index.md", "section": "aihub"},
    {"out": "aihub/standards/index.html", "source": "aihub/standards/index.md", "section": "aihub"},
    {"out": "aihub/standards/full-tests/index.html", "source": "aihub/standards/full-tests/index.md", "section": "aihub"},
    {"out": "aihub/standards/full-tests/domains/index.html", "source": "aihub/standards/full-tests/domains/index.md", "section": "aihub"},

    {"out": "aihub/results/index.html", "source": "aihub/results/index.md", "section": "aihub"},
    {"out": "aihub/evaluation/harness/index.html", "source": "aihub/evaluation/harness/index.md", "section": "aihub"},
    {"out": "aihub/evaluation/model-compare/index.html", "source": "aihub/evaluation/model-compare/index.md", "section": "aihub"},
    {"out": "aihub/evaluation/soft-skills/index.html", "source": "aihub/evaluation/soft-skills/index.md", "section": "aihub"},

    {"out": "aihub/roadmap/index.html", "source": "aihub/roadmap/index.md", "section": "aihub"},
    {"out": "aihub/data-sharing/index.html", "source": "aihub/data-sharing/index.md", "section": "aihub"},
    {"out": "aihub/strategy/index.html", "source": "aihub/strategy.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/index.html", "source": "aihub/competitive/control-planes/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/integration/index.html", "source": "aihub/competitive/control-planes/integration/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/license/index.html", "source": "aihub/competitive/control-planes/license/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/license/table/index.html", "source": "aihub/competitive/control-planes/license/table/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/matrix-1/index.html", "source": "aihub/competitive/control-planes/matrix-1/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/matrix-2/index.html", "source": "aihub/competitive/control-planes/matrix-2/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/mechanisms/index.html", "source": "aihub/competitive/control-planes/mechanisms/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/moat/index.html", "source": "aihub/competitive/control-planes/moat/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/multica/index.html", "source": "aihub/competitive/control-planes/multica/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/orca/index.html", "source": "aihub/competitive/control-planes/orca/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/paperclip/index.html", "source": "aihub/competitive/control-planes/paperclip/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/positioning/index.html", "source": "aihub/competitive/control-planes/positioning/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/t3code/index.html", "source": "aihub/competitive/control-planes/t3code/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/adjacent/index.html", "source": "aihub/competitive/landscape/adjacent/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/data/index.html", "source": "aihub/competitive/landscape/data/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/ecosystem/index.html", "source": "aihub/competitive/landscape/ecosystem/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/execution/index.html", "source": "aihub/competitive/landscape/execution/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/index.html", "source": "aihub/competitive/landscape/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/platforms/index.html", "source": "aihub/competitive/landscape/platforms/index.md", "section": "aihub"},
    {"out": "aihub/competitive/openworker/agent-teams/index.html", "source": "aihub/competitive/openworker/agent-teams/index.md", "section": "aihub"},
    {"out": "aihub/competitive/openworker/index.html", "source": "aihub/competitive/openworker/index.md", "section": "aihub"},
    {"out": "aihub/competitive/openworker/sdk-skill/index.html", "source": "aihub/competitive/openworker/sdk-skill/index.md", "section": "aihub"},
    {"out": "aihub/architecture/index.html", "source": "aihub/architecture.md", "section": "aihub"},
    {"out": "aihub/architecture/baseline/index.html", "source": "aihub/architecture/baseline/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmark/index.html", "source": "aihub/architecture/benchmark/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmarks/index.html", "source": "aihub/architecture/benchmarks/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmark-30min/index.html", "source": "aihub/architecture/benchmark-30min/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmark/sixarm/index.html", "source": "aihub/architecture/benchmark/sixarm/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmark/hard/index.html", "source": "aihub/architecture/benchmark/hard/index.md", "section": "aihub"},
    {"out": "aihub/architecture/benchmark/sixarm/crossvalidation/index.html", "source": "aihub/architecture/benchmark/sixarm/crossvalidation/index.md", "section": "aihub"},
    {"out": "aihub/business/index.html", "source": "aihub/business.md", "section": "aihub"},
    {"out": "aihub/governance/index.html", "source": "aihub/governance.md", "section": "aihub"},
    {"out": "aihub/handoff/index.html", "source": "aihub/handoff.md", "section": "aihub"},
    {"out": "aihub/architecture/part-01/index.html", "source": "aihub/architecture/part-01/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-02/index.html", "source": "aihub/architecture/part-02/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-03/index.html", "source": "aihub/architecture/part-03/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-04/index.html", "source": "aihub/architecture/part-04/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-05/index.html", "source": "aihub/architecture/part-05/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-06/index.html", "source": "aihub/architecture/part-06/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-07/index.html", "source": "aihub/architecture/part-07/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-08/index.html", "source": "aihub/architecture/part-08/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-09/index.html", "source": "aihub/architecture/part-09/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-10/index.html", "source": "aihub/architecture/part-10/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-11/index.html", "source": "aihub/architecture/part-11/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-12/index.html", "source": "aihub/architecture/part-12/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-13/index.html", "source": "aihub/architecture/part-13/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-14/index.html", "source": "aihub/architecture/part-14/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-15/index.html", "source": "aihub/architecture/part-15/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-16/index.html", "source": "aihub/architecture/part-16/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-17/index.html", "source": "aihub/architecture/part-17/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-18/index.html", "source": "aihub/architecture/part-18/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-19/index.html", "source": "aihub/architecture/part-19/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-20/index.html", "source": "aihub/architecture/part-20/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-21/index.html", "source": "aihub/architecture/part-21/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-22/index.html", "source": "aihub/architecture/part-22/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-23/index.html", "source": "aihub/architecture/part-23/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-24/index.html", "source": "aihub/architecture/part-24/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-25/index.html", "source": "aihub/architecture/part-25/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-26/index.html", "source": "aihub/architecture/part-26/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-27/index.html", "source": "aihub/architecture/part-27/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-28/index.html", "source": "aihub/architecture/part-28/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-29/index.html", "source": "aihub/architecture/part-29/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-30/index.html", "source": "aihub/architecture/part-30/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-31/index.html", "source": "aihub/architecture/part-31/index.md", "section": "aihub"},
    {"out": "aihub/architecture/part-32/index.html", "source": "aihub/architecture/part-32/index.md", "section": "aihub"},
    {"out": "aihub/business/part-01/index.html", "source": "aihub/business/part-01/index.md", "section": "aihub"},
    {"out": "aihub/business/part-02/index.html", "source": "aihub/business/part-02/index.md", "section": "aihub"},
    {"out": "aihub/business/part-03/index.html", "source": "aihub/business/part-03/index.md", "section": "aihub"},
    {"out": "aihub/business/part-04/index.html", "source": "aihub/business/part-04/index.md", "section": "aihub"},
    {"out": "aihub/business/part-05/index.html", "source": "aihub/business/part-05/index.md", "section": "aihub"},
    {"out": "aihub/business/part-06/index.html", "source": "aihub/business/part-06/index.md", "section": "aihub"},
    {"out": "aihub/business/part-07/index.html", "source": "aihub/business/part-07/index.md", "section": "aihub"},
    {"out": "aihub/business/part-08/index.html", "source": "aihub/business/part-08/index.md", "section": "aihub"},
    {"out": "aihub/business/part-09/index.html", "source": "aihub/business/part-09/index.md", "section": "aihub"},
    {"out": "aihub/business/part-10/index.html", "source": "aihub/business/part-10/index.md", "section": "aihub"},
    {"out": "aihub/business/part-11/index.html", "source": "aihub/business/part-11/index.md", "section": "aihub"},
    {"out": "aihub/business/part-12/index.html", "source": "aihub/business/part-12/index.md", "section": "aihub"},
    {"out": "aihub/business/part-13/index.html", "source": "aihub/business/part-13/index.md", "section": "aihub"},
    {"out": "aihub/business/part-14/index.html", "source": "aihub/business/part-14/index.md", "section": "aihub"},
    {"out": "aihub/business/part-15/index.html", "source": "aihub/business/part-15/index.md", "section": "aihub"},
    {"out": "aihub/business/part-16/index.html", "source": "aihub/business/part-16/index.md", "section": "aihub"},
    {"out": "aihub/business/part-17/index.html", "source": "aihub/business/part-17/index.md", "section": "aihub"},
    {"out": "aihub/business/part-18/index.html", "source": "aihub/business/part-18/index.md", "section": "aihub"},
    {"out": "aihub/business/part-19/index.html", "source": "aihub/business/part-19/index.md", "section": "aihub"},
    {"out": "aihub/competitive/control-planes/matrix-2/part-2/index.html", "source": "aihub/competitive/control-planes/matrix-2/part-2/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/adjacent/part-2/index.html", "source": "aihub/competitive/landscape/adjacent/part-2/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/data/part-2/index.html", "source": "aihub/competitive/landscape/data/part-2/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/ecosystem/part-2/index.html", "source": "aihub/competitive/landscape/ecosystem/part-2/index.md", "section": "aihub"},
    {"out": "aihub/competitive/landscape/platforms/part-2/index.html", "source": "aihub/competitive/landscape/platforms/part-2/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-01/index.html", "source": "aihub/governance/part-01/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-02/index.html", "source": "aihub/governance/part-02/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-03/index.html", "source": "aihub/governance/part-03/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-04/index.html", "source": "aihub/governance/part-04/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-05/index.html", "source": "aihub/governance/part-05/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-06/index.html", "source": "aihub/governance/part-06/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-07/index.html", "source": "aihub/governance/part-07/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-08/index.html", "source": "aihub/governance/part-08/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-09/index.html", "source": "aihub/governance/part-09/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-10/index.html", "source": "aihub/governance/part-10/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-11/index.html", "source": "aihub/governance/part-11/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-12/index.html", "source": "aihub/governance/part-12/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-13/index.html", "source": "aihub/governance/part-13/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-14/index.html", "source": "aihub/governance/part-14/index.md", "section": "aihub"},
    {"out": "aihub/governance/part-15/index.html", "source": "aihub/governance/part-15/index.md", "section": "aihub"},
    {"out": "aihub/handoff/part-01/index.html", "source": "aihub/handoff/part-01/index.md", "section": "aihub"},
    {"out": "aihub/handoff/part-02/index.html", "source": "aihub/handoff/part-02/index.md", "section": "aihub"},
    {"out": "aihub/handoff/part-03/index.html", "source": "aihub/handoff/part-03/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-01/index.html", "source": "aihub/strategy/part-01/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-02/index.html", "source": "aihub/strategy/part-02/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-03/index.html", "source": "aihub/strategy/part-03/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-04/index.html", "source": "aihub/strategy/part-04/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-05/index.html", "source": "aihub/strategy/part-05/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-06/index.html", "source": "aihub/strategy/part-06/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-07/index.html", "source": "aihub/strategy/part-07/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-08/index.html", "source": "aihub/strategy/part-08/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-09/index.html", "source": "aihub/strategy/part-09/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-10/index.html", "source": "aihub/strategy/part-10/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-11/index.html", "source": "aihub/strategy/part-11/index.md", "section": "aihub"},
    {"out": "aihub/strategy/part-12/index.html", "source": "aihub/strategy/part-12/index.md", "section": "aihub"},
    {"out": "ai/harness/index.html", "source": "harness.md", "section": "harness"},
    {"out": "ai/model/index.html", "source": "model.md", "section": "model"},
)
PEERS = (("AIHub", "aihub/index.html", "aihub"), ("harness", "ai/harness/index.html", "harness"), ("model", "ai/model/index.html", "model"))

CSS = """\
:root{--bg:#f6f7f9;--card:#fff;--ink:#1f2430;--ink2:#5b6472;--line:#dfe3e9;--accent:#1d4ed8;--code:#f2f4f7;--soft:#eef3ff}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:clamp(16px,3vw,32px)}
nav.topnav{max-width:1080px;margin:0 auto;padding:clamp(16px,3vw,28px) clamp(16px,3vw,32px) 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.9rem}
nav.topnav a{color:var(--accent);text-decoration:none;font-weight:700}
nav.topnav .sep{color:var(--ink2)}
nav.topnav span[aria-current]{color:var(--ink)}
header.page,article.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:clamp(16px,2.5vw,26px);margin:0 0 18px}
header.page h1{margin:0 0 8px;font-size:clamp(1.5rem,3.2vw,2.05rem);line-height:1.25}
.kicker{margin:0 0 8px;color:var(--ink2);font-size:.85rem;font-weight:700;letter-spacing:.02em}
.sub{color:var(--ink2);margin:0;max-width:84ch}
.ai-links{margin:14px 0 0;padding-top:12px;border-top:1px dashed var(--line);font-size:.9rem}
.ai-links a{font-weight:700;text-decoration:none;margin-right:12px}
.ai-links .current{font-weight:800;color:var(--ink)}
h2{margin:1.5em 0 .5em;font-size:1.28rem;line-height:1.3;scroll-margin-top:12px}
h3{margin:1.15em 0 .4em;font-size:1.08rem;scroll-margin-top:12px}
h4{margin:1em 0 .35em;font-size:1rem}
p,li{line-height:1.72;overflow-wrap:anywhere;word-break:normal}
p{margin:.65em 0}
ul,ol{margin:.45em 0;padding-left:1.4em}
li{margin:.28em 0}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code{background:var(--code);border-radius:4px;padding:1px 5px;word-break:break-word;font-size:.9em}
pre{margin:.7em 0;padding:12px 14px;background:var(--code);border:1px solid var(--line);border-radius:8px;overflow-x:hidden;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.82rem;line-height:1.55}
pre code{background:transparent;padding:0}
blockquote{margin:.8em 0;padding:.6em 1em;border-left:4px solid var(--accent);background:var(--soft);border-radius:0 8px 8px 0}
blockquote p{margin:.3em 0}
.table-wrap{overflow-x:auto;margin:.8em 0;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:.86rem;min-width:680px}
th,td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:var(--code);font-weight:700;white-space:normal}
tr:last-child td{border-bottom:0}
td:last-child,th:last-child{border-right:0}
td,th{overflow-wrap:anywhere}
.toc{margin:14px 0 0;color:var(--ink2);font-size:.9rem}
.toc summary{cursor:pointer;font-weight:700;color:var(--ink2)}
.toc ol{margin:.5em 0 0;columns:2;column-gap:28px}
@media(max-width:720px){.toc ol{columns:1}}
details.fold{margin:1em 0;border:1px solid var(--line);border-radius:8px;padding:.45em .8em;background:var(--card)}
details.fold summary{cursor:pointer;font-weight:700;color:var(--ink)}
details.fold[open] summary{margin-bottom:.35em}
details.fold .fold-body{font-size:.95em}
footer.doc-updated{max-width:1080px;margin:0 auto;padding:14px clamp(16px,3vw,32px) 36px;border-top:1px solid var(--line);color:var(--ink2);font-size:.85rem}
footer.doc-updated p{margin:0}
.page-changelog{max-width:1080px;margin:0 auto;padding:10px clamp(16px,3vw,32px) 30px;border-top:1px solid var(--line);color:var(--ink2);font-size:.78rem}
.page-changelog h2{font-size:.95rem;margin:.2em 0 .4em;color:var(--ink2)}
.page-changelog-table{min-width:0;font-size:.74rem}
.page-changelog-table td,.page-changelog-table th{padding:3px 6px}
.page-changelog .pv-note{font-size:.7rem;margin:.35em 0 0}
"""

AIHUB_PRINT_CSS = """
@media print{
@page{size:A4;margin:14mm}
body{background:#fff;font-size:10.5pt;line-height:1.5}
.wrap{max-width:none;padding:0}
nav.topnav,.toc,.ai-links,footer.doc-updated{display:none}
header.page,article.card{border:0;border-radius:0;padding:0;margin:0 0 8mm}
header.page h1{font-size:18pt}
.kicker{font-size:8pt}
h2{font-size:13pt;margin:1em 0 .35em;break-after:avoid}
h3{font-size:11.5pt;margin:.85em 0 .3em;break-after:avoid}
p,li{line-height:1.5}
pre,table,.table-wrap,blockquote{break-inside:avoid}
.page-changelog{display:block;padding:.4mm 0 0;margin:0;font-size:5.6pt;line-height:1.1;border-top:1px solid #ddd;break-inside:auto}
.page-changelog h2{display:inline;font-size:6.2pt;margin:0 .5em 0 0;line-height:1.1}
.page-changelog-table{display:inline-table;width:auto;font-size:5.6pt;min-width:0;line-height:1.1}
.page-changelog-table thead{display:none}
.page-changelog-table td,.page-changelog-table th{padding:0 2px;border:0}
.page-changelog tbody tr:nth-child(n+2){display:none}
.page-changelog .pv-note{display:none}
.page-changelog.no-print{display:none}
}
"""


class GenError(RuntimeError):
    def __init__(self, reason, detail=""):
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail


def now_display(fixed=None):
    return fixed or datetime.now(CST).strftime(FORMAT_TS)


def normalize_ts(text):
    return TS_RE.sub("最后修改：<TIMESTAMP>", text)


def esc(text):
    return html.escape(str(text), quote=True)


def parse_front_matter(text, label):
    if CONTROL_RE.search(text):
        raise GenError("source_control_char", label)
    m = FM_RE.match(text.lstrip("\ufeff"))
    if not m:
        raise GenError("front_matter_missing", label)
    meta = {}
    for raw in m.group(1).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise GenError("front_matter_line", label)
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key not in ("title", "lead", "description", "asof") or key in meta:
            raise GenError("front_matter_key", label + ":" + key)
        meta[key] = value
    for needed in ("title", "lead"):
        if not meta.get(needed):
            raise GenError("front_matter_required", label + ":" + needed)
    if len(meta["title"]) > 120 or len(meta["lead"]) > 500:
        raise GenError("front_matter_too_long", label)
    if meta.get("description") and len(meta["description"]) > 300:
        raise GenError("front_matter_too_long", label + ":description")
    if meta.get("asof") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["asof"]):
        raise GenError("front_matter_asof", label)
    return meta, m.group(2)


def check_url(url):
    if not isinstance(url, str) or not url or len(url) > 2000:
        raise GenError("link_invalid", str(url)[:100])
    if CONTROL_RE.search(url) or any(ch.isspace() for ch in url) or "\\" in url:
        raise GenError("link_invalid_chars", url[:100])
    parsed = urlsplit(url)
    if parsed.scheme:
        if parsed.scheme.lower() != "https":
            raise GenError("link_rejected_scheme", url[:100])
        if not parsed.netloc or parsed.username or parsed.password:
            raise GenError("link_invalid_authority", url[:100])
        host = (parsed.hostname or "").lower()
        if not host:
            raise GenError("link_invalid_host", url[:100])
        decoded = parsed.path
        for _ in range(4):
            nxt = unquote(decoded)
            if nxt == decoded:
                break
            decoded = nxt
        decoded = decoded.replace(chr(92), "/")
        norm = posixpath.normpath("/" + decoded.lstrip("/"))
        if host == "docs.ai4everyone.top" and not norm.lower().startswith("/projects/opensource/"):
            raise GenError("link_private", url[:100])
        return url
    if url.startswith(("//", "/")):
        raise GenError("link_absolute", url[:100])
    if "%" in url:
        raise GenError("link_percent_encoding", url[:100])
    if url.startswith("#"):
        return url
    if "?" in url:
        raise GenError("link_query_not_allowed", url[:100])
    return url


TOKEN_RE = re.compile("\x02(\d+)\x03")


def inline(text, stash=None):
    tokens = stash if stash is not None else []
    def token(fragment):
        tokens.append(fragment)
        return "\x02" + str(len(tokens) - 1) + "\x03"

    def plain(value):
        value = esc(value)
        value = BOLD_RE.sub(lambda m: "<strong>" + (m.group(1) or m.group(2)) + "</strong>", value)
        return value

    def fmt(value):
        out = []
        pos = 0
        for tm in TOKEN_RE.finditer(value):
            out.append(plain(value[pos:tm.start()]))
            out.append(tm.group(0))
            pos = tm.end()
        out.append(plain(value[pos:]))
        return "".join(out)

    s = CODE_SPAN_RE.sub(lambda m: token("<code>" + esc(m.group(1)) + "</code>"), text)

    def link_keep(m):
        href = check_url(m.group(2))
        ext = ' target="_blank" rel="noopener noreferrer"' if urlsplit(href).scheme.lower() == "https" else ""
        label_html = fmt(m.group(1))
        return token('<a href="' + esc(href) + '"' + ext + ">" + label_html + "</a>")

    s = LINK_RE.sub(link_keep, s)
    s = fmt(s)
    for _ in range(16):
        def repl(m):
            idx = int(m.group(1))
            if idx >= len(tokens):
                return m.group(0)
            return tokens[idx]
        nxt = TOKEN_RE.sub(repl, s)
        if nxt == s:
            break
        s = nxt
    return s


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def render_markdown(md, label):
    lines = md.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    out = []
    headings = []
    hno = 0
    i = 0
    para = []
    stack = []

    def flush():
        nonlocal para
        if para:
            text = " ".join(p.strip() for p in para if p.strip())
            if text:
                out.append("<p>" + inline(text) + "</p>")
            para = []

    def close_lists():
        nonlocal stack
        while stack:
            out.append("</li></" + stack.pop()[1] + ">")

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        m = re.match(r"^:::\s*details\s+(.+?)\s*$", line)
        if m:
            flush(); close_lists()
            title = m.group(1).strip()
            j = i + 1
            buf = []
            while j < len(lines) and lines[j].strip() != ":::":
                buf.append(lines[j]); j += 1
            if j >= len(lines):
                raise GenError("details_unclosed", label)
            inner, _ = render_markdown("\n".join(buf), label + ":details")
            out.append('<details class="fold"><summary>' + inline(title) + '</summary><div class="fold-body">' + inner + '</div></details>')
            i = j + 1; continue
        if s.startswith(FENCE):
            flush(); close_lists()
            lang = s[len(FENCE):].strip()
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].strip().startswith(FENCE):
                buf.append(lines[j]); j += 1
            if j >= len(lines):
                raise GenError("fence_unclosed", label)
            cls = (' class="language-' + esc(lang) + '"') if lang else ""
            out.append("<pre><code" + cls + ">" + esc("\n".join(buf)) + "</code></pre>")
            i = j + 1; continue
        if not s:
            flush(); close_lists(); i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.+?)\s*$", line)
        if m:
            flush(); close_lists()
            level = len(m.group(1)); title = m.group(2).strip()
            if level > 1:
                hno += 1; hid = "sec-" + str(hno)
                headings.append((hid, title, level))
                out.append("<h" + str(level) + ' id="' + hid + '">' + inline(title) + "</h" + str(level) + ">")
            i += 1; continue
        if re.match(r"^\s*([-*_])(\s*\1){2,}\s*$", line):
            flush(); close_lists(); out.append("<hr>"); i += 1; continue
        if s.startswith("|") and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]):
            flush(); close_lists()
            header = split_row(line); cols = len(header); rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                cells = split_row(lines[j])
                if len(cells) < cols: cells += [""] * (cols - len(cells))
                if len(cells) > cols: raise GenError("table_columns", label + ":" + str(j + 1))
                rows.append(cells); j += 1
            th = "".join("<th scope=\"col\">" + inline(c) + "</th>" for c in header)
            tb = "".join("<tr>" + "".join("<td>" + inline(c) + "</td>" for c in row) + "</tr>" for row in rows)
            out.append('<div class="table-wrap"><table><thead><tr>' + th + "</tr></thead><tbody>" + tb + "</tbody></table></div>")
            i = j; continue
        if s.startswith(">"):
            flush(); close_lists()
            parts = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                val = lines[i].strip()[1:].strip()
                if val: parts.append(val)
                i += 1
            out.append("<blockquote>" + "".join("<p>" + inline(p) + "</p>" for p in parts) + "</blockquote>")
            continue
        lm = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.+)$", line)
        if lm:
            flush()
            indent = len(lm.group(1).replace("\t", "    "))
            kind = "ol" if lm.group(2).endswith(".") else "ul"
            content = lm.group(3).strip()
            while stack and (indent < stack[-1][0] or (indent == stack[-1][0] and kind != stack[-1][1])):
                out.append("</li></" + stack.pop()[1] + ">")
            if not stack or indent > stack[-1][0]:
                out.append("<" + kind + ">")
                stack.append((indent, kind))
            else:
                out.append("</li>")
            out.append("<li>" + inline(content))
            i += 1; continue
        if stack:
            if line[:1] in (" ", "\t"):
                out.append(" " + inline(s)); i += 1; continue
            close_lists()
        para.append(line); i += 1
    flush(); close_lists()
    return "\n".join(out), headings


def rel_href(from_page, target):
    base = posixpath.dirname(from_page) or "."
    rel = posixpath.relpath(target, start=base)
    return rel if rel.startswith("../") else "./" + rel


def _local_components(outrel, path):
    parts = [x for x in posixpath.dirname(outrel).split("/") if x]
    for comp in path.split("/"):
        if comp in ("", "."):
            continue
        if comp == "..":
            if not parts:
                raise GenError("local_path_escape", outrel + ":" + path)
            parts.pop()
        else:
            parts.append(comp)
    return parts


def audit_html(outrel, rendered):
    if re.search(r"PAGE_VERSION_|page-version-css", rendered):
        raise GenError("upstream_version_marker", outrel)
    if re.search(r"<(script|iframe|object|embed|link|img)\b", rendered, re.I):
        raise GenError("forbidden_tag", outrel)
    for attr, url in re.findall(r'''\b(href|src)\s*=\s*"([^"]*)"''', rendered, re.I):
        if not url:
            continue
        if attr.lower() == "src":
            raise GenError("external_resource", outrel)
        if url.startswith(("#",)):
            continue
        if urlsplit(url).scheme or url.startswith("//"):
            check_url(url)
            continue
        check_url(url)
        path = url.split("#", 1)[0]
        if not path:
            continue
        parts = _local_components(outrel, path)
        if not "/".join(parts).endswith((".html", ".htm", ".png")):
            raise GenError("local_target_type", outrel + ":" + url)


def validate_page_links(rendered, out_dir):
    rendered_text = {str(k): v for k, v in rendered.items()}
    ids_cache = {}
    def ids_for(path, text=None):
        if path in ids_cache:
            return ids_cache[path]
        if text is None:
            try:
                text = pathlib.Path(path).read_text(encoding="utf-8")
            except OSError:
                raise GenError("local_target_missing", path)
        ids = set(re.findall(r'''\bid=["']([^"']+)["']''', text))
        ids.update(re.findall(r'''\bname=["']([^"']+)["']''', text))
        ids_cache[path] = ids
        return ids
    for key, text in rendered_text.items():
        outrel = str(pathlib.Path(key).relative_to(out_dir))
        for attr, url in re.findall(r'''\b(href|src)\s*=\s*"([^"]*)"''', text, re.I):
            url = html.unescape(url)
            if not url or url.startswith("#"):
                if url.startswith("#") and len(url) > 1 and url[1:] not in ids_for(key, text):
                    raise GenError("local_anchor_missing", outrel + ":" + url)
                continue
            if urlsplit(url).scheme or url.startswith("//"):
                continue
            path, _, frag = url.partition("#")
            parts = _local_components(outrel, path)
            target = out_dir / pathlib.Path(*parts)
            target_key = str(target)
            if target_key in rendered_text:
                available = True
                target_text = rendered_text[target_key]
            else:
                available = target.is_file()
                target_text = None
            if not available:
                raise GenError("local_target_missing", outrel + ":" + url)
            if frag and frag not in ids_for(target_key if target_text is not None else str(target), target_text):
                raise GenError("local_anchor_missing", outrel + ":" + url)


def render_page(page, ts, content_dir=None):
    cdir = content_dir or CONTENT_DIR
    src = cdir / page["source"]
    try:
        raw = src.read_text(encoding="utf-8")
    except OSError as exc:
        raise GenError("source_unreadable", str(src) + ":" + str(exc))
    if len(raw.encode("utf-8")) > MAX_SOURCE:
        raise GenError("source_too_large", page["source"])
    meta, md = parse_front_matter(raw, page["source"])
    body, headings = render_markdown(md, page["source"])
    outrel = page["out"]
    changelog_html = ""
    footer_version = ""
    if page["section"] == "aihub":
        entries = page_changelog().get(outrel)
        if not entries:
            raise GenError("changelog_missing", outrel)
        def ver_html(e):
            sha = str(e.get("commit") or "")
            if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
                raise GenError("changelog_commit_missing", outrel + ":" + str(e.get("version")))
            href = "https://gitlab.ai4everyone.top/mch/ai_hub/-/commit/" + sha
            return '<a href="' + esc(href) + '" target="_blank" rel="noopener noreferrer" title="在 GitLab 查看该版本提交">' + esc(e.get("version", "")) + '</a>'
        rows = "".join(
            '<tr><td>' + ver_html(e) + '</td><td>' + esc(e.get("date", "")) + '</td><td>' + esc(e.get("reason", "")) + '</td></tr>'
            for e in reversed(entries)
        )
        changelog_html = (
            '<section class="page-changelog' + (' no-print' if outrel in PRINT_HIDE_CHANGELOG else '') + '" id="page-changelog">\n'
            '<h2>本页变更记录</h2>\n'
            '<table class="page-changelog-table"><thead><tr><th>版本</th><th>日期</th><th>变更原因</th></tr></thead><tbody>'
            + rows + '</tbody></table>\n'
            '<p class="pv-note">版本号只增不减；每个版本号链接到对应 GitLab 提交；每次修改正文须同步更新本表与页脚版本。</p>\n'
            '</section>'
        )
        latest = entries[-1]
        footer_version = '<p>本页版本：<strong>' + esc(latest.get("version", "")) + '</strong>（' + esc(latest.get("date", "")) + '，<a href="#page-changelog">变更记录</a>）</p>'
    root = rel_href(outrel, "index.html")
    crumbs = [("开源项目", root), ("AI", root + "#ai"), (meta["title"], None)]
    crumb_html = '<span class="sep">/</span>'.join(
        ('<a href="' + esc(t) + '">' + esc(l) + "</a>") if t else ('<span aria-current="page">' + esc(l) + "</span>")
        for l, t in crumbs)
    peers = []
    for label, target, key in PEERS:
        if key == page["section"]:
            peers.append('<span class="current">' + esc(label) + "</span>")
        else:
            peers.append('<a href="' + esc(rel_href(outrel, target)) + '">' + esc(label) + "</a>")
    toc_items = "".join('<li><a href="#' + esc(h) + '">' + esc(t) + "</a></li>" for h, t, lv in headings if lv == 2)
    toc = ('<details class="toc" open><summary>本页目录</summary><ol>' + toc_items + "</ol></details>") if toc_items else ""
    asof = meta.get("asof")
    kicker = "开源项目 · AI 板块" + ((" · 数据/调研截至 " + esc(asof)) if asof else "")
    desc = meta.get("description") or meta["lead"]
    page_css = CSS + (AIHUB_PRINT_CSS if page["section"] == "aihub" else "")
    page_html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s · 开源项目</title>
<meta name="description" content="%s">
<style>
%s</style>
</head>
<body>
<nav class="topnav" aria-label="栏目路径">
%s
</nav>
<main class="wrap">
<header class="page">
<p class="kicker">%s</p>
<h1>%s</h1>
<p class="sub">%s</p>
<p class="ai-links">AI 板块：%s</p>
%s
</header>
<article class="card">
%s
</article>
</main>
<footer class="doc-updated">
  <p>最后修改：%s</p>
  %s
</footer>
%s
</body>
</html>
""" % (esc(meta["title"]), esc(desc), page_css, crumb_html, kicker, esc(meta["title"]), esc(meta["lead"]), " · ".join(peers), toc, body, esc(ts), footer_version, changelog_html)
    audit_html(outrel, page_html)
    return page_html


AI_PAGE_SET = frozenset((
    "aihub/index.html", "aihub/positioning/index.html", "aihub/technical/index.html", "aihub/technical/mesh-10m/index.html", "aihub/technical/mesh-30m/index.html", "aihub/competitive/index.html", "aihub/competitive/skill-tests/index.html", "aihub/standards/index.html", "aihub/standards/full-tests/index.html", "aihub/results/index.html", "aihub/roadmap/index.html", "aihub/data-sharing/index.html", "aihub/strategy/index.html", "aihub/architecture/index.html",
    "aihub/competitive/control-planes/index.html",
    "aihub/competitive/control-planes/integration/index.html",
    "aihub/competitive/control-planes/license/index.html",
    "aihub/competitive/control-planes/license/table/index.html",
    "aihub/competitive/control-planes/matrix-1/index.html",
    "aihub/competitive/control-planes/matrix-2/index.html",
    "aihub/competitive/control-planes/mechanisms/index.html",
    "aihub/competitive/control-planes/moat/index.html",
    "aihub/competitive/control-planes/multica/index.html",
    "aihub/competitive/control-planes/orca/index.html",
    "aihub/competitive/control-planes/paperclip/index.html",
    "aihub/competitive/control-planes/positioning/index.html",
    "aihub/competitive/control-planes/t3code/index.html",
    "aihub/competitive/landscape/adjacent/index.html",
    "aihub/competitive/landscape/data/index.html",
    "aihub/competitive/landscape/ecosystem/index.html",
    "aihub/competitive/landscape/execution/index.html",
    "aihub/competitive/landscape/index.html",
    "aihub/competitive/landscape/platforms/index.html",
    "aihub/competitive/openworker/agent-teams/index.html",
    "aihub/competitive/openworker/index.html",
    "aihub/competitive/openworker/sdk-skill/index.html",
    "aihub/business/index.html", "aihub/governance/index.html", "aihub/handoff/index.html",
    "aihub/architecture/part-01/index.html",
    "aihub/architecture/part-02/index.html",
    "aihub/architecture/part-03/index.html",
    "aihub/architecture/part-04/index.html",
    "aihub/architecture/part-05/index.html",
    "aihub/architecture/part-06/index.html",
    "aihub/architecture/part-07/index.html",
    "aihub/architecture/part-08/index.html",
    "aihub/architecture/part-09/index.html",
    "aihub/architecture/part-10/index.html",
    "aihub/architecture/part-11/index.html",
    "aihub/architecture/part-12/index.html",
    "aihub/architecture/part-13/index.html",
    "aihub/architecture/part-14/index.html",
    "aihub/architecture/part-15/index.html",
    "aihub/architecture/part-16/index.html",
    "aihub/architecture/part-17/index.html",
    "aihub/architecture/part-18/index.html",
    "aihub/architecture/part-19/index.html",
    "aihub/architecture/part-20/index.html",
    "aihub/architecture/part-21/index.html",
    "aihub/architecture/part-22/index.html",
    "aihub/architecture/part-23/index.html",
    "aihub/architecture/part-24/index.html",
    "aihub/architecture/part-25/index.html",
    "aihub/architecture/part-26/index.html",
    "aihub/architecture/part-27/index.html",
    "aihub/architecture/part-28/index.html",
    "aihub/architecture/part-29/index.html",
    "aihub/architecture/part-30/index.html",
    "aihub/architecture/part-31/index.html",
    "aihub/architecture/part-32/index.html",
    "aihub/business/part-01/index.html",
    "aihub/business/part-02/index.html",
    "aihub/business/part-03/index.html",
    "aihub/business/part-04/index.html",
    "aihub/business/part-05/index.html",
    "aihub/business/part-06/index.html",
    "aihub/business/part-07/index.html",
    "aihub/business/part-08/index.html",
    "aihub/business/part-09/index.html",
    "aihub/business/part-10/index.html",
    "aihub/business/part-11/index.html",
    "aihub/business/part-12/index.html",
    "aihub/business/part-13/index.html",
    "aihub/business/part-14/index.html",
    "aihub/business/part-15/index.html",
    "aihub/business/part-16/index.html",
    "aihub/business/part-17/index.html",
    "aihub/business/part-18/index.html",
    "aihub/business/part-19/index.html",
    "aihub/competitive/control-planes/matrix-2/part-2/index.html",
    "aihub/competitive/landscape/adjacent/part-2/index.html",
    "aihub/competitive/landscape/data/part-2/index.html",
    "aihub/competitive/landscape/ecosystem/part-2/index.html",
    "aihub/competitive/landscape/platforms/part-2/index.html",
    "aihub/governance/part-01/index.html",
    "aihub/governance/part-02/index.html",
    "aihub/governance/part-03/index.html",
    "aihub/governance/part-04/index.html",
    "aihub/governance/part-05/index.html",
    "aihub/governance/part-06/index.html",
    "aihub/governance/part-07/index.html",
    "aihub/governance/part-08/index.html",
    "aihub/governance/part-09/index.html",
    "aihub/governance/part-10/index.html",
    "aihub/governance/part-11/index.html",
    "aihub/governance/part-12/index.html",
    "aihub/governance/part-13/index.html",
    "aihub/governance/part-14/index.html",
    "aihub/governance/part-15/index.html",
    "aihub/handoff/part-01/index.html",
    "aihub/handoff/part-02/index.html",
    "aihub/handoff/part-03/index.html",
    "aihub/strategy/part-01/index.html",
    "aihub/strategy/part-02/index.html",
    "aihub/strategy/part-03/index.html",
    "aihub/strategy/part-04/index.html",
    "aihub/strategy/part-05/index.html",
    "aihub/strategy/part-06/index.html",
    "aihub/strategy/part-07/index.html",
    "aihub/strategy/part-08/index.html",
    "aihub/strategy/part-09/index.html",
    "aihub/strategy/part-10/index.html",
    "aihub/strategy/part-11/index.html",
    "aihub/strategy/part-12/index.html",
    "aihub/architecture/baseline/index.html",
    "aihub/architecture/benchmarks/index.html",
    "aihub/architecture/benchmark-30min/index.html",
    "aihub/architecture/benchmark/index.html",
    "aihub/architecture/benchmark/sixarm/index.html",
    "aihub/architecture/benchmark/sixarm/crossvalidation/index.html",
    "aihub/architecture/benchmark/hard/index.html",
    "ai/harness/index.html", "ai/model/index.html",
    "aihub/evaluation/harness/index.html", "aihub/evaluation/model-compare/index.html", "aihub/standards/full-tests/domains/index.html",
    "aihub/evaluation/soft-skills/index.html",
))


def render_all(ts, out_dir, content_dir=None, strict_links=True):
    if frozenset(p["out"] for p in PAGES) != AI_PAGE_SET:
        raise GenError("page_set_changed", "AI page literal set drift")
    rendered = {out_dir / p["out"]: render_page(p, ts, content_dir) for p in PAGES}
    if strict_links:
        validate_page_links(rendered, out_dir)
    return rendered


def run(mode, now, out_dir):
    ts = now_display(now)
    try:
        rendered = render_all(ts, out_dir)
        if mode == "check":
            stale = []
            for path, text in rendered.items():
                try:
                    old = path.read_text(encoding="utf-8")
                except OSError:
                    stale.append(str(path)); continue
                if normalize_ts(old) != normalize_ts(text):
                    stale.append(str(path))
            print("%s verdict=%s mode=check pages=%d stale=%d out_dir=%s" % (VERDICT, "PASS" if not stale else "STALE", len(rendered), len(stale), out_dir))
            return 0 if not stale else 1
        targets = [(out_dir / p["out"], rendered[out_dir / p["out"]]) for p in PAGES]
        for path, text in targets:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        print("%s verdict=PASS mode=write pages=%d out_dir=%s" % (VERDICT, len(rendered), out_dir))
        return 0
    except GenError as exc:
        print("%s verdict=FAIL reason=%s detail=%s" % (VERDICT, exc.reason, str(exc.detail)[:180]))
        return 1
    except OSError as exc:
        print("%s verdict=FAIL reason=io detail=%s" % (VERDICT, str(exc)[:180]))
        return 1


def selftest():
    checks = []
    def ck(n, v):
        checks.append((n, bool(v)))
    good = """---
title: Test
lead: Lead
asof: 2026-12-04
---
## H2 title
Text with **bold** and `code` and [ok](https://example.com/x).
- a
- b
  - c
| A | B |
| --- | --- |
| x | y |
""".replace("`", BT)
    meta, body = parse_front_matter(good, "good")
    ck("fm", meta["title"] == "Test")
    rendered, heads = render_markdown(body, "good")
    ck("bold_code", "<strong>bold</strong>" in rendered and "<code>code</code>" in rendered)
    ck("table", "<table>" in rendered)
    ck("nested", rendered.count("<ul>") >= 2)
    ck("link", 'href="https://example.com/x"' in rendered)
    ck("heads", bool(heads))
    def raises(fn):
        try:
            fn(); return False
        except GenError:
            return True
    ck("http_reject", raises(lambda: check_url("http://x")))
    ck("js_reject", raises(lambda: check_url("javascript:alert(1)")))
    ck("private_reject", raises(lambda: check_url("https://docs.ai4everyone.top/projects/private/x.html")))
    rawhtml, _ = render_markdown("## x\n<script>alert(1)</script>\n", "raw")
    ck("escaped", "<script>" not in rawhtml)
    ck("ts", normalize_ts("最后修改：" + now_display("2026-01-01 00:00:00 +08:00")) == "最后修改：<TIMESTAMP>")
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        cdir = root / "content"; cdir.mkdir()
        for p in PAGES:
            srcp = cdir / p["source"]
            srcp.parent.mkdir(parents=True, exist_ok=True)
            srcp.write_text(good, encoding="utf-8")
        out = root / "out"
        rendered = render_all(now_display("2026-12-04 00:00:00 +08:00"), out, cdir, strict_links=False)
        ck("page_set", len(rendered) == len(PAGES))
        for p, t in rendered.items():
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding="utf-8")
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text('<!doctype html><html><body><main id="ai"></main></body></html>', encoding="utf-8")
        old = CONTENT_DIR
        try:
            import __main__ as _m
            _m.CONTENT_DIR = cdir
            rc = run("check", "2026-12-04 00:00:00 +08:00", out)
            ck("fresh", rc == 0)
        finally:
            pass
        ck("audit_escape", raises(lambda: audit_html("ai/x.html", '<a href="../../../../x.html">x</a>')))
        ck("no_script", all("<script" not in t for t in rendered.values()))
    failed = [n for n, ok in checks if not ok]
    print("%s_SELFTEST verdict=%s checks=%d failed=%d bad=%s" % (VERDICT, "PASS" if not failed else "FAIL", len(checks), len(failed), failed))
    return 0 if not failed else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="generate public AI pages from Markdown")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--selftest", action="store_true")
    ap.add_argument("--now")
    ap.add_argument("--out-dir")
    ap.add_argument("--content-dir")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.content_dir:
        global CONTENT_DIR
        CONTENT_DIR = pathlib.Path(args.content_dir).resolve()
    out = pathlib.Path(args.out_dir).resolve() if args.out_dir else OUT_DIR_DEFAULT
    return run("write" if args.write else "check", args.now, out)


if __name__ == "__main__":
    raise SystemExit(main())
