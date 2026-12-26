"""Public metadata collector. Only accepts canonical public post URLs.
No browser cookies, no login, no article bodies or author data in output.
Usage: python collector.py input.json checks.jsonl
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
import requests,time,re,hashlib,json,datetime,sys
HOST='https://www.nowcoder.com'
UA='CaseUpIndex/1.1'
TARGETS=dict(zip('字节跳动 美团 阿里 腾讯 京东 拼多多 小红书 滴滴 快手 百度'.split(),[60,40,40,40,30,30,30,30,30,30]))
ROLE=r'数据分析|数分|商业分析|商分|经营分析|策略分析|数据科学|数据运营|商业智能|增长分析|数据策略|分析师|用户分析|业务分析|\bda\b|\bba\b'
SKILLS={'复购':'复购|回购','留存':'留存|次留','实验':'实验|abtest|a/b|显著性|假设检验|p值|置信区间','统计':'概率|期望|方差|贝叶斯|正态|分布|回归','漏斗':'漏斗|转化率|转化路径','用户增长':'用户增长|活跃|拉新|日活|dau|mau|月活','异动归因':'异动|下降|下滑|涨跌|波动|归因|突然|暴跌','窗口函数':'窗口函数|开窗|rank\\(|row_number|lag\\(','连续行为':'连续|连登','排名':'排名|top\\s*\\d|前[三五十两]|排序','分群':'分层|画像|分群|rfm','订单':'订单|下单|购买','定价':'定价|价格|涨价','利润':'利润|毛利|成本','成交额':'gmv|销售额|交易额','补贴':'补贴|发券|优惠券|促销','市场估算':'估算|估计.*多少|费米|市场规模','内容':'曝光|播放|时长|点击|推荐','指标':'指标|衡量|评估|看板','SQL':'sql|手撕|联表|join','建模':'机器学习|决策树|随机森林|聚类|模型|xgboost','清洗':'数据清洗|重复值|缺失值|异常值|去重','项目复盘':'项目|实习经历|简历'}
class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag=None
        self.depth=0
        self.values=[]
        self.desc=''
        self.title=''
        self.intitle=False
        self.closed_body=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='title':self.intitle=True
        if a.get('name')=='description':self.desc=a.get('content','')
        classes=set((a.get('class') or '').split())
        if 'comment-content-box' in classes or 'feed-interaction-data' in classes:self.closed_body=True
        if not self.closed_body and not self.tag and not self.values and {'nc-slate-editor-content','feed-text','nc-post-content'} & set((a.get('class') or '').split()):self.tag=tag
        if tag==self.tag:self.depth+=1
    def handle_endtag(self,tag):
        if tag=='title':self.intitle=False
        if tag==self.tag:
            self.depth-=1
            if self.depth==0:self.tag=None
    def handle_data(self,s):
        if self.intitle:self.title+=s
        if self.depth:self.values.append(s)
def valid_url(url):
    return bool(re.fullmatch(re.escape(HOST)+r'/(discuss/\d{10,24}|feed/main/detail/[a-f0-9]{32})',url))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
def extract(company,html):
    p=Body();p.feed(html)
    title=p.title.split('_牛客')[0]
    content=' '.join(p.values).strip()
    raw=content if len(content)>40 else p.desc.split('_牛客')[0]
    clean=re.sub(r'\W+','',raw.lower())
    alias={'字节跳动':'字节|抖音|头条','拼多多':'拼多多|pdd','阿里':'阿里|淘宝|天猫|淘天|蚂蚁','小红书':'小红书|小红薯|xhs','百度':'百度|度小满'}.get(company,company)
    if not re.search(alias,title,re.I) or not re.search(ROLE,title,re.I):return dict(reason='岗位或公司不符')
    if len(clean)<40 or re.search('求问|求助|求捞|内推|求面经|求个|有人|咨询|进度|答疑|招聘|求职信|求分享|有没有|求职辅导|面试辅导|面试资料|笔试通知|求职记录|资料包|避雷|备考指南',title):return dict(reason='内容不足或非题帖')
    if not re.search(r'面试|面经|[一二三初终]面|笔试|业务面|hr面|技术面|面了',title+raw[:150],re.I):return dict(reason='缺少面试标识')
    skills=[k for k,v in SKILLS.items() if re.search(v,raw,re.I)]
    if not set(skills)-{'项目复盘'}:return dict(reason='无具体考点')
    fp=sorted({digest(clean[i:i+9])[:10] for i in range(0,len(clean)-8)})[:48]
    return dict(role='BA' if re.search('商业分析|商分|经营分析|策略分析|商业智能|业务分析|\\bba\\b',title,re.I) else 'DA',skills=skills,fp=fp,sha=digest(clean),evidence='公开正文' if len(content)>40 else '公开摘要',kind='笔试' if '笔试' in title and not re.search('面试|面经|一面',title) else '面经')
def crawl(inp,out):
    queue=json.loads(Path(inp).read_text('utf-8-sig'))
    log=Path(out)
    seen={json.loads(x)['url'] for x in log.read_text('utf8').splitlines()} if log.exists() else set()
    with requests.Session() as session:
        session.headers.update({'User-Agent':UA})
        def get(url):
            session.cookies.clear()
            return session.get(url,timeout=10,allow_redirects=False)
        r=get(HOST+'/robots.txt')
        if r.status_code!=200:raise RuntimeError('robots unavailable')
        rules=RobotFileParser();rules.parse(r.content.decode().splitlines())
        err=0
        with log.open('a',encoding='utf8') as f:
            for company,url in queue:
                if Path('pause5.flag').exists():break
                if company not in TARGETS or url in seen or not valid_url(url) or not rules.can_fetch(UA,url):continue
                time.sleep(max(1.1,rules.crawl_delay(UA) or 0))
                try:
                    r=get(url)
                    if r.status_code in (401,403,429) or '安全验证' in r.content[:2500].decode('utf8','ignore'):break
                    if r.status_code>=500:raise requests.RequestException()
                    row=extract(company,r.content.decode('utf8','replace')) if r.status_code==200 else dict(reason='HTTP '+str(r.status_code))
                    err=0
                except requests.RequestException:
                    err+=1
                    if err>=3:break
                    continue
                row.update(company=company,url=url,checked=datetime.date.today().isoformat())
                f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
                seen.add(url)
    print(len(seen))
if __name__=='__main__':crawl(*sys.argv[1:])
