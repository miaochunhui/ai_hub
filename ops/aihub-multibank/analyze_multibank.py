import json, glob, math, statistics, random, os, collections, sys
from pathlib import Path
ROOT=Path('/hf3fs-jd/data/tmp/aihub-multibank-20261222')
BANKS=['A','B','C','D','E']
ARMS=['pi','claude-code','opencode','antigravity','openworker','dsh','codex']
BASE='pi'
def wilson(k,n,z=1.96):
    if n==0: return [0,1]
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [round(max(0,c-h),4), round(min(1,c+h),4)]
def binom_p(w,l):
    n=w+l
    if n==0: return 1.0
    k=min(w,l); p=sum(math.comb(n,i) for i in range(k+1))/2**n*2
    return min(1.0,p)
def load_runs(reps):
    rows=[]
    for b in BANKS:
        for rep in reps:
            d=ROOT/'runs'/f'mb5-{b}-r{rep}'
            rp=d/'results.jsonl'; sp=d/'summary.json'
            if not rp.exists(): continue
            for l in rp.read_text().splitlines():
                x=json.loads(l); x['_bank']=b; x['_rep']=rep; x['_run']=d.name; rows.append(x)
    return rows
def get_runs_summary(reps):
    out={}
    for b in BANKS:
        for rep in reps:
            d=ROOT/'runs'/f'mb5-{b}-r{rep}'; sp=d/'summary.json'
            if sp.exists(): out[f'{b}-r{rep}']=json.loads(sp.read_text())
    return out
