"""Generate reproducible analytical panels. Each row aggregates a matched time window."""
import json
from pathlib import Path
import duckdb
from decimal import Decimal as D
ROOT=Path(__file__).resolve().parent
def fmt(x):return format(D(str(x)).normalize(),'f')
def build():
    sql=[];cases=[]
    with duckdb.connect() as db:
        for i,s in enumerate(json.loads((ROOT/'scenarios.json').read_text('utf8'))):
            k=i+8
            t='panel'+str(k)
            a,b=s['high'],s['low']
            m=s['metric'];den=s['den']
            rate=m.endswith('率')
            factor=100 if rate else 1
            unit='%' if rate else {'同店销售额':'元','人均时长':'分钟','连带件数':'件','人均停留':'秒','每万单无房数':'次','千次展现收入':'元','户均用量':'GB'}[m]
            u='个百分点' if rate else unit
            base=D(str(s['base']));delta=D(str(s['delta']))
            # Effects differ by group.
            # High and low strata have a pre-existing level difference.
            share=D([4,5,6][i%3])/10
            weight=D([8,9,7,10,8,9,7][i%7])/10
            drift=delta*D('0.1')
            values=[]
            for w in [0,1]:
                for j,segment in enumerate([a,b]):
                    size=share if j==0 else 1-share
                    part=weight if j==0 else 1-weight
                    # Identical mix in both periods; matching strata removes the level gap.
                    for h,stratum in enumerate(['常规','特殊']):
                        n=int(100000*size*(D('.6') if h==0 else D('.4')))
                        value=base+drift*(2 if h==0 else -3)+delta*part/size*w
                        y=(value*n/factor).quantize(D('.00001'))
                        values.append(f"({w},'{segment}','{stratum}',{n},{fmt(y)})")
            script=f"create table {t} as select * from (values"+','.join(values)+") t(w,segment,stratum,n,y);"
            db.execute(script);sql.append(script)
            views=[]
            def view(label,sel,columns):
                qid='Q'+str(15+i*3+len(views))
                vals=db.execute(sel).fetchall()
                views.append(dict(id=qid,prompt=label,columns=columns,sql=sel,expected=vals))
                return qid
            expr=f'round({factor}*sum(y)/sum(n),4)'
            A=view('总体口径与规模',f'select w,sum(n),{expr} from {t} group by w order by w',['期',den,m+' ('+unit+')'])
            B=view('分组表现及权重',f'select segment,w,sum(n),{expr} from {t} group by segment,w order by segment,w',['组','期',den,m+' ('+unit+')'])
            C=view('核对分层后的变化',f'select stratum,segment,w,n,round({factor}*y/n,4) from {t} order by stratum,segment,w',['层','组','期',den,m+' ('+unit+')'])
            total=views[0]['expected']
            assert all(abs(float(r[-1])-float(base+delta*r[0]))<.0001 for r in total)
            end=fmt(base+delta);amount=fmt(abs(delta));impact=fmt(abs(delta)*weight);portion=fmt(weight*100)
            move='上升' if delta>0 else '下降'
            hint=f"w 为基期 0、本期 1。segment 为业务组，stratum 为{ s['noise'] }对应的常规/特殊层。n 是{den}，y 是指标分子，{m}按 {factor} × Σy / Σn 计算，单位为{unit}。"
            prompt=f"模拟 · {s['title']}。团队报告{s['change'].replace('点','个百分点')}。如何判断主要影响来自哪里？请查数后说明证据、局限和验证计划。"
            if k==14:prompt=prompt.replace('同店销售额','同店店均销售额')
            if k==15:prompt=prompt.replace('连带率','平均每单件数')
            if k==29:prompt=prompt.replace('大客户用量','大客户户均用量')
            ans=(f"{A} 按两期相同口径和{den}为分母，{m}从基期{fmt(base)}{unit}到本期{end}{unit}，{move}{amount}{u}。"
                 f"{B} 拆分组内变化与权重，{a}占比{fmt(share*100)}%不变，对总体变化贡献{impact}{u}，解释{portion}%，其余来自{b}。"
                 f"{C} 控制{ s['noise'] }分层后，{a}变化仍更大。支持这一假设：{s['hypothesis']}，但不能证明因果。"
                 f"建议{s['action']}。先做随机对照实验，监测主指标与护栏，恶化则回滚。")
            if k==9:ans=ans.replace('新版App应降、旧版应平，疑支付组件故障','新版比旧版下降更多，优先查支付组件')
            rubric=[['基期|两期','分母|口径',den+'|'+m],['权重|占比','组内|分组',a],[a,'分层|控制|对照','因果|假设|不能证明'],[[A,'基期|从',fmt(base)],[A,'本期|到',end],[B,'贡献|解释',impact+'|'+portion+'%']],s['act']+'|'+s['guard']]
            cases.append(dict(id='C'+str(k),title=s['title']+' · '+m,tables=t,prompt=prompt,hint=hint,related=s['sql'],questions=views,answer=ans,followup=f"如何排除{s['noise']}，并验证{a}与{b}的差异？",rubric=rubric))
    (ROOT/'case5.sql').write_text('\n'.join(sql),encoding='utf8')
    (ROOT/'case5.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2,default=float),encoding='utf8')
if __name__=='__main__':build()
