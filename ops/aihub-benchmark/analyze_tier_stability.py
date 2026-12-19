#!/usr/bin/env python3
"""Analyze multi-tier k=3 stability study for seven harnesses."""
import json, math, statistics, sys
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1')
RUNS = {
    '3m': ['fair-7harness-3m-20261219', 'fair-7harness-3m-r2-20261219', 'fair-7harness-3m-r3-20261219'],
    '10m': ['fair-7harness-10m-r1-20261219', 'fair-7harness-10m-r2-20261219', 'fair-7harness-10m-r3-20261219'],
    '30m': ['fair-7harness-30m-20261219', 'fair-7harness-30m-r2-20261219', 'fair-7harness-30m-r3-20261219'],
}
ARMS = ['pi', 'opencode', 'claude-code', 'dsh', 'codex', 'antigravity', 'openworker']

def load(run_id):
    p = ROOT / 'runs' / run_id
    if not (p / 'summary.json').exists():
        return None
    s = json.loads((p / 'summary.json').read_text())
    rows = [json.loads(l) for l in open(p / 'results.jsonl')] if (p / 'results.jsonl').exists() else []
    return {'summary': s, 'rows': rows}

def avg_rank(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        r = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = r
        i = j + 1
    return ranks

def spearman(a, b):
    ra = avg_rank(a); rb = avg_rank(b)
    n = len(a)
    ma = sum(ra) / n; mb = sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    da = math.sqrt(sum((x - ma) ** 2 for x in ra)); db = math.sqrt(sum((y - mb) ** 2 for y in rb))
    return round(num / (da * db), 3) if da and db else None

def main():
    out = {'schema': 'aihub.tier-stability.v1', 'tiers': {}, 'arms': ARMS}
    for tier, runs in RUNS.items():
        per_run = []
        missing = []
        for rid in runs:
            d = load(rid)
            if d is None:
                missing.append(rid); continue
            s = d['summary']
            armdata = {}
            for a in ARMS:
                v = s.get('arms', {}).get(a)
                if not v: continue
                rows_a = [r for r in d['rows'] if r.get('arm') == a]
                fails = [r['task_id'] for r in rows_a if not r.get('passed')]
                armdata[a] = {
                    'passed': v.get('passed'), 'planned': v.get('planned'), 'pass_rate': v.get('pass_rate'),
                    'quality_mean': v.get('quality_mean'), 'total_s': v.get('arm_makespan_s'),
                    'p50_s': v.get('p50_s'), 'p95_s': v.get('p95_s'), 'timeouts': v.get('timeouts'),
                    'run_errors': v.get('run_errors'), 'verify_errors': v.get('verify_errors'),
                    'quality_gate_passed': v.get('quality_gate_passed'), 'fails': fails,
                }
            per_run.append({'run_id': rid, 'wall_s': s.get('total_wall_s'), 'episodes': s.get('episodes_executed'), 'arms': armdata})
        tiers = {'runs': per_run, 'missing': missing, 'arms': {}}
        if per_run:
            for a in ARMS:
                vals = [r['arms'][a] for r in per_run if a in r['arms']]
                if not vals: continue
                totals = [v['total_s'] for v in vals if v['total_s'] is not None]
                passes = [v['passed'] for v in vals]
                quals = [v['quality_mean'] for v in vals if v['quality_mean'] is not None]
                tiers['arms'][a] = {
                    'total_s_runs': totals,
                    'total_mean_s': round(statistics.mean(totals), 3) if totals else None,
                    'total_median_s': round(statistics.median(totals), 3) if totals else None,
                    'total_cv_pct': round(statistics.pstdev(totals) / statistics.mean(totals) * 100, 2) if len(totals) > 1 and statistics.mean(totals) else None,
                    'passed_runs': passes,
                    'quality_runs': quals,
                    'quality_gate_all_runs': all(v['quality_gate_passed'] for v in vals),
                    'timeouts_total': sum(v['timeouts'] or 0 for v in vals),
                    'fails': sorted(set(x for v in vals for x in v.get('fails', []))),
                }
            # ranks per run by total time (ascending; lower is better)
            rank_runs = []
            passrank_runs = []
            for r in per_run:
                present = [a for a in ARMS if a in r['arms'] and r['arms'][a]['total_s'] is not None]
                vals = [r['arms'][a]['total_s'] for a in present]
                rr = dict(zip(present, avg_rank(vals)))
                pr = dict(zip(present, avg_rank([-r['arms'][a]['passed'] for a in present])))
                r['time_ranks'] = rr; r['pass_ranks'] = pr
                rank_runs.append(rr); passrank_runs.append(pr)
            tiers['run_wall_s'] = [r['wall_s'] for r in per_run]
            # cross-repeat rank stability (mean Spearman of rank vectors over arms present in all)
            common = [a for a in ARMS if all(a in rr for rr in rank_runs)]
            spears = []
            for i in range(len(rank_runs)):
                for j in range(i + 1, len(rank_runs)):
                    v1 = [rank_runs[i][a] for a in common]; v2 = [rank_runs[j][a] for a in common]
                    if v1 and v2:
                        # spearman on rank vectors (use ranks directly)
                        m1 = sum(v1)/len(v1); m2 = sum(v2)/len(v2)
                        num = sum((x-m1)*(y-m2) for x,y in zip(v1,v2))
                        d1 = math.sqrt(sum((x-m1)**2 for x in v1)); d2 = math.sqrt(sum((y-m2)**2 for y in v2))
                        spears.append(round(num/(d1*d2), 3) if d1 and d2 else None)
            tiers['rank_spearman_pairs'] = spears
            tiers['best_total_per_run'] = [min(r['arms'].items(), key=lambda kv: (kv[1]['total_s'] if kv[1]['total_s'] is not None else 1e9))[0] for r in per_run]
            tiers['top3_total_per_run'] = [[a for a, _ in sorted(((a, r['arms'][a]['total_s']) for a in r['arms'] if r['arms'][a]['total_s'] is not None), key=lambda x: x[1])[:3]] for r in per_run]
        out['tiers'][tier] = tiers
    # cross-tier rank comparison using mean total time per tier (arms present in all tiers)
    tier_means = {}; tiers_present = [t for t in out['tiers'] if out['tiers'][t]['arms']]
    for t in tiers_present:
        tier_means[t] = {a: out['tiers'][t]['arms'][a]['total_mean_s'] for a in out['tiers'][t]['arms'] if out['tiers'][t]['arms'][a]['total_mean_s'] is not None}
    common = [a for a in ARMS if all(a in tier_means.get(t, {}) for t in tiers_present)]
    cross = {}
    for i in range(len(tiers_present)):
        for j in range(i + 1, len(tiers_present)):
            t1, t2 = tiers_present[i], tiers_present[j]
            a1 = [tier_means[t1][a] for a in common]; a2 = [tier_means[t2][a] for a in common]
            cross[t1 + '_vs_' + t2] = {'spearman_total_mean': spearman(a1, a2), 'arms': common}
    out['cross_tier'] = cross
    out_path = ROOT / 'stability-study-20261219.json'
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'out': str(out_path), 'tiers': {t: {'missing': out['tiers'][t]['missing'], 'run_wall_s': out['tiers'][t].get('run_wall_s'), 'best': out['tiers'][t].get('best_total_per_run'), 'top3': out['tiers'][t].get('top3_total_per_run'), 'spearman_pairs': out['tiers'][t].get('rank_spearman_pairs')} for t in out['tiers']}, 'cross_tier': out['cross_tier']}, ensure_ascii=False, separators=(',', ':')))

if __name__ == '__main__':
    main()
