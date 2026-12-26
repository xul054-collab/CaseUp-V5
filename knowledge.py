"""Offline index over public metadata and original prompts. No answer keys indexed."""
import re,math,unicodedata
from collections import Counter
from core import read
tracks=read('tracks.json')
by_id={r['id']:r for r in tracks}
aliases={'回头客':'复购','重复购买':'复购','二次购买':'复购','再购买':'复购','次留':'次日留存','次日回访':'次日留存','a/b测试':'实验','ab测试':'实验','a/b':'实验','abtest':'实验','交易额':'gmv','利润率':'毛利率','物流时效':'履约时效','次日达':'履约时效','准时率':'履约时效','pdd':'拼多多','mt':'美团','jd.com':'京东','阿里巴巴':'阿里','字节跳动':'字节','小红薯':'小红书','订单响应':'应答','流失召回':'召回'}
# English aliases are applied to queries only. Keep Chinese metadata and IDs stable.
def search_terms(s):
    translations={'byteDance':'字节跳动','meituan':'美团','alibaba':'阿里','tencent':'腾讯','pinduoduo':'拼多多','xiaohongshu':'小红书','didi':'滴滴','kuaishou':'快手','baidu':'百度','jd.com':'京东',
      'day-one retention':'次日留存','retention':'留存','repeat customers':'复购','repurchase':'复购','delivery':'履约','funnel':'漏斗','churn':'流失','growth':'增长','experiment':'实验','a/b testing':'实验','a/b test':'实验','conversion':'转化','revenue':'销售额','margin':'毛利率','profit':'利润','refund':'退款','orders':'订单','order':'订单','window functions':'窗口函数','segmentation':'分群','pricing':'定价','ranking':'排名','metrics':'指标'}
    for phrase,zh in translations.items():
        s=re.sub(r'(?<![a-z])'+re.escape(phrase)+r'(?![a-z])',zh,s,flags=re.I)
    return s
def norm(s):
    s=unicodedata.normalize('NFKC',s).lower().strip()
    for k,v in aliases.items():s=s.replace(k,v)
    return s
def terms(s):
    for token in re.findall(r'[\u4e00-\u9fff]+|[a-z]+\d*|\d+',s):
        if token.isascii() or len(token)==1:yield token
        else:
            for i in range(len(token)-1):yield token[i:i+2]
class Index:
    def __init__(self,topics):
        self.docs=[]
        self.df=Counter()
        sources=read('sources.json')
        english={**read('ui/sql.en.json'),**read('ui/cases.en.json')}
        refs={q['id']:set() for q in topics}
        for x in sources+tracks:
            for k in x['tags'].split():
                if k in refs:refs[k].add(x['company'])
        for x in sources:
            self.add(x['id'],'资料',x['topic'],x.get('drill','') or ' · '.join(x.get('skills',[])[4:]),[x['company']],x['tags'],' '.join([x['platform'],x['type'],x.get('role',''),*x.get('skills',[])]))
        for x in tracks:self.add(x['id'],'口述',x['title'],x['prompt'],[x['company']],x['tags'],x['keyword']+' '+english.get(x['title'],''))
        for q in topics:
            k=q['id']
            self.add(k,'SQL' if k.startswith('S') else 'Case',q['title'],q['prompt'],sorted(refs[k]),k,english.get(q['title'],''))
    def add(self,k,kind,title,body,companies,tags,meta):
        name=norm(title)
        content=norm(' '.join((title,body,meta,tags,kind)))
        tf=Counter(terms(content))
        self.df.update(tf.keys())
        self.docs.append((dict(id=k,kind=kind,title=title,body=body,companies=companies,tags=tags),name,content,tf))
    def search(self,query='',company='',kind=''):
        q=norm(search_terms(query[:120]))
        for t in tracks:
            name=norm(t['company'])
            if name in q:
                if company and company!=t['company']:return []
                company=t['company']
                q=q.replace(name,'').strip()
                break
        words=set(terms(q))
        exact=re.fullmatch(r'(?:s|c|m)\d+|v3-\d+|r\d+',q)
        result=[]
        for doc,name,content,tf in self.docs:
            if company and company not in doc['companies'] or kind and kind!=doc['kind']:continue
            score=0
            if exact:
                if doc['id'].lower()==q:score=100
                elif q.upper() in doc['tags'].split():score=1
                else:continue
            elif q:
                hit=words & tf.keys()
                if (not hit or len(hit)<len(words)*.42) and q not in content:continue
                score=sum(math.log(1+len(self.docs)/self.df[w])*(2 if w in name else 1)*min(tf[w],2) for w in hit)
                if q in name:score+=20
                elif q in content:score+=6
            result.append((score,doc))
        return [doc for _,doc in sorted(result,key=lambda p:-p[0])]
    def related(self,mid,answer):
        t=by_id[mid]
        keywords={
            'M1':['次留','留存'],'M2':['门店','同店','线下零售'],
            'M3':['大促','毛利','贡献利润','补贴'],'M4':['履约','时效','配送','次日达'],
            'M5':['实验','显著性','分流'],'M6':['复购','发券'],
            'M7':['内容','曝光','笔记'],'M8':['供需','运力','司机','应答'],
            'M9':['搜索','点击','实验'],'M10':['直播','内容','留存']
        }[mid]
        primary=t['tags'].split()[0]
        sql=[d for d,_,_,_ in self.docs if d['id']==primary and t['company'] in d['companies']]
        matched=[]
        clues=set(terms(norm(answer)))
        for d,name,_,tf in self.docs:
            if d['kind']!='资料' or not d['body'] or t['company'] not in d['companies']:continue
            raw=norm(d['title']+' '+d['body'])
            hits=[norm(k) for k in keywords if norm(k) in raw]
            if hits:matched.append((sum(3 if k in name else 1 for k in hits)+len(clues & tf.keys()),d))
        return sql+[d for _,d in sorted(matched,key=lambda pair:-pair[0])[:2]]
