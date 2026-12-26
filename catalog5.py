"""Read the free preview of DA posts listed in the public sitemap. No paid content."""
from collector import *
HOST2='https://mianjingku.com'
FIRMS=dict(zip('bytedance meituan alibaba tencent jd pinduoduo xiaohongshu didi kuaishou baidu'.split(),TARGETS))
def catalog(path):
    with requests.Session() as session:
        def fetch(u):
            session.cookies.clear()
            r=session.get(u,headers={'User-Agent':UA},timeout=12,allow_redirects=False)
            if r.status_code!=200:raise ValueError(r.status_code)
            return r.content.decode('utf8')
        robots=RobotFileParser()
        robots.parse(fetch(HOST2+'/robots.txt').splitlines())
        if not robots.can_fetch(UA,HOST2+'/sitemap.xml'):return
        sitemap=fetch(HOST2+'/sitemap.xml')
        out=Path(path)
        seen={json.loads(x)['url'] for x in out.read_text('utf8').splitlines()} if out.exists() else set()
        with out.open('a',encoding='utf8') as f:
            for u in re.findall(r'<loc>(https://mianjingku.com/mianjing/[a-z]+-shuju-fenxi-(?:campus|intern|social)/[a-z0-9]+)</loc>',sitemap):
                firm=FIRMS.get(u.split('/')[-2].split('-')[0])
                if not firm or u in seen or not robots.can_fetch(UA,u):continue
                time.sleep(max(1.3,robots.crawl_delay(UA) or 0))
                html=fetch(u)
                title=re.search('<title>(.*?)</title>',html)
                preview=re.search('这篇考了什么</h2>(.*?)<h2',html,re.S)
                if not title or firm[:2] not in title[1] or not preview:continue
                free=re.search('先免费看 1 道真题</h2>(.*?)</ol>',html,re.S)
                raw=re.sub('<[^>]+>','',preview[1]+(free[1] if free else ''))
                skills=[k for k,v in SKILLS.items() if re.search(v,raw,re.I)]
                if not skills and free and len(raw)>20:skills=['面试问答']
                if not skills:continue
                ref=re.search(r'https://www.nowcoder.com/(?:discuss/\d+|feed/main/detail/[a-z0-9]+)',html.split('内容来源</h2>')[-1].split('<script')[0])
                row=dict(company=firm,role='DA',url=u,origin=ref[0] if ref else '',kind='面经',skills=skills,sha=digest(raw),fp=[],evidence='免费导读',checked=datetime.date.today().isoformat())
                f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
                seen.add(u)
    print(len(seen))
if __name__=='__main__':catalog(sys.argv[1])
