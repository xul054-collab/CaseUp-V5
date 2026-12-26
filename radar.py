from core import *
import re,datetime,concurrent.futures,threading,requests
from urllib.parse import urlparse
GH={'Flexport':'flexport','Airbnb':'airbnb','Stripe':'stripe','Databricks':'databricks','Dropbox':'dropbox','Reddit':'reddit','Duolingo':'duolingo','Pinterest':'pinterest'}
GH.update({'OKX':'okx','Discord':'discord','Roblox':'roblox','Coinbase':'coinbase','Tripadvisor':'tripadvisor','Lyft':'lyft','DoorDash':'doordashusa','Figma':'figma'})
ASHBY={'Notion':'Notion','OpenAI':'openai','Perplexity':'perplexity'}
SOURCES=['腾讯','美团','京东',*GH,*ASHBY,'Binance']
DEFAULT=dict(companies=SOURCES[:6],terms='数据分析,商业分析,经营分析,Data Analyst,Business Analyst,Analytics',cities='',exclude='',kind='不限',hour=7,enabled=True)
lock=threading.Lock()
def words(v):return list(dict.fromkeys(x.strip().lower() for x in re.split('[,，、;\n]',v) if x.strip()))
def validate(d):
    p={k:d.get(k,v) for k,v in DEFAULT.items()}
    if not isinstance(p['companies'],list) or not p['companies'] or not set(p['companies'])<=set(SOURCES):raise ValueError('至少选一家支持的公司')
    if not all(isinstance(p[k],str) and len(p[k])<=200 for k in ['terms','cities','exclude','kind']):raise ValueError('筛选词太长')
    if not 1<=len(words(p['terms']))<=12 or p['kind'] not in ['不限','实习','校招','社招']:raise ValueError('请填 1–12 个岗位词，选择招聘类型')
    p['enabled']=p['enabled'] is True
    p['hour']=int(p['hour'])
    if not 0<=p['hour']<=23:raise ValueError('时间无效')
    return p
def read_page(url,**params):
    # Read-only listings. Retry transient network errors once, never HTTP denials.
    try:return requests.post(url,**params)
    except (requests.exceptions.ConnectionError,requests.exceptions.Timeout):
        time.sleep(2)
        return requests.post(url,**params)
def fetch(name,p):
    found={}
    def add(key,title,city,url,detail):
        if not key or not title or urlparse(url).scheme!='https':raise ValueError('岗位格式异常')
        found[str(key)]=(title,city or '',url,' '.join((detail or '').split())[:1200])
    if name in ASHBY:
        r=requests.get('https://api.ashbyhq.com/posting-api/job-board/'+ASHBY[name],timeout=25)
        r.raise_for_status()
        for j in r.json()['jobs']:
            if not j.get('isListed',True):continue
            locations=[j.get('location')]+[v.get('location') for v in j.get('secondaryLocations') or []]
            add(j['id'],j['title'],' / '.join(filter(None,locations)),j['jobUrl'],j.get('descriptionPlain'))
    elif name=='Binance':
        r=requests.get('https://api.lever.co/v0/postings/binance?mode=json',timeout=20)
        r.raise_for_status()
        for j in r.json():
            add(j['id'],j['text'],j.get('categories',{}).get('location'),j['hostedUrl'],j.get('descriptionPlain'))
    elif name=='京东':
        for typ,label in [('present','校招'),('internship','实习')]:
            for page in range(12):
                r=read_page('https://campus.jd.com/api/wx/position/page?type='+typ,json=dict(pageSize=100,pageIndex=page,parameter=dict(positionName='',planIdList=[],positionDeptList=[],jobDirectionCodeList=[],workCityCodeList=[])),timeout=15)
                r.raise_for_status()
                body=r.json()['body']
                if not body['items']:raise ValueError('批次为空')
                for j in body['items']:
                    key=str(j['publishId'])
                    city='、'.join(sorted({v['workCity'].split('-')[-1] for v in j['requirementVoList'] if v.get('workCity')}))
                    add(typ+key,'【'+label+'】'+j['positionName'],city,'https://campus.jd.com/#/newDetails?publishId='+key,j.get('workContent'))
                if page*100+len(body['items'])>=body['totalNumber']:break
                time.sleep(.4)
            else:raise ValueError('分页过多')
    elif name=='美团':
        for page in range(1,21):
            r=read_page('https://zhaopin.meituan.com/api/official/job/getJobList',json=dict(page=dict(pageNo=page,pageSize=100),jobShareType='1',keywords='',jobType=[dict(code=x,subCode=[]) for x in ['1','2']]),timeout=15)
            r.raise_for_status()
            body=r.json()['data']
            if not body['list'] or int(body['page']['pageNo'])!=page:raise ValueError('分页不完整')
            for j in body['list']:
                label={'1':'校招','2':'实习'}.get(str(j['jobType']))
                if not label:continue
                key=str(j['jobUnionId'])
                city='、'.join(sorted({v['name'] for v in (j.get('cityList') or []) if v.get('name')}))
                add(key,'【'+label+'】'+j['name'],city,'https://zhaopin.meituan.com/web/position/detail?jobUnionId='+key+'&jobShareType=1&highlightType=campus',j.get('jobDuty'))
            if page>=int(body['page']['totalPage']):break
            time.sleep(.5)
        else:raise ValueError('分页过多')
    elif name=='腾讯':
        for term in words(p['terms']):
            offset=0
            for page in range(1,16):
                res=requests.get('https://careers.tencent.com/tencentcareer/api/post/Query',params=dict(keyword=term,pageIndex=page,pageSize=100,language='zh-cn'),timeout=12)
                res.raise_for_status()
                data=res.json()['Data']
                posts=data['Posts'] or []
                for j in posts:
                    add(j['PostId'],j['RecruitPostName'],j['LocationName'],'https://careers.tencent.com/jobdesc.html?postId='+str(j['PostId']),j.get('Responsibility',''))
                offset+=len(posts)
                if offset>=int(data['Count']):break
                if not posts:raise ValueError('分页不完整')
                time.sleep(.25)
            else:raise ValueError('结果过多，请细化岗位词')
    else:
        res=requests.get('https://boards-api.greenhouse.io/v1/boards/'+GH[name]+'/jobs',timeout=15)
        res.raise_for_status()
        for j in res.json()['jobs']:add(j['id'],j['title'],j['location']['name'],j['absolute_url'],'')
    if not found:raise ValueError('返回空页')
    return found
