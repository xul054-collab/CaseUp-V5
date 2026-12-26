from engine import *
import local_ai,knowledge,mock
import radar,coach,secrets,webbrowser
from flask import Flask,request,session,jsonify,send_from_directory,abort
from waitress import serve
app=Flask(__name__,static_folder=None)
app.config.update(SECRET_KEY=secrets.token_hex(32),MAX_CONTENT_LENGTH=65536,SESSION_COOKIE_SAMESITE='Strict',SESSION_COOKIE_NAME='caseup')
init()
prepare()
sessions={}
titles=['品类交易额','沉默新客','城市门店榜','复购间隔','七日移动均值','次日留存','周留存矩阵','交易漏斗','RFM 分层','同店增长']
topics=[dict(id=k,title=titles[i] if i<len(titles) else q['title'],prompt=q['prompt'],group=q.get('group'),hint=q.get('hint'),related=q.get('related')) for i,(k,q) in enumerate(QUEST.items())]
kb=knowledge.Index(topics)
def state():
    if 'user' not in session:session['user']=secrets.token_hex(16)
    return sessions.setdefault(session['user'],dict(rounds=[],seen=[],asked=[],qid='',done=False,started=time.time()))
def event(name,q='',info=None):
    if get('consent') is True:
        with connect() as c:c.execute('insert into events values(?,?,?,?,?)',(session['user'],name,q,int(time.time()),json.dumps(info,ensure_ascii=False)))
def save(q,score,report):
    with connect() as c:c.execute('insert into results values(?,?,?,?,?)',(session['user'],q,int(time.time()),score,json.dumps(report,ensure_ascii=False)))
    event('attempt_complete',q,dict(score=score,seconds=int(time.time()-state()['started'])))
@app.before_request
def restrict():
    if request.host.split(':')[0] not in ('localhost','127.0.0.1'):abort(403)
    if request.method=='POST' and (not request.is_json or request.headers.get('X-CaseUp')!='local' or request.headers.get('Origin',request.host_url.rstrip('/'))!=request.host_url.rstrip('/')):abort(403)
@app.after_request
def headers(r):
    r.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
    return r
@app.get('/')
def home():return send_from_directory(ROOT/'ui','home.html')
@app.get('/<name>')
def asset(name):
    if name not in ('site.css','site.js','locale.js','en.json','sql.en.json','cases.en.json'):abort(404)
    return send_from_directory(ROOT/'ui',name)
