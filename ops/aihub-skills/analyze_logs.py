#!/usr/bin/env python3
"""Mine project-delivery result JSONs and sampled stdout logs for common workflow patterns."""
import argparse, json, re, glob
from collections import Counter, defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default='/hf3fs-jd/data/tmp/aihub-harness-30m-20261223'); ap.add_argument('--tier', default='30m'); ap.add_argument('--out', default='ops/aihub-skills/analysis.json'); a = ap.parse_args()
    root = Path(a.root); tier = root / a.tier
    fail = Counter(); fail_by_arm = defaultdict(Counter); arm_stats = defaultdict(lambda: {'runs': 0, 'complete': 0, 'walls': [], 'comp': [], 'timeouts': 0})
    for rp in sorted(tier.glob('r*/*/result.json')):
        arm = rp.parent.name; d = json.loads(rp.read_text()); st = arm_stats[arm]; st['runs'] += 1; st['complete'] += int(bool(d.get('complete'))); st['walls'].append(d.get('wall_s')); st['comp'].append(d.get('completeness')); st['timeouts'] += int(bool(d.get('timed_out')))
        if arm == 'openworker': continue
        for t in d.get('task_results', []):
            if not t.get('passed'):
                fail[t['task_id']] += 1; fail_by_arm[arm][t['task_id']] += 1
    # sample r1 + r4 logs for workflow counters (streaming byte scan)
    pats = {'test_cmds': re.compile(rb'\b(?:unittest|pytest|python3? -m (?:unittest|pytest))\b', re.I), 'tracebacks': re.compile(rb'Traceback \(most recent call last\)|AssertionError|FAILED \('), 'broad_search': re.compile(rb'\b(?:rg|grep -R|grep -r|find \.|ls -R|tree )\b')}
    workflow = {}
    for arm in sorted(arm_stats):
        if arm == 'openworker': continue
        counts = Counter(); logs = 0; events = Counter(); sizes = 0
        for rep in (1, 4):
            p = tier / f'r{rep}' / arm / 'stdout.log'
            if not p.exists(): continue
            logs += 1; sizes += p.stat().st_size; data = p.read_bytes()
            for k, rg in pats.items(): counts[k] += len(rg.findall(data))
            # event types from JSON lines (bounded sample)
            for line in data.splitlines()[:20000]:
                try: o = json.loads(line)
                except Exception: continue
                events[o.get('type', '?')] += 1
        workflow[arm] = {'logs': logs, 'bytes': sizes, **counts, 'event_top': events.most_common(8)}
    out = {'root': str(root), 'tier': a.tier, 'failure_by_task': fail.most_common(), 'failure_by_arm': {k: v.most_common() for k, v in fail_by_arm.items()}, 'arm_stats': {k: {'runs': v['runs'], 'complete': v['complete'], 'mean_wall_s': round(sum(v['walls'])/len(v['walls']), 3), 'walls': v['walls'], 'mean_completeness': round(sum(v['comp'])/len(v['comp']), 4), 'timeouts': v['timeouts']} for k, v in arm_stats.items()}, 'workflow_sample_r1_r4': workflow}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n'); print(json.dumps({'failures': fail.most_common(), 'workflow': {k: {kk: vv for kk, vv in v.items() if kk in ('test_cmds','tracebacks','broad_search','logs')} for k, v in workflow.items()}}, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