def analyze(reps):
    rows=load_runs(reps); runs=get_runs_summary(reps)
    if not rows: return {'error':'no data','reps':reps}
    banks=sorted({x['_bank'] for x in rows}); cats=sorted({x.get('category','?') for x in rows})
    # expected per arm per bank = 64*len(reps)
    def arm_stats(arm, subset):
        xs=[x for x in subset if x['arm']==arm]; passed=[x for x in xs if x.get('passed')]; n=len(xs); k=len(passed)
        walls=[float(x['harness_wall_s']) for x in passed if x.get('harness_wall_s') is not None]
        return {'n':n,'passed':k,'pass_rate':round(k/n,4) if n else None,'wilson95':wilson(k,n) if n else [0,1],
                'gmean_s':round(math.exp(sum(math.log(w) for w in walls)/len(walls)),3) if walls else None,
                'p50_s':round(statistics.median(walls),3) if walls else None,
                'timeouts':sum(1 for x in xs if x.get('timed_out')),'run_errors':sum(1 for x in xs if x.get('run_error')),'verify_errors':sum(1 for x in xs if x.get('verify_error'))}
    out={'banks':banks,'arms':ARMS,'reps':reps,'n_rows':len(rows),'runs':runs,'overall':{},'by_bank':{},'by_domain':{},'pairwise':{},'rank_stability':{},'failures':[]}
    for arm in ARMS: out['overall'][arm]=arm_stats(arm,rows)
    for b in banks:
        sub=[x for x in rows if x['_bank']==b]; out['by_bank'][b]={a:arm_stats(a,sub) for a in ARMS}
    for c in cats:
        sub=[x for x in rows if x.get('category')==c]; out['by_domain'][c]={a:arm_stats(a,sub) for a in ARMS}
    # paired observations per task/rep (bank-task-rep) keyed by (bank,task,rep)
    keys=collections.defaultdict(dict)
    for x in rows: keys[(x['_bank'],x['task_id'],x['_rep'])][x['arm']]=x
    base='pi'
    for arm in ARMS:
        if arm==base: continue
        pairs=[]; sw=ch=ti=0; both_fail=0; sota_only=ch_only=0
        bybank=collections.defaultdict(list); bydom=collections.defaultdict(list)
        for (b,tid,rep),v in keys.items():
            x=v.get(arm); p=v.get(base)
            if not p: continue
            ap=bool(x and x.get('passed')); bp=bool(p.get('passed'))
            if ap and bp:
                tb=float(p['harness_wall_s']); tc=float(x['harness_wall_s']); r=tc/tb; pairs.append(r); bybank[b].append(r); bydom[x.get('category','?')].append(r)
                if r>1.000001: sw+=1
                elif r<0.999999: ch+=1
                else: ti+=1
            elif bp and not ap: sw+=1; sota_only+=1
            elif ap and not bp: ch+=1; ch_only+=1
            elif bp and ap: pass
            else: both_fail+=1; ti+=1
        gm=math.exp(sum(math.log(r) for r in pairs)/len(pairs)) if pairs else None
        # hierarchical cluster bootstrap: banks then tasks (task-level medians across reps)
        task_pairs=collections.defaultdict(lambda: collections.defaultdict(list))
        for (b,tid,rep),v in keys.items():
            x=v.get(arm); p=v.get(base)
            if x and p and x.get('passed') and p.get('passed') and x.get('harness_wall_s') and p.get('harness_wall_s'):
                task_pairs[b][tid].append(float(x['harness_wall_s'])/float(p['harness_wall_s']))
        ci=[None,None]
        if task_pairs:
            bl=sorted(task_pairs); random.seed(20261222); bs=[]
            for _ in range(1500):
                sampled_banks=[bl[random.randrange(len(bl))] for _ in bl]
                vals=[]
                for sb in sampled_banks:
                    tids=list(task_pairs[sb])
                    if not tids: continue
                    for _ in range(len(tids)):
                        tid=tids[random.randrange(len(tids))]
                        vals.extend(task_pairs[sb][tid])
                if vals: bs.append(math.exp(sum(math.log(v) for v in vals)/len(vals)))
            bs.sort(); ci=[round(bs[int(0.025*len(bs))],3), round(bs[int(0.975*len(bs))-1],3)]
        # bank/domain conditional GMs & delivery win rates
        bank_metrics={}
        for b in banks:
            vs=bybank.get(b,[]); gm_b=math.exp(sum(math.log(x) for x in vs)/len(vs)) if vs else None
            swb=sum(1 for (bb,tid,rep),v in keys.items() if bb==b and v.get(base) and v.get(arm))
            # compute delivery counts for bank
            w=l=t=0
            for (bb,tid,rep),v in keys.items():
                if bb!=b: continue
                x=v.get(arm); p=v.get(base); ap=bool(x and x.get('passed')); bp=bool(p and p.get('passed'))
                if ap and bp:
                    r=float(x['harness_wall_s'])/float(p['harness_wall_s'])
                    if r>1.000001: w+=1
                    elif r<0.999999: l+=1
                    else: t+=1
                elif bp: w+=1
                elif ap: l+=1
                else: t+=1
            bank_metrics[b]={'n_pairs_both_pass':len(vs),'sota_win':w,'challenger_win':l,'tie':t,'challenger_win_rate':round(l/(w+l+t),4) if (w+l+t) else None,'conditional_gm':round(gm_b,3) if gm_b else None}
        domain_metrics={}
        for c in cats:
            vs=bydom.get(c,[]); gm_c=math.exp(sum(math.log(x) for x in vs)/len(vs)) if vs else None
            w=l=t=0
            for (b,tid,rep),v in keys.items():
                x=v.get(arm); p=v.get(base)
                if x is None or not x.get('category')==c: continue
                ap=bool(x.get('passed')); bp=bool(p and p.get('passed'))
                if ap and bp:
                    r=float(x['harness_wall_s'])/float(p['harness_wall_s'])
                    if r>1.000001: w+=1
                    elif r<0.999999: l+=1
                    else: t+=1
                elif bp: w+=1
                elif ap: l+=1
                else: t+=1
            domain_metrics[c]={'n_both_pass':len(vs),'sota_win':w,'challenger_win':l,'tie':t,'challenger_win_rate':round(l/(w+l+t),4) if (w+l+t) else None,'conditional_gm':round(gm_c,3) if gm_c else None}
        out['pairwise'][arm]={'n_pairs_both_pass':len(pairs),'sota_win':sw,'challenger_win':ch,'tie':ti,'sota_only_pass':sota_only,'challenger_only_pass':ch_only,'both_fail':both_fail,'challenger_win_rate':round(ch/(sw+ch+ti),4) if (sw+ch+ti) else None,'conditional_gm':round(gm,3) if gm else None,'conditional_ci95':ci,'sign_p':binom_p(sw,ch),'by_bank':bank_metrics,'by_domain':domain_metrics}
    # rank stability by bank using mean rank per arm (lower=better); all arms (mean rank over bank-task-rep with passed times)
    run_ranks={}
    for b in banks:
        rr=collections.defaultdict(list)
        for (bb,tid,rep),v in keys.items():
            if bb!=b: continue
            vals=[]
            for a in ARMS:
                x=v.get(a)
                if x and x.get('passed') and x.get('harness_wall_s') is not None: vals.append((float(x['harness_wall_s']),a))
            for rank,(w,a) in enumerate(sorted(vals),1): rr[a].append(rank)
        run_ranks[b]={a:round(statistics.mean(rr[a]),3) if rr[a] else None for a in ARMS}
    out['rank_stability']['bank_mean_ranks']=run_ranks
    # rank order per bank (only arms present)
    rank_orders={b:sorted([a for a in ARMS if run_ranks[b].get(a) is not None], key=lambda a:run_ranks[b][a]) for b in banks}
    out['rank_stability']['bank_rank_orders']=rank_orders
    # kendall tau between bank rankings
    def kendall(a,b):
        common=[x for x in a if x in b]; n=len(common); c=d=0
        for i in range(n):
            for j in range(i+1,n):
                x1=a.index(common[i])-a.index(common[j]); y1=b.index(common[i])-b.index(common[j])
                if x1*y1>0: c+=1
                elif x1*y1<0: d+=1
        return round((c-d)/(c+d),3) if c+d else None
    out['rank_stability']['kendall_tau']={f'{banks[i]}-{banks[j]}':kendall(rank_orders[banks[i]],rank_orders[banks[j]]) for i in range(len(banks)) for j in range(i+1,len(banks))}
    out['rank_stability']['rank_ranges']={a:(min([run_ranks[b][a] for b in banks if run_ranks[b].get(a) is not None]) if any(run_ranks[b].get(a) is not None for b in banks) else None, max([run_ranks[b][a] for b in banks if run_ranks[b].get(a) is not None]) if any(run_ranks[b].get(a) is not None for b in banks) else None) for a in ARMS}
    # additional bank-balanced / rank-stability / reversal summaries
    bank_ranks=out['rank_stability']['bank_mean_ranks']
    rank_orders=out['rank_stability']['bank_rank_orders']
    out['rank_stability']['bank_mean_rank_across_banks']={a: round(sum(bank_ranks[b][a] for b in banks if bank_ranks[b].get(a) is not None)/len([b for b in banks if bank_ranks[b].get(a) is not None]),3) if any(bank_ranks[b].get(a) is not None for b in banks) else None for a in ARMS}
    out['rank_stability']['first_place_banks']={a:[b for b in banks if rank_orders[b] and rank_orders[b][0]==a] for a in ARMS}
    # leave-one-bank-out mean ranks/orders
    loo={}
    for ex in banks:
        rr=collections.defaultdict(list)
        for b in banks:
            if b==ex: continue
            for (bb,tid,rep),v in keys.items():
                if bb!=b: continue
                vals=[]
                for a in ARMS:
                    x=v.get(a)
                    if x and x.get('passed') and x.get('harness_wall_s') is not None: vals.append((float(x['harness_wall_s']),a))
                for rank,(w,a) in enumerate(sorted(vals),1): rr[a].append(rank)
        means={a:round(statistics.mean(rr[a]),3) if rr[a] else None for a in ARMS}
        order=sorted([a for a in ARMS if means[a] is not None], key=lambda a:means[a])
        loo[ex]={'mean_ranks':means,'order':order}
    out['rank_stability']['leave_one_bank_out']=loo
    # domain-level reversals / bank-level reversals vs pi
    rev={'by_bank':{},'by_domain':{}}
    for a,p in out['pairwise'].items():
        rev['by_bank'][a]={b: {'conditional_gm':p['by_bank'][b]['conditional_gm'], 'challenger_win_rate':p['by_bank'][b]['challenger_win_rate'], 'challenger_faster_cond': (p['by_bank'][b]['conditional_gm'] is not None and p['by_bank'][b]['conditional_gm']<1), 'challenger_delivery_better': (p['by_bank'][b]['challenger_win_rate'] is not None and p['by_bank'][b]['challenger_win_rate']>0.5)} for b in banks}
        rev['by_domain'][a]={c: {'conditional_gm':p['by_domain'][c]['conditional_gm'], 'challenger_win_rate':p['by_domain'][c]['challenger_win_rate'], 'challenger_faster_cond': (p['by_domain'][c]['conditional_gm'] is not None and p['by_domain'][c]['conditional_gm']<1), 'challenger_delivery_better': (p['by_domain'][c]['challenger_win_rate'] is not None and p['by_domain'][c]['challenger_win_rate']>0.5)} for c in cats}
    out['reversals']=rev
    # SOTA decision flags (baseline pi)
    sota={'baseline':base,'reliability_threshold_wilson95_lower':0.95,'arms':{}}
    for a in ARMS:
        o=out['overall'][a]; reliable=o['wilson95'][0]>=0.95
        if a==base: sota['arms'][a]={'reliable':reliable,'role':'baseline'}; continue
        p=out['pairwise'][a]
        beats_delivery=bool(p['challenger_win_rate'] is not None and p['challenger_win_rate']>0.5)
        faster_cond=bool(p['conditional_gm'] is not None and p['conditional_ci95'][1] is not None and p['conditional_ci95'][1]<1)
        bank_cond_reversals=[b for b in banks if p['by_bank'][b]['conditional_gm'] is not None and p['by_bank'][b]['conditional_gm']<1]
        dom_cond_reversals=[c for c in cats if p['by_domain'][c]['conditional_gm'] is not None and p['by_domain'][c]['conditional_gm']<1]
        bank_deliv_reversals=[b for b in banks if p['by_bank'][b]['challenger_win_rate'] is not None and p['by_bank'][b]['challenger_win_rate']>0.5]
        dom_deliv_reversals=[c for c in cats if p['by_domain'][c]['challenger_win_rate'] is not None and p['by_domain'][c]['challenger_win_rate']>0.5]
        sota['arms'][a]={'reliable':reliable,'delivery_vs_pi_win_rate':p['challenger_win_rate'],'beats_pi_delivery':beats_delivery,'conditional_gm':p['conditional_gm'],'conditional_ci95':p['conditional_ci95'],'faster_than_pi_conditional_significant':faster_cond,'bank_conditional_faster':bank_cond_reversals,'domain_conditional_faster':dom_cond_reversals,'bank_delivery_better':bank_deliv_reversals,'domain_delivery_better':dom_deliv_reversals}
    out['sota_decision']=sota
    # failures
    for x in rows:
        if not x.get('passed'):
            out['failures'].append({k:x.get(k) for k in ['_bank','_rep','arm','task_id','category','quality_score','reasons','timed_out','run_error','verify_error','harness_wall_s']})
    return out
if __name__=='__main__':
    reps=[int(x) for x in sys.argv[1:]] or [1]
    res=analyze(reps)
    out=ROOT/'comparison.json'
    out.write_text(json.dumps(res,ensure_ascii=False,indent=1)+'\n')
    print('rows',res.get('n_rows'),'banks',res.get('banks'),'reps',res.get('reps'))
    for a in ARMS:
        o=res['overall'][a]; print(a,'passed',o['passed'],'/',o['n'],'rate',o['pass_rate'],'wilson',o['wilson95'],'timeouts',o['timeouts'])
    for a,p in res['pairwise'].items():
        print('pair',a,'delivery W/T/L',p['sota_win'],p['tie'],p['challenger_win'],'winrate',p['challenger_win_rate'],'condGM',p['conditional_gm'],'CI',p['conditional_ci95'],'p',p['sign_p'])
    print('rank orders',res['rank_stability']['bank_rank_orders'])
    print('kendall',res['rank_stability']['kendall_tau'])
