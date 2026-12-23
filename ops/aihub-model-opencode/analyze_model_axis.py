#!/usr/bin/env python3
"""Analyze opencode fixed-harness model-axis 30m project delivery results."""
import argparse, json, statistics
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root', default='/hf3fs-jd/data/tmp/aihub-model-opencode-20261223'); ap.add_argument('--out', default='ops/aihub-model-opencode/comparison.json'); a=ap.parse_args()
    root=Path(a.root); out={}
    for label in ['flash','v4-flash','gpt-6.3-astra','gpt-6.2-sol']:
        ps=sorted((root/label/'30m').glob('r*/opencode/result.json'), key=lambda p:int(p.parent.parent.name[1:]))
        if not ps: continue
        ds=[json.loads(p.read_text()) for p in ps]
        walls=[d['wall_s'] for d in ds]; P=sum(d['tasks_passed'] for d in ds); N=sum(d['tasks_planned'] for d in ds)
        fails=[]; byrep={}
        for d in ds:
            bad=[t['task_id'] for t in d.get('task_results',[]) if not t.get('passed')]
            if bad: byrep[d['repeat']]=bad
            for t in d.get('task_results',[]):
                if not t.get('passed'): fails.append({'repeat':d['repeat'],'task_id':t['task_id'],'reasons':t.get('reasons',[])})
        out[label]={'n':len(ds),'model_spec':ds[0].get('model_spec'),'mean_wall_s':round(statistics.mean(walls),3),'min_wall_s':round(min(walls),3),'max_wall_s':round(max(walls),3),'walls':[round(w,3) for w in walls],'completeness_mean':round(P/N,4) if N else None,'passed_total':P,'planned_total':N,'timeout_count':sum(1 for d in ds if d.get('timed_out')),'complete_count':sum(1 for d in ds if d.get('complete')),'by_repeat_failures':byrep,'failures':fails}
    Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    for k,v in out.items(): print(k,'n',v['n'],'mean',v['mean_wall_s'],'range',v['min_wall_s'],v['max_wall_s'],'comp',v['completeness_mean'],f"({v['passed_total']}/{v['planned_total']})",'timeouts',v['timeout_count'],'fails',{k:len(v) for k,v in v['by_repeat_failures'].items()})
if __name__=='__main__': main()
