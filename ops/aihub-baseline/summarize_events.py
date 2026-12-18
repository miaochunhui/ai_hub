#!/usr/bin/env python3
"""Summarize a DSH headless --json NDJSON event stream."""

import collections
import json
import sys
from pathlib import Path


def main():
    path = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else path.with_suffix(".summary.json")
    events = []
    unparsed = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            unparsed += 1
    types = collections.Counter()
    tool_calls = collections.Counter()
    tool_detail = []
    usage = {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0, "cacheReadTokens": 0}
    steps = 0
    turns = set()
    turn_end_reasons = []
    session_id = None
    cwd = None
    final_text = None
    final_reason = None
    thinking_chars = 0
    text_chars = 0
    for e in events:
        t = e.get("type")
        types[t] += 1
        if t == "session":
            session_id = e.get("sessionId")
            cwd = e.get("cwd")
        elif t == "tool_call":
            tool = e.get("tool")
            tool_calls[tool] += 1
            inp = e.get("input")
            s = json.dumps(inp, ensure_ascii=False) if not isinstance(inp, str) else inp
            tool_detail.append({"tool": tool, "input_preview": s[:400]})
        elif t == "tool_result":
            res = e.get("result")
            if isinstance(res, str) and len(res) > 0 and tool_detail:
                tool_detail[-1]["result_preview"] = res[:200]
                tool_detail[-1]["status"] = e.get("status")
        elif t == "status":
            if "turn" in e:
                turns.add(e["turn"])
            if e.get("phase") == "step_end":
                steps += 1
                u = e.get("usage") or {}
                for k in usage:
                    usage[k] += int(u.get(k) or 0)
            if e.get("phase") == "turn_end":
                turn_end_reasons.append(e.get("reason"))
        elif t == "final":
            final_text = e.get("text")
            final_reason = e.get("reason")
            session_id = e.get("sessionId") or session_id
        elif t == "thinking":
            thinking_chars += len(e.get("text") or "")
        elif t == "text":
            text_chars += len(e.get("text") or "")
    summary = {
        "events_file": str(path),
        "event_count": len(events),
        "unparsed_lines": unparsed,
        "event_types": dict(types),
        "session_id": session_id,
        "cwd": cwd,
        "turns": sorted(turns),
        "steps": steps,
        "tool_calls": dict(tool_calls),
        "tool_call_count": sum(tool_calls.values()),
        "tool_calls_detail": tool_detail,
        "usage": usage,
        "thinking_chars": thinking_chars,
        "text_chars": text_chars,
        "turn_end_reasons": turn_end_reasons,
        "final_reason": final_reason,
        "final_text": final_text,
    }
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("final_text", "tool_calls_detail")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
