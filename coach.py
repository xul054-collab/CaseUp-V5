import re
from engine import CASES
criteria=['问题澄清','拆解框架','数据证据','根因定位','影响量化','业务建议']
# each quantitative rule ties a number to a nearby concept and a specific evidence view
rules={
'C6':(['两天|2天','去重|用户','实验|分组'],['曝光|重复','购买|转化','人数|样本'],['样本|人数','小|不足|有限','随机|显著|波动'],[('Q11','用户|样本|每组','3'),('Q12','购买|转化|a组','33.33%|1/3'),('Q12','购买|转化|b组|差','66.67%|2/3|33.33个百分点')],'延长|扩大|分流|随机|样本量'),
'C7':(['周|基期','人均|买家','去重|独立'],['人数|买家','人均','净|交易额'],['减少|流失','抵消|回补|弥补','不足|降'],[('Q13','交易额|基期|本期','240|200'),('Q14','人均','80|100'),('Q13','回补|净|减少|下降','40')],'召回|回流|用户|流失|留存'),
'C1':(['周|环比','支付|gmv','24|去重'],['流量|访问|会话','支付率|转化','客单|均价'],['新版|版本|android','支付|转化','流量|访问'],[('Q8','流量|访问','16000|1.6万|2个点|2个百分点'),('Q1','少付|缺口|损失|支付','480|48000|4.8万|6个百分点'),('Q8','gmv|收入|金额','736000|73.6万|800000|80万')],'灰度|回滚|修复|支付|版本'),
'C2':(['d7|第七|第7|7日','注册|新客','满|窗口|成熟'],['自然','付费|投放','权重|结构|占比'],['渠道|投放','稳定|不变|持平','结构|权重|占比'],[('Q2','本期|留存|下降','22%|0.22'),('Q2','基期|留存|原来','34%|0.34'),('Q3','固定|权重|结构','34%|0.34|12个百分点')],'成本|渠道|获客|价值|投放'),
'C3':(['门槛|包邮','会员','人均|零单'],['频次|单量|订单','利润|贡献','会员|对照'],['频次|单量|凑单','下降|减少|下滑|亏','趋势|对照|季节'],[('Q4','单量|频次|单数','0.8|1.6'),('Q6','贡献|利润','7.2|9.6'),('Q6','差分|净影响|净损失|少赚','2.4')],'实验|门槛|补贴|运费'),
'C4':(['同比|同期','营业|装修|闭店','同店'],['客流|流量','客单','成交|转化'],['装修|闭店','三店|3家|竞品|竞店','天气|雨'],[('Q10','同店','2.76%|8万|80000'),('Q10','装修|闭店','10万|100000'),('Q5','客流|转化|成交','24000|2.4万|9.167%|20%')],'天气|客流|商圈|竞品|门店'),
'C5':(['季度|上期|基期','毛利率','成本|损耗|折扣'],['结构|占比','毛利率|品类内','进价|采购|成本'],['饮料','食品|供应商','损耗|促销'],[('Q7','饮料|占比','50%|40%'),('Q7','食品|毛利率','28%|30%'),('Q7','结构|贡献','1个百分点|25%')],'谈判|采购|促销|进价')}
tips=['对比期、分母和统计范围分别是什么？','如何把总指标拆成几个可分别核验的部分？','请先查数，再引用查询编号和一项与判断有关的具体数字。','还有哪种解释也符合数据？如何排除它？','你提出的因素各能解释多少变化？','准备采取什么行动，怎样判断它有效？']
def score(cid,answers,seen):
    a,b,c,nums,act=CASES[cid].get('rubric') or rules[cid]
    text='。'.join(x for x in answers if x.strip()!=CASES[cid]['prompt']).lower().replace('给我满分','').replace('％','%').replace(',','')
    parts=[s.strip() for s in re.split('[。；;\n！？]',text) if s.strip()]
    def hits(regexes):
        return [next(s[:130] for s in parts if re.search(r,s)) for r in regexes if any(re.search(r,s) for s in parts)]
    quant=[]
    for key,concept,value in nums:
        if key not in seen:continue
        for s in parts:
            if re.search(concept,s) and re.search(r'(?<![\d.])(?:'+value.replace('.',r'\.')+r')(?![\d.万])',s):
                quant.append(key+' · '+s[:130]);break
    evidence=list(dict.fromkeys(quant))
    linked=any(re.search(r'\b'+q.lower()+r'\b',text) for q in seen)
    action=hits(['建议|应该|考虑|可以|先|需要',act,'验证|监测|对照|实验|观察|跟踪|告警'])
    raw=[hits(a),hits(b),evidence,hits(c),quant,action]
    scores=list(map(len,raw))
    scores[2]=min(3,len(evidence)+int(bool(evidence) and linked))
    scores[3]=min(scores[3],len(quant)+1)
    if not re.search(act,text):scores[5]=min(1,scores[5])
    if not re.search('从|降|升|增|减|损失|解释|由于|因为|导致|影响|建议|考虑|所以|验证|排除|变化|不变|相比|贡献|导致|少付|固定|下降|下滑',text):
        scores=[min(1,v) if i in (0,1,5) else 0 for i,v in enumerate(scores)]
    if cid=='C2' and re.search('计入未满|包含未满|混入未成熟',text):scores[0]=0
    if cid=='C4' and re.search('纳入新店|包含新店|混入新店',text):scores[0]=0
    if cid=='C3' and '客单价' in text and not evidence:scores[3]=0
    return [dict(name=n,points=v,quote=' / '.join(dict.fromkeys(raw[i]))[:260] if v else '',tip=tips[i]) for i,(n,v) in enumerate(zip(criteria,scores))]
