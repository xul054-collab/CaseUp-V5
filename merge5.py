"""Idempotent metadata merge. Pass one or more JSONL logs as arguments."""
import json,sys,re
from pathlib import Path
from collections import Counter
from collector import TARGETS,valid_url,digest
base=Path(__file__).resolve().parent
links={'面试问答':'S38 C1','统计':'C6 S72','用户增长':'S53 C2','实验':'S67 S72 C6','SQL':'S38 S54','漏斗':'S61 C1','排名':'S40 S86','窗口函数':'S81 S89','复购':'S29 S22','连续行为':'S48 S49','异动归因':'C1 C14','补贴':'C3 S36','市场估算':'C7 S19','成交额':'S32 C8','利润':'S26 C5','分群':'S9 S54','内容':'S30 C17','留存':'S47 C2','订单':'S38 S39','建模':'S9 C6','定价':'C23 C29','指标':'S90 C1','清洗':'S51 S67','项目复盘':'C6'}
excluded=set(json.loads((base/'exclude5.json').read_text('utf8')))
def combine(rows,old):
    previous={x['url']:x for x in old if x['url'] not in excluded and not x['id'].startswith('V5-')}
    fixed=[x for x in previous.values() if x['type']!='社区面经']
    chosen={};seen={};fps=[]
    counts=Counter()
    rows.sort(key=lambda x:(x['url'] not in previous,x.get('evidence')!='公开正文',x['url']))
    for r in rows:
        if r['url'] in excluded or r.get('reason') or not r.get('skills'):continue
        url=r['url']
        if not (valid_url(url) or re.fullmatch(r'https://mianjingku\.com/mianjing/[\w-]+/[a-z0-9]+|https://www\.sohu\.com/a/\d+_\d+',url)):raise ValueError('invalid URL')
        fp=set(r['fp'])
        if url in chosen or r.get('origin') in chosen or r['sha'] in seen or (fp and any(len(fp & prev)>=.65*min(len(fp),len(prev)) for prev in fps)):
            counts['duplicates']+=1;continue
        if fp:fps.append(fp)
        seen[r['sha']]=url
        c=r['company']
        if c not in TARGETS:continue
        skills=[x for x in r['skills'] if x in links]
        tags=list(dict.fromkeys(t for k in skills for t in links[k].split()))[:3]
        if not tags:continue
        platform='牛客' if valid_url(url) else '面经库' if 'mianjingku.com' in url else '搜狐'
        typ={'笔试':'社区笔试','面经':'社区面经','题型汇编':'题型汇编'}[r['kind']]
        oldrow=previous.get(url,{})
        row=dict(id=oldrow.get('id','V5-'+digest(url)[:10]),company=c,platform=platform,checked=r['checked'],url=url,
                 topic=oldrow.get('topic',r['role']+' · '+' / '.join(skills[:4])),type=typ,
                 tags=oldrow.get('tags',' '.join(tags)),skills=skills,role=r['role'],status=r['evidence']+' · 考点匹配')
        if oldrow.get('drill'):row['drill']=oldrow['drill']
        chosen[url]=row
    # Preserve previously curated drills that were missed by the automated filter.
    for url,r in previous.items():
        if r['type']=='社区面经' and url not in chosen and url not in {x['url'] for x in rows if x.get('skills')}:
            chosen[url]=r
    out=list(chosen.values())+fixed
    assert len({x['id'] for x in out})==len(out)==len({x['url'] for x in out})
    print('dedup',counts['duplicates'],'index',len(out),'interviews',sum(r['type']=='社区面经' for r in out))
    print(Counter(r['company'] for r in out if r['type']=='社区面经'))
    print(Counter(r['status'] for r in out if r['type']=='社区面经'))
    return out
if __name__=='__main__':
    rows=[json.loads(line) for p in sys.argv[1:] for line in Path(p).read_text('utf-8-sig').splitlines() if line.strip()]
    rows+=json.loads((base/'articles5.json').read_text('utf8'))
    original=json.loads((base/'sources.json').read_text('utf8'))
    result=combine(rows,original)
    missing={r['url'] for r in original if r['url'] not in excluded and r['id'].startswith('V5-')}-{r['url'] for r in result}
    if missing:sys.exit('Incomplete input. Old V5 links preserved.')
    tmp=base/'sources.tmp'
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8')
    tmp.replace(base/'sources.json')
