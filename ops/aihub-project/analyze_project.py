#!/usr/bin/env python3
"""Analyze project-level whole-tier delivery benchmark results.

Protocol (formal, project-level whole-tier delivery):
  One isolated delivery environment per (tier x repeat x arm); all tasks of the tier
  are delivered together as ONE project. There are no per-task sandboxes/cgroups/
  per-task timeouts; only one tier-level global deadline (cap) is enforced.
  Completeness is verified AFTER delivery by an independent verifier, task by task,
  on the delivered workspace snapshot.

  * 3m  : cap 180s, 8 tasks
  * 10m : cap 600s, 24 tasks
  * 30m : cap 1800s, 64 tasks (bank-A; unified orthogonal harness-axis tier)

Metric semantics used here (matching runner ops/aihub-benchmark/run_project.py):
  complete          = all planned tasks passed AND process exited on its own within cap
                      (i.e. tasks_passed == tasks_planned AND not timed_out AND not run_error)
  completeness      = tasks_passed / tasks_planned  (independent verifier, post-delivery)
  makespan          = wall_s of a complete delivery (strict `complete` only)
  "deadline-complete but not exited within cap" (timeout & completeness == 1.0):
      the delivered workspace already contained a fully verified delivery at the
      global cap, but the agent process was still running and got SIGKILLed.
      These runs are NOT counted as `complete` (strict), but they ARE full deliveries
      by content; they are reported both per-run and as a separate class so the
      strict complete-count and the content-completeness are never conflated.

Inputs:
  <root>/{3m,10m}/r<N>/<arm>/result.json     (authoritative, incl. task_results)
  <root>/{3m,10m}/r<N>/summary.json          (repeat-level summary; presence gates a repeat)

A repeat is considered finished only when its summary.json exists. Missing/partial
repeats (e.g. 10m while still running) are skipped gracefully and marked pending; any
tier without all expected repeats is reported with status "in_progress" and flagged
preliminary, and does not enter the final ranking.

Usage:
  python3 ops/aihub-project/analyze_project.py                 # analyze + write comparison.json
  python3 ops/aihub-project/analyze_project.py --no-write      # print only
  python3 ops/aihub-project/analyze_project.py --tiers 3m      # single tier
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = Path('/hf3fs-jd/data/tmp/aihub-project-20261223')
DEFAULT_OUT = SCRIPT_DIR / 'comparison.json'

ARMS = ['pi', 'opencode', 'claude-code', 'dsh', 'codex', 'antigravity', 'openworker']
TIERS = {
    '3m': {'cap_s': 180.0, 'tasks_planned': 8},
    '10m': {'cap_s': 600.0, 'tasks_planned': 24},
    '30m': {'cap_s': 1800.0, 'tasks_planned': 64},
}
REPEATS_EXPECTED = 5


def utc_now() -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')


def rnd(x, n=3):
    return None if x is None else round(float(x), n)


def med(vals):
    return rnd(statistics.median(vals)) if vals else None


def safe_mean(vals):
    return rnd(sum(vals) / len(vals)) if vals else None


def load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return None


def discover_arms(rep_dir: Path):
    found = []
    if rep_dir.is_dir():
        for d in sorted(rep_dir.iterdir()):
            if d.is_dir() and (d / 'result.json').exists():
                found.append(d.name)
    ordered = [a for a in ARMS if a in found]
    ordered += [a for a in found if a not in ordered]
    return ordered


def classify_run(run: dict) -> str:
    """Attribution class of one (tier, repeat, arm) run."""
    if run.get('run_error'):
        return 'run_error'
    comp = run.get('completeness')
    comp_full = comp is not None and comp >= 1.0
    if run.get('timed_out'):
        return 'deadline_full_timeout' if comp_full else 'timeout_partial'
    if run.get('complete'):
        return 'complete'
    if comp_full:
        # all tasks passed, exited within cap, but flagged incomplete (should be rare)
        return 'incomplete_but_full_content'
    return 'incomplete_no_timeout'


def collect_tier(root: Path, tier: str, repeats_expected: int):
    """Collect runs for one tier. Returns (tier_data, notes)."""
    spec = TIERS.get(tier, {'cap_s': None, 'tasks_planned': None})
    notes = []
    rep_dirs = sorted(
        [d for d in (root / tier).glob('r*') if d.is_dir() and d.name[1:].isdigit()],
        key=lambda d: int(d.name[1:]),
    ) if (root / tier).is_dir() else []

    done_repeats, pending_repeats = [], []
    runs = []  # one per (repeat, arm)
    all_arms = list(ARMS)

    for rep_dir in rep_dirs:
        rep = int(rep_dir.name[1:])
        summary_p = rep_dir / 'summary.json'
        summary = load_json(summary_p) if summary_p.exists() else None
        arms_done = discover_arms(rep_dir)
        for a in arms_done:
            if a not in all_arms:
                all_arms.append(a)
        if summary is None:
            # Repeat not finished yet: graceful skip of its partial arms.
            pending_repeats.append({
                'repeat': rep,
                'summary_present': False,
                'arms_result_json_present': arms_done,
                'arms_done_count': len(arms_done),
            })
            continue
        done_repeats.append(rep)
        summary_arms = (summary or {}).get('arms', {}) or {}
        cap_s = summary.get('cap_s', spec['cap_s'])
        tasks_planned = summary.get('tasks_planned', spec['tasks_planned'])
        for arm in all_arms:
            rp = rep_dir / arm / 'result.json'
            res = load_json(rp) if rp.exists() else None
            s = summary_arms.get(arm)
            if res is None and s is None:
                continue
            source = 'result.json'
            if res is None:
                # fall back to summary entry (no task-level detail available)
                res = dict(s)
                res.setdefault('tier', tier)
                res.setdefault('repeat', rep)
                res.setdefault('arm', arm)
                res.setdefault('task_results', [])
                res.setdefault('global_cap_s', cap_s)
                res.setdefault('tasks_planned', tasks_planned)
                res.setdefault('tasks_passed',
                               round((res.get('completeness') or 0) * (tasks_planned or 0)))
                source = 'summary.json'
                notes.append(f'{tier} r{rep} {arm}: result.json missing, used summary.json entry')
            if s is not None and source == 'result.json':
                for key in ('wall_s', 'timed_out', 'complete', 'completeness', 'quality_mean', 'returncode'):
                    if key in s and key in res and s[key] != res[key]:
                        if key == 'wall_s' and abs((s[key] or 0) - (res[key] or 0)) < 0.005:
                            continue
                        notes.append(f'{tier} r{rep} {arm}: summary/result mismatch on {key}: '
                                     f'{s[key]!r} vs {res[key]!r} (result.json wins)')
            runs.append({
                'tier': tier,
                'repeat': rep,
                'arm': arm,
                'wall_s': res.get('wall_s'),
                'timed_out': bool(res.get('timed_out')),
                'complete': bool(res.get('complete')),
                'completeness': res.get('completeness'),
                'tasks_passed': res.get('tasks_passed'),
                'tasks_planned': res.get('tasks_planned', tasks_planned),
                'quality_mean': res.get('quality_mean'),
                'returncode': res.get('returncode'),
                'run_error': res.get('run_error'),
                'global_cap_s': res.get('global_cap_s', cap_s),
                'started_at': res.get('started_at'),
                'ended_at': res.get('ended_at'),
                'source': source,
                'task_results': res.get('task_results') or [],
            })

    # Repeats that don't even have a dir yet are pending too.
    present = {int(d.name[1:]) for d in rep_dirs}
    for rep in range(1, repeats_expected + 1):
        if rep not in present:
            pending_repeats.append({
                'repeat': rep, 'summary_present': False,
                'arms_result_json_present': [], 'arms_done_count': 0,
            })

    # ---- per-arm aggregation ----
    arm_stats = {}
    for arm in all_arms:
        aruns = sorted([r for r in runs if r['arm'] == arm], key=lambda r: r['repeat'])
        if not aruns:
            continue
        walls = [r['wall_s'] for r in aruns if r['wall_s'] is not None]
        comps = [r['completeness'] for r in aruns if r['completeness'] is not None]
        complete_runs = [r for r in aruns if r['complete']]
        full_runs = [r for r in aruns if not r['run_error'] and (r['completeness'] or 0) >= 1.0]
        cutoff_full = [r for r in aruns if r['timed_out'] and (r['completeness'] or 0) >= 1.0]
        timeout_runs = [r for r in aruns if r['timed_out']]
        quals = [r['quality_mean'] for r in aruns if r['quality_mean'] is not None]

        for r in aruns:
            r['class'] = classify_run(r)

        # makespan: strict complete deliveries
        cw = [r['wall_s'] for r in complete_runs if r['wall_s'] is not None]
        # wall of all full-content deliveries (strict complete + deadline-full-timeout)
        fw = [r['wall_s'] for r in full_runs if r['wall_s'] is not None]

        # task failure details
        failures = []
        per_task = {}
        for r in aruns:
            for t in r.get('task_results', []):
                if t.get('passed'):
                    continue
                tid = t.get('task_id', '?')
                reasons = t.get('reasons') or []
                failures.append({
                    'repeat': r['repeat'],
                    'task_id': tid,
                    'quality_score': t.get('quality_score'),
                    'reasons': reasons,
                    'run_timed_out': r['timed_out'],
                    'run_completeness': r['completeness'],
                })
                e = per_task.setdefault(tid, {'task_id': tid, 'fail_count': 0, 'repeats': [], 'reasons': []})
                e['fail_count'] += 1
                e['repeats'].append(r['repeat'])
                for rs in reasons:
                    if rs not in e['reasons']:
                        e['reasons'].append(rs)

        arm_stats[arm] = {
            'runs': len(aruns),
            'repeats_covered': [r['repeat'] for r in aruns],
            # strict complete (all tasks passed AND exited within cap)
            'complete_count': len(complete_runs),
            'complete_of': f'{len(complete_runs)}/{repeats_expected}',
            'complete_rate': rnd(len(complete_runs) / repeats_expected),
            'complete_repeats': [r['repeat'] for r in complete_runs],
            # completeness (independent verifier on delivered workspace)
            # Fair pooled task-level completeness: sum(passed)/sum(planned) over all k runs.
            # Every scheduled run is included; no filtering by complete/timeout; each task has equal weight.
            'completeness_passed_total': sum((r.get('tasks_passed') or 0) for r in aruns),
            'completeness_planned_total': sum((r.get('tasks_planned') or 0) for r in aruns),
            'completeness_mean': rnd(sum((r.get('tasks_passed') or 0) for r in aruns) / sum((r.get('tasks_planned') or 0) for r in aruns), 4) if sum((r.get('tasks_planned') or 0) for r in aruns) else None,
            'completeness_mean_of_run_values': safe_mean(comps),
            'completeness_min': rnd(min(comps)) if comps else None,
            'completeness_max': rnd(max(comps)) if comps else None,
            'completeness_values': [{'repeat': r['repeat'], 'completeness': r['completeness']} for r in aruns],
            # full-content delivery (completeness == 1.0), regardless of exit mode
            'full_delivery_count': len(full_runs),
            'full_delivery_of': f'{len(full_runs)}/{repeats_expected}',
            # complete-delivery makespan (strict complete only)
            'makespan_complete_median_s': med(cw),
            'makespan_complete_min_s': rnd(min(cw)) if cw else None,
            'makespan_complete_max_s': rnd(max(cw)) if cw else None,
            'makespan_complete_n': len(cw),
            # makespan over all verified-full deliveries, incl. deadline-cutoff ones
            'makespan_full_delivery_median_s': med(fw),
            'makespan_full_delivery_min_s': rnd(min(fw)) if fw else None,
            'makespan_full_delivery_max_s': rnd(max(fw)) if fw else None,
            'makespan_full_delivery_n': len(fw),
            # overall delivery time = every project run wall-clock (all k=5 runs included;
            # timed-out runs are observed at the global cap and are right-censored)
            'overall_delivery_mean_s': rnd(sum(walls)/len(walls)) if walls else None,
            'overall_delivery_values': [
                {'repeat': r['repeat'], 'wall_s': r['wall_s'], 'timed_out': r['timed_out'],
                 'complete': r['complete'], 'completeness': r['completeness']}
                for r in aruns
            ],
            'overall_delivery_note': 'wall-clock per project run; all k=5 runs included; timed-out runs are observed at cap (right-censored)',
            # all runs wall
            'wall_all_median_s': med(walls),
            'wall_all_min_s': rnd(min(walls)) if walls else None,
            'wall_all_max_s': rnd(max(walls)) if walls else None,
            # timeouts & deadline-full case
            'timeout_count': len(timeout_runs),
            'timeout_repeats': [r['repeat'] for r in timeout_runs],
            'timeout_partial_count': len([r for r in timeout_runs if (r['completeness'] or 0) < 1.0]),
            'deadline_full_timeout_count': len(cutoff_full),
            'deadline_full_timeout_runs': [
                {
                    'repeat': r['repeat'],
                    'wall_s': r['wall_s'],
                    'completeness': r['completeness'],
                    'tasks_passed': r['tasks_passed'],
                    'tasks_planned': r['tasks_planned'],
                    'quality_mean': r['quality_mean'],
                    'returncode': r['returncode'],
                    'cap_s': r['global_cap_s'],
                    'note': ('delivered workspace verified complete (completeness=1.0) at the '
                             'global cap, but agent process did not exit within cap and was killed '
                             '(SIGKILL); counted as NOT strictly complete'),
                }
                for r in cutoff_full
            ],
            'run_error_count': len([r for r in aruns if r['run_error']]),
            # quality
            'quality_mean': safe_mean(quals),
            'quality_min': rnd(min(quals)) if quals else None,
            'quality_max': rnd(max(quals)) if quals else None,
            'quality_values': [{'repeat': r['repeat'], 'quality_mean': r['quality_mean']} for r in aruns],
            'tasks_passed_total': sum(r['tasks_passed'] or 0 for r in aruns),
            'tasks_planned_total': sum(r['tasks_planned'] or 0 for r in aruns),
            # failures
            'failures_total_task_failures': len(failures),
            'task_failures': failures,
            'task_failure_summary': sorted(per_task.values(),
                                           key=lambda e: (-e['fail_count'], e['task_id'])),
            'classes': {c: [r['repeat'] for r in aruns if r['class'] == c]
                        for c in sorted({r['class'] for r in aruns})},
            'runs_detail': [
                {
                    'repeat': r['repeat'],
                    'wall_s': r['wall_s'],
                    'complete': r['complete'],
                    'completeness': r['completeness'],
                    'timed_out': r['timed_out'],
                    'tasks_passed': r['tasks_passed'],
                    'tasks_planned': r['tasks_planned'],
                    'quality_mean': r['quality_mean'],
                    'returncode': r['returncode'],
                    'run_error': r['run_error'],
                    'class': r['class'],
                    'source': r['source'],
                }
                for r in aruns
            ],
        }

    complete_tier = len(done_repeats) == repeats_expected and all(
        arm_stats.get(a, {}).get('runs') == len(done_repeats) for a in ARMS)
    tier_status = 'complete' if complete_tier else 'in_progress'
    if tier_status != 'complete':
        notes.append(
            f'{tier}: only {len(done_repeats)}/{repeats_expected} repeats have summary.json '
            f'(done={done_repeats}, pending={[p["repeat"] for p in pending_repeats]}); '
            'graceful skip/pending - stats are preliminary over finished repeats only'
        )

    by_arm = {}
    for arm, st in arm_stats.items():
        if st['deadline_full_timeout_count']:
            notes.append(
                f'{tier} {arm}: {st["deadline_full_timeout_count"]} run(s) timed out at cap '
                f'({", ".join("r"+str(r["repeat"]) for r in st["deadline_full_timeout_runs"])}) '
                'with completeness=1.0 -> deadline-complete but not exited within cap; '
                'not counted as strict complete, content was fully delivered'
            )
    if arm_stats:
        by_arm = arm_stats

    ranking = None
    if tier_status == 'complete':
        ranking = sorted(
            [
                {
                    'arm': a,
                    'complete_count': st['complete_count'],
                    'complete_of': st['complete_of'],
                    'full_delivery_count': st['full_delivery_count'],
                    'completeness_mean': st['completeness_mean'],
                    'completeness_min': st['completeness_min'],
                    'makespan_complete_median_s': st['makespan_complete_median_s'],
                    'makespan_complete_max_s': st['makespan_complete_max_s'],
                    'quality_mean': st['quality_mean'],
                    'timeout_count': st['timeout_count'],
                }
                for a, st in arm_stats.items()
            ],
            key=lambda x: (
                -(x['complete_count'] or 0),
                -(x['full_delivery_count'] or 0),
                -(x['completeness_mean'] or 0),
                (x['makespan_complete_median_s'] if x['makespan_complete_median_s'] is not None else 1e9),
            ),
        )

    tier_data = {
        'tier': tier,
        'cap_s': spec['cap_s'],
        'tasks_planned': spec['tasks_planned'],
        'expected_repeats': repeats_expected,
        'status': tier_status,
        'preliminary': tier_status != 'complete',
        'repeats_with_summary': done_repeats,
        'repeats_pending': pending_repeats,
        'arms': by_arm,
        'ranking_complete_tier': ranking,
    }
    return tier_data, notes


def print_report(result: dict):
    print('=' * 100)
    print('PROJECT-LEVEL WHOLE-TIER DELIVERY ANALYSIS')
    print(f"root: {result['source_root']}   generated_at: {result['generated_at']}")
    print('protocol:', result['protocol'])
    print('=' * 100)
    for tier, td in result['tiers'].items():
        if td is None:
            print(f'\n[{tier}] NO DATA')
            continue
        flag = '' if td['status'] == 'complete' else '  (IN PROGRESS / PRELIMINARY - graceful skip of unfinished repeats)'
        print(f"\n### tier={tier} cap={td['cap_s']}s tasks={td['tasks_planned']} "
              f"repeats_done={td['repeats_with_summary']} status={td['status']}{flag}")
        if td['repeats_pending']:
            pend = ', '.join(
                f"r{p['repeat']}(arms={p['arms_done_count']})" for p in td['repeats_pending'])
            print(f"    pending repeats skipped: {pend}")
        hdr = (f"{'arm':<13}{'complete':>10}{'full':>8}{'comp_mean':>10}{'comp_min':>9}"
               f"{'mk_med':>9}{'mk_min':>9}{'mk_max':>9}{'timeout':>8}{'to_full':>8}{'quality':>8}")
        print(hdr)
        print('-' * len(hdr))
        for arm, st in td['arms'].items():
            print(f"{arm:<13}{st['complete_of']:>10}{st['full_delivery_of']:>8}"
                  f"{st['completeness_mean']:>10}{st['completeness_min']:>9}"
                  f"{(st['makespan_complete_median_s'] if st['makespan_complete_median_s'] is not None else '-'):>9}"
                  f"{(st['makespan_complete_min_s'] if st['makespan_complete_min_s'] is not None else '-'):>9}"
                  f"{(st['makespan_complete_max_s'] if st['makespan_complete_max_s'] is not None else '-'):>9}"
                  f"{st['timeout_count']:>8}{st['deadline_full_timeout_count']:>8}"
                  f"{st['quality_mean']:>8}")
        for arm, st in td['arms'].items():
            if st['deadline_full_timeout_count']:
                reps = ', '.join(f"r{x['repeat']}(wall={x['wall_s']},comp={x['completeness']})"
                                 for x in st['deadline_full_timeout_runs'])
                print(f"    [cutoff-full] {arm}: timed out at cap yet completeness=1.0 -> {reps}")
            if st['task_failure_summary']:
                fs = ', '.join(f"{e['task_id']}x{e['fail_count']}(r{e['repeats']})"
                               for e in st['task_failure_summary'])
                print(f"    [failures] {arm}: {fs}")
        if td['ranking_complete_tier']:
            print('    ranking (complete desc, full desc, completeness mean desc, makespan median asc):')
            for i, row in enumerate(td['ranking_complete_tier'], 1):
                print(f"      {i}. {row['arm']:<13} complete={row['complete_of']} "
                      f"full={row['full_delivery_count']}/{td['expected_repeats']} "
                      f"comp_mean={row['completeness_mean']} "
                      f"makespan_med={row['makespan_complete_median_s']}s "
                      f"timeouts={row['timeout_count']} quality={row['quality_mean']}")
    if result['notes']:
        print('\nNOTES:')
        for n in result['notes']:
            print('  -', n)
    print()


def main(argv=None):
    ap = argparse.ArgumentParser(description='Analyze project-level whole-tier delivery benchmark results.')
    ap.add_argument('--root', default=str(DEFAULT_ROOT), help='benchmark output root (contains 3m/, 10m/)')
    ap.add_argument('--out', default=str(DEFAULT_OUT), help='comparison.json output path')
    ap.add_argument('--tiers', default='3m,10m')
    ap.add_argument('--repeats', type=int, default=REPEATS_EXPECTED)
    ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)

    root = Path(a.root)
    tiers = [t.strip() for t in a.tiers.split(',') if t.strip()]
    tiers_data, notes = {}, []
    for tier in tiers:
        if not (root / tier).is_dir():
            tiers_data[tier] = None
            notes.append(f'{tier}: directory not found under {root}, skipped gracefully')
            continue
        td, ns = collect_tier(root, tier, a.repeats)
        tiers_data[tier] = td
        notes.extend(ns)

    result = {
        'schema': 'aihub.project-delivery-analysis.v1',
        'generated_at': utc_now(),
        'source_root': str(root),
        'protocol': ('project-level whole-tier delivery: one complete project delivery per '
                     '(tier x repeat x arm), no per-task sandbox/cgroup/per-task timeout, '
                     'tier-level global cap only (3m=180s, 10m=600s), independent verifier '
                     'post-delivery; complete = all tasks passed AND exited within cap; '
                     'timeout & completeness=1.0 reported separately as deadline-complete '
                     'but not exited within cap'),
        'metric_definitions': {
            'complete': 'tasks_passed==tasks_planned AND completeness integrity ok AND not timed_out AND not run_error AND returncode==0 (runner result)',
            'complete_count': 'count of strict complete runs out of 5 repeats',
            'completeness': 'per-run independent verifier tasks_passed/tasks_planned on delivered snapshot (binary pass per task; no partial credit)',
            'completeness_mean': 'fair pooled task-level completeness = sum(tasks_passed over all k runs) / sum(tasks_planned over all k runs); all scheduled runs included, no complete/timeout filtering, equal weight per task; timeout run uses delivered snapshot completeness; same bank/denominator required for cross-arm comparison',
            'overall_delivery_time': 'wall_s of EVERY project run (all k=5 runs): overall_delivery_mean_s and per-run overall_delivery_values; timed-out/not-exited runs are observed at the global cap (right-censored) and are NOT actual completion times',
            'makespan_complete': 'auxiliary: wall_s of strict complete deliveries only: median/min/max; not the primary overall delivery time metric',
            'makespan_full_delivery': 'wall_s of all completeness==1.0 deliveries (incl. deadline-cutoff ones): median/min/max',
            'deadline_full_timeout': 'timed_out AND completeness==1.0: delivered fully verified content at cap but process did not exit within cap (SIGKILL); NOT strict complete',
        },
        'arms_order': ARMS,
        'tiers': tiers_data,
        'notes': notes,
    }

    print_report(result)

    if not a.no_write:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'wrote {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