@app.errorhandler(ValueError)
def invalid(e):return jsonify(error=str(e)),400
@app.post('/api/<key>')
def api(key):
    d=request.json
    s=state()
    if key=='init':
        event('app_open')
        return dict(consent=get('consent'),topics=topics,sources=read('sources.json'),tracks=knowledge.tracks)
    if key=='mock':return mock.run(d,'--rules-only' not in sys.argv)
    if key=='search':
        rows=kb.search(*(str(d.get(k,'')) for k in ('query','company','kind')))
        return dict(rows=rows,total=len(kb.docs))
    if key=='track':
        mid=d.get('id','')
        if mid not in knowledge.by_id:abort(400)
        t=knowledge.by_id[mid]
        saved=get('oral_'+mid,{})
        if d.get('action')=='follow':
            answer=str(d.get('answer','')).strip()[:1200]
            if not answer:raise ValueError('请先写下分析思路。')
            refs=kb.related(mid,answer)
            source='本地题卡'
            follow=t['follow']
            if d.get('ai') is True and '--rules-only' not in sys.argv:
                if local_ai.ready():
                    generated,label=local_ai.generate(dict(t,refs=[x['title'] for x in refs]),[answer],[],[])
                    if generated:follow,source=generated,label
                    else:source+=' · '+label
                else:source+=' · 模型未就绪'
            saved=dict(answer=answer,refs=[x['id'] for x in refs if x['kind']=='资料'],follow=follow,source=source)
            put('oral_'+mid,saved)
        if d.get('action')=='save':
            reply=str(d.get('reply','')).strip()[:1200]
            if not saved or not reply:raise ValueError('请先回答追问。')
            saved.update(reply=reply,checks=[i for i in range(3) if i in d.get('checks',[])])
            put('oral_'+mid,saved)
        return dict(saved=saved,ai='--rules-only' not in sys.argv and local_ai.ready())
    if key=='consent':
        put('consent',d['yes'] is True)
        if d['yes'] is True:event('consent_given');event('app_open')
        return {}
    if key=='erase':
        with connect() as c:
            c.execute('delete from results');c.execute('delete from events');c.execute("delete from prefs where k glob 'oral_M*'")
        sessions.clear();session.clear();put('consent',None)
        return {}
    if key=='history':
        with connect() as c:
            return dict(rows=[dict(q=r[0],t=r[1],score=r[2],report=json.loads(r[3])) for r in c.execute('select q,t,score,report from results order by rowid desc limit 150')])
    if key=='radar':return radar.status()
    if key=='job_ai':
        if '--rules-only' in sys.argv or not local_ai.ready():raise ValueError('本地模型未启动。')
        with connect() as c:
            row=c.execute('select title,detail from jobs where source=? and key=?',(d.get('source'),d.get('key'))).fetchone()
        if not row:raise ValueError('岗位已变化，请刷新。')
        choice=local_ai.job_match(*row)
        if not choice:raise ValueError('未能核验模型给出的岗位原文，请查看官方职责。')
        return choice
    if key=='sync':
        if radar.lock.locked():raise ValueError('同步进行中，请稍后再试。')
        put('filter',radar.validate(d))
        threading.Thread(target=radar.refresh,daemon=True).start()
        return dict(ok=True)
    q=d.get('q')
    if q not in QUEST:abort(400)
    item=QUEST[q]
    if key=='start':
        s.update(qid=q,prior=[],rounds=[],seen=[],asked=[],done=False,started=time.time())
        event('question_start',q)
        return dict(ai=q in CASES and '--rules-only' not in sys.argv and local_ai.ready(),tables={t:schema[t] for t in tables(item)},views=[dict(id=v['id'],prompt=v['prompt']) for v in item.get('questions',[])])
    if key in ('feedback','report_view'):
        event('feedback_submit' if key=='feedback' else key,q,d.get('rating'))
        return {}
    if s['qid']!=q:raise ValueError('练习已切换，请重新打开这道题。')
    if key=='query':
        judge=q in SQL and d.get('judge') is True
        start=time.time()
        result=execute(q,d.get('sql'),judge)
        event('sql_run',q,dict(ms=int((time.time()-start)*1000),error='error' in result))
        if 'error' in result:return result
        if judge:
            event('sql_submit',q,result['correct'])
            save(q,100 if result['correct'] else 0,dict(sql=d['sql'],reason=result.get('reason','')))
        if q in CASES:
            event('data_request',q,'sql')
            for v in item['questions']:
                if sorted(map(str,result['rows']))==sorted(map(str,v['expected'])) and v['id'] not in s['seen']:s['seen'].append(v['id'])
            result['seen']=s['seen']
        return result
    if key=='solution' and q in SQL:return dict(sql=item['sql'],alternative=item['alternative'])
    if q not in CASES or s['done']:raise ValueError('本次面试已结束。')
    if key=='view':
        for v in item['questions']:
            if v['id']==d.get('id'):
                if v['id'] not in s['seen']:s['seen'].append(v['id'])
                event('data_request',q,v['id'])
                return dict(cols=v['columns'],rows=v['expected'],seen=s['seen'],sql=v['sql'])
    if key=='answer':
        a=d.get('text','').strip()
        if not a and not (s['rounds'] and d.get('finish')):raise ValueError('请先写下你的判断。')
        if len(a)>3000:raise ValueError('每轮最多 3000 字。')
        if a:
            s['rounds'].append(a)
            event('case_answer_submit',q,[len(s['rounds']),len(a)])
        use_ai=d.get('ai') is True and '--rules-only' not in sys.argv
        grades=coach.score(q,s['rounds'],s['seen'])
        if len(s['rounds'])==1 and not s['asked']:s['initial']=sum(g['points'] for g in grades)
        if len(s['asked'])<2 and not d.get('finish') and any(g['points']<3 for g in grades):
            k,follow=coach.ask(q,grades,s['asked'],a)
            label='本地规则'
            if use_ai:
                generated,label=local_ai.generate(item,s['rounds'],s['seen'],s['prior'])
                if generated:follow=generated
                else:
                    label='规则回退 · '+label
                    follow='你会先验证哪一点，为什么？' if not s['prior'] else '什么证据会让你改变这个判断？'
            s['prior'].append(follow)
            s['asked'].append(k);event('followup_shown',q,k)
            return dict(follow=follow,source=label)
        s['done']=True
        report=dict(grades=grades,initial=s['initial'],answers=s['rounds'],seen=s['seen'],reference=item['answer'],total=sum(g['points'] for g in grades))
        report['prompts']=s['prior']
        if use_ai:
            note,source=local_ai.generate(item,s['rounds'],s['seen'],s['prior'],True)
            report.update(note=note or min(grades,key=lambda g:g['points'])['tip'],source=source if note else '规则回退 · '+source)
        save(q,round(report['total']*100/18),report)
        return report
    abort(404)
if __name__=='__main__':
    if '--rules-only' not in sys.argv:threading.Thread(target=local_ai.start,daemon=True).start()
    port=int(os.environ.get('CASEUP_PORT','8765'))
    if '--no-sync' not in sys.argv:threading.Thread(target=radar.schedule,daemon=True).start()
    url='http://127.0.0.1:'+str(port)
    print('CaseUp · '+url,flush=True)
    if '--open' in sys.argv:threading.Timer(1,lambda:webbrowser.open(url)).start()
    serve(app,host='127.0.0.1',port=port,threads=6)
