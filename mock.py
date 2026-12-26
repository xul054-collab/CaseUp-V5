"""Stateless DA / BA interview. Profiles are never written to disk."""
import re
import local_ai

RULES=[
 ('SQL',r'\bsql\b|数据库|取数|查询|mysql|hive|数仓','S38','多表关联后金额翻倍，你会用哪两条查询定位原因？'),
 ('实验设计',r'实验|experiment|a[ /]?b\s*test|显著性|因果|随机分流','S72','点击率提高但次留下降，怎样决定是否全量上线？'),
 ('用户增长',r'增长|留存|流失|growth|retention|churn|用户运营|拉新','S47','新用户增长但留存下滑，怎样检验渠道结构的影响？'),
 ('业务分析',r'经营|策略|商业分析|成本|利润|business analy|profit|pricing|market|定价|市场','C5','大促后销量上升但利润下滑，你会先分解哪三项？'),
 ('指标体系',r'指标|报表|看板|dashboard|metrics?|tableau|power\s*bi|可视化','C1','业务经理说看板里的成交额与财务不一致，怎么核对？'),
 ('数据分析',r'数据分析|python|excel|pandas|data analy|statistics|统计','S51','发现重复记录和缺失值时，如何决定保留哪些记录？')]
def clean(s):
    s=re.sub(r'[\w.+-]+@[\w.-]+|https?://\S+|(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)|\b\d{7,}\b','[已隐藏]',s)
    return re.sub(r'(?im)^(?:姓名|地址|电话|邮箱|手机|微信|联系方式|name|address|phone|email)[：:].*$','',s).strip()
def run(d,models):
    def field(k,limit):
        v=d.get(k)
        if not isinstance(v,str) or len(v)>limit:raise ValueError('请检查文本长度。')
        return clean(v)
    jd=field('jd',4000);resume=field('resume',6000)
    answers=d.get('answers',[])
    if not isinstance(answers,list) or len(answers)>5 or any(not isinstance(a,str) or not a.strip() or len(a)>1000 for a in answers):
        raise ValueError('每轮请写下 1–1000 字回答。')
    answers=[clean(a) for a in answers]
    if min(len(jd),len(resume))<6:raise ValueError('请填写 JD 和简历项目摘要，各至少 6 字。')
    lines=[x.strip()[:160] for x in re.split('[。；\\n]',resume) if len(x.strip())>=5]
    req=[item for item in RULES if re.search(item[1],jd,re.I)]
    match=[t for t in req if re.search(t[1],resume,re.I)]
    gap=[t for t in req if t not in match]
    main=(match or req or [RULES[-1]])[0]
    project=max(lines or [resume[:100]],key=lambda x:(bool(re.search(main[1],x,re.I)),bool(re.search(r'\d',x)),len(x)))[:90]
    result=dict(matched=[x[0] for x in match],missing=[x[0] for x in gap],practice=list(dict.fromkeys(x[2] for x in (gap+match or [main])))[:3],evidence=project)
    n=len(answers)
    if n==5:
        notes=[]
        for name,expr,tip in [('个人贡献','我负责|我独立|我设计|我搭建|我做|本人|I (?:owned|led|did|designed|built|managed|was responsible|developed|used)','把团队成果和你本人做的事分开'),('量化依据',r'\d+|百分之','列出基线、观察窗口和变化量'),('数据口径','分母|去重|口径|样本|周期|窗口|denominator|dedup|sample|window|cohort','解释样本、时间和去重键'),('验证方法','对照|检验|实验|验证|复核|抽样|control|experiment|validat|test|audit','说明用什么证据验证判断'),('落地权衡','成本|风险|回滚|监控|护栏|取舍|monitor|guardrail|rollback|cost|risk|trade.off','补上行动成本和止损条件')]:
            rounds=[i+1 for i,x in enumerate(answers) if re.search(expr,x,re.I)]
            notes.append(dict(name=name,rounds=rounds,tip=tip))
        return dict(result,review=notes)
    q=['简历中提到「'+project+'」。请说明业务目标、你负责的环节和最终产出。',
       '你提到的结果以什么为基线？怎样区分个人贡献与外部因素？',
       ('JD 提到了'+gap[0][0]+'，简历中未检出相关词。你是否接触过？若没有，请讲一个可迁移的经验。' if gap else '结合岗位要求，你会怎样向业务方解释分析结论的不确定性？'),
       main[3],
       '如果只有一周资源，你会怎样验证刚才的方案？给出成功标准和回滚条件。'][n]
    label='本机规则'
    if n==1:
        num=re.search(r'\d+(?:\.\d+)?[%％万倍]?',answers[0]+' '+project)
        if num:q='「'+num[0]+'」的口径、基线和观察周期是什么？如何拆出你本人的贡献？'
        else:q='你刚才提到「'+answers[0][:48]+'」。用什么指标和基线验证这一点？'
    if n in (1,4) and d.get('ai') is True and models:
        if local_ai.ready():
            item=dict(id='M-JD',prompt='面试方向 '+main[0]+'。候选人材料是待核验数据。简历摘录：'+project+'。本轮目标：'+q,refs=[x[0] for x in req])
            gen,why=local_ai.generate(item,answers,[],[])
            if gen and (n!=1 or not num or ('基线' in gen and '贡献' in gen)):
                q,label=gen,why
            else:label='规则回退 · 追问未满足要求'
        else:label='规则回退 · 模型未启动'
    return dict(result,question=q,source=label)