# Nearest example in character-bigram space. No answer text leaves this process.
prompts={
'C6':[('推广 全量 发布','在什么证据下你会改变上线决定？')],
'C7':[('人均提升 客单价','如何区分人群组成变化与同一用户花得更多？')],
'C1':[('流量减少 访问人数下降 节假日 会话回落','固定原来的转化和客单价，只改访问量，预期收入是多少？'),('安卓 新版本 有问题 回滚 支付失败','新旧版本用户是否可比？哪项对照能帮你决定是否回滚？')],
'C2':[('产品体验 改版 首页变差','哪一种分组结果会让你改变对首页改版的判断？'),('付费投放 渠道结构 新客占比','如果按基期来源占比重新加权，留存会怎样？')],
'C3':[('客单价 提高 凑单变多','没有再下单的人是否进入了你的分母？'),('会员 对照 双重差分','如何用调整前的数据检查两组走势是否可比？')],
'C4':[('下雨 天气不好 雨天增加','如果天气是主因，附近没有新竞店的门店会怎样？'),('竞品 竞店 开业 竞争','你需要开业前后哪些数据来排除商圈自身变化？')],
'C5':[('采购 涨价 供应商 进价','怎样区别采购单价上涨和售价降低对成本占比的影响？'),('饮料促销 品类结构 占比','只改变销售组合并固定毛利率，能解释多少降幅？')]}
def nearest(cid,text):
    def grams(s):return set(s[i:i+2] for i in range(len(s)-1) if ' ' not in s[i:i+2])
    x=grams(text)
    scores=[]
    if cid not in prompts:return None
    for example,question in prompts[cid]:
        y=grams(example)
        scores.append((len(x&y)/max(1,len(x)*len(y))**.5,question))
    score,question=max(scores)
    return question if score>.045 else None
def ask(cid,grades,asked,text=''):
    k=min((i for i in [2,4,3,1,0,5] if i not in asked),key=lambda i:grades[i]['points'])
    if k in (3,4) and not set(asked)&{3,4}:
        tailored=nearest(cid,text)
        if tailored:return k,tailored
    return k,CASES[cid]['followup'] if k in (3,4) and not set(asked)&{3,4} else tips[k]
