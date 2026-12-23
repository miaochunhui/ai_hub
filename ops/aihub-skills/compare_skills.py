#!/usr/bin/env python3
"""Compare baseline vs skill project-delivery results (overall wall, completeness)."""
import argparse, json, statistics
from pathlib import Path

def load(root):
    runs=[]
    for p in sorted(Path(root).glob('10m/r*/pi/result.json'))+sorted(Path(root).glob('30m/r*/pi/result.json')):
        d=json.loads(p.read_text()); runs.append(d)
    runs.sort(key=lambda d:(d['tier'],d['repeat']))
    return runs

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', default=None); a=ap.parse_args()
    root=Path(a.dir); out={}
    for cond in ['A_base','A_skill','B_base','B_skill']:
        runs=load(root/cond)
        if not runs: continue
        walls=[r['wall_s'] for r in runs]; comps=[r['completeness'] for r in runs]
        out[cond]={'n':len(runs),'complete':sum(1 for r in runs if r['complete']),'mean_wall':round(statistics.mean(walls),3),'median_wall':round(statistics.median(walls),3),'walls':walls,'mean_completeness':round(statistics.mean(comps),4),'completeness':comps,'skill_sha':runs[0].get('skill_sha256')}
    for bank in ['A','B']:
        b=out.get(bank+'_base'); s=out.get(bank+'_skill')
        if b and s:
            deltas=[round(s['walls'][i]-b['walls'][i],3) for i in range(min(len(b['walls']),len(s['walls'])))]
            out[bank+'_delta']={'mean_wall_diff_s':round(s['mean_wall']-b['mean_wall'],3),'pct':round((s['mean_wall']/b['mean_wall']-1)*100,1),'complete_before_after':[b['complete'],s['complete']],'completeness_before_after':[b['mean_completeness'],s['mean_completeness']],'wall_pairs':deltas}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if a.out: Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__': main()