def record(name,found,scope,stamp,error=''):
    with connect() as c:
        prior=c.execute('select * from runs where source=?',(name,)).fetchone()
        last=prior['success'] if prior else 0
        if error or not found:
            c.execute('replace into runs values(?,?,?,?,?)',(name,stamp,last,error or '空页',prior['scope'] if prior else ''))
            return
        base=not last or scope!=prior['scope']
        old={r['key']:r for r in c.execute('select * from jobs where source=?',(name,))}
        if base:c.execute('delete from jobs where source=?',(name,))
        else:c.execute('update jobs set miss=miss+1 where source=?',(name,))
        c.execute('create table if not exists revisions(source,key,stamp,old,new)')
        for key,(title,city,link,detail) in found.items():
            row=None if base else old.get(key)
            first=row['first'] if row else stamp
            change=row['changed'] if row else ('' if base else '新增')
            if row and row['miss']>=2:change='重新上线'
            elif row and (row['title'],row['city'],row['detail'])!=(title,city,detail):
                change='更新'
                c.execute('insert into revisions values(?,?,?,?,?)',(name,key,stamp,json.dumps([row['title'],row['city'],row['detail']]),json.dumps([title,city,detail])))
            elif row:change=''
            c.execute('replace into jobs values(?,?,?,?,?,?,?,?,?,0)',(name,key,title,city,link,detail,first,stamp,change))
        c.execute('replace into runs values(?,?,?,?,?)',(name,stamp,stamp,'基线' if base else '成功',scope))
def refresh():
    if not lock.acquire(False):return False
    try:
        p=get('filter',DEFAULT)
        def sync(name):
            scope=','.join(sorted(words(p['terms']))) if name=='腾讯' else name
            try:record(name,fetch(name,p),scope,int(time.time()))
            except Exception as e:
                msg=str(e) if type(e)==ValueError else type(e).__name__
                record(name,{},scope,int(time.time()),'未刷新 · '+msg[:55])
        with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(sync,p['companies']))
        return True
    finally:lock.release()
def match(j,p):
    title=j['title'].lower()
    city=j['city'].lower()
    for a,b in [('上海','shanghai'),('北京','beijing'),('深圳','shenzhen'),('广州','guangzhou'),('杭州','hangzhou'),('香港','hong kong'),('新加坡','singapore')]:
        if a in city or b in city:city+=' '+a+' '+b
    if p['cities'].strip() and not any(w in city for w in words(p['cities'])):return False
    if any(w in title for w in words(p['exclude'])):return False
    kind='实习' if re.search(r'实习|\bintern(ship)?\b',title) else '校招' if re.search('校招|应届|graduate|new grad|campus',title) else '社招' if j['source']=='腾讯' or re.search('senior|staff|manager|高级|资深',title) else '未标注'
    j['kind']=kind
    if p['kind']!='不限' and kind!=p['kind']:return False
    j['hit']=next((w for w in words(p['terms']) if w in title),'')
    return bool(j['hit'])
def status():
    p=get('filter',DEFAULT)
    with connect() as c:
        runs=[dict(r) for r in c.execute('select * from runs') if r['source'] in p['companies']]
        jobs=[dict(r) for r in c.execute('select * from jobs where miss<=2 order by changed desc,first desc,title') if r['source'] in p['companies']]
    out=[]
    for j in jobs:
        if not match(j,p):continue
        if j['miss']:j['changed']='待确认' if j['miss']==1 else '疑似下架'
        j['rec']='C2' if re.search('留存|growth|增长',j['title'],re.I) else 'C4' if re.search('零售|门店|retail',j['title'],re.I) else 'C5' if re.search('pricing|利润|定价',j['title'],re.I) else 'C3' if re.search('策略|strategy|实验',j['title'],re.I) else 'C1'
        if j['changed']=='更新':
            with connect() as c:
                prev=c.execute('select old from revisions where source=? and key=? order by rowid desc limit 1',(j['source'],j['key'])).fetchone()
                if prev:j['previous']=' · '.join(json.loads(prev[0]))
        out.append(j)
    return dict(prefs=p,sources=SOURCES,jobs=out,runs=runs,busy=lock.locked())
def due(now):
    day=str(now.date())
    p=get('filter',DEFAULT)
    if p.get('enabled',True) and now.hour>=p['hour'] and get('day')!=day:
        if refresh():put('day',day)
def beijing():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
def schedule():
    while True:
        due(beijing())
        time.sleep(45)
if __name__=='__main__':
    init()
    if '--due' in sys.argv:
        import socket
        with socket.socket() as conn:
            if conn.connect_ex(('127.0.0.1',8765))==0:sys.exit(0)
        due(beijing())
    else:
        refresh()
        print(status()['runs'],len(status()['jobs']))
