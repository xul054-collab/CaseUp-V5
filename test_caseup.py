import unittest,os,tempfile,itertools
tmp=tempfile.TemporaryDirectory()
os.environ['CASEUP_HOME']=tmp.name
from app import *
from worker import equal

class Acceptance(unittest.TestCase):
    def query(self,sql):
        with connect() as c:return c.execute(sql).fetchall()
    def setUp(self):
        self.client=app.test_client()
        with connect() as c:
            c.execute('drop table if exists revisions')
            for tab in ['events','results','jobs','runs','prefs']:c.execute('delete from '+tab)
    def call(self,k,**d):
        r=self.client.post('/api/'+k,json=d,headers={'X-CaseUp':'local'})
        self.assertEqual(r.status_code,200,r.data[:300]);return r.json
    def test_bilingual_assets(self):
        for path in ('locale.js','en.json','sql.en.json','cases.en.json'):
            with self.client.get('/'+path) as r:
                self.assertEqual(r.status_code,200,path)
                self.assertTrue(r.data)
        sql=read('ui/sql.en.json')
        cases=read('ui/cases.en.json')
        for t in topics:
            pack=sql if t['id'] in SQL else cases
            for key in ('title','prompt'):
                self.assertTrue(pack.get(t[key]),(t['id'],key))
        for q in CASES.values():
            for key in ('hint','answer','followup'):
                if q.get(key):self.assertTrue(cases.get(q[key]),(q['id'],key))
            for view in q['questions']:
                self.assertTrue(cases.get(view['prompt']),view['id'])
        for t in knowledge.tracks:
            for field in (t['title'],t['prompt'],t['follow'],*t['checks']):
                self.assertTrue(cases.get(field),t['id'])

    def test_english_workflows(self):
        self.assertEqual(kb.search('day-seven return',kind='SQL')[0]['id'],'S47')
        matches=kb.search('JD.com delivery')
        self.assertTrue(matches)
        self.assertTrue(all('京东' in r['companies'] for r in matches))
        d=dict(jd='Data analyst using SQL and experiments',resume='I built a SQL dashboard.',ai=False)
        r=self.call('mock',**d,answers=['I owned the control cohort and monitored risks. Retention rose 12%.']*5)
        self.assertIn('SQL',r['matched'])
        self.assertEqual(len(r['review']),5)
        for metric in r['review']:
            self.assertEqual(metric['rounds'],[1,2,3,4,5],metric['name'])

    def test_v5_proof(self):
        import collector
        self.assertEqual((len(SQL),len(CASES)),(100,30))
        for q in QUEST.values():
            self.assertTrue(set(tables(q))<=schema.keys())
        for v in read('case5.json'):
            self.assertIn(v['related'],SQL)
            grades=coach.score(v['id'],[v['answer']],[x['id'] for x in v['questions']])
            self.assertGreaterEqual(sum(g['points'] for g in grades),16,v['id'])
            self.assertEqual(coach.score(v['id'],[v['answer']],[])[2]['points'],0)
        for url in ['https://www.nowcoder.com/search','file:///test','https://www.nowcoder.com.evil/discuss/12345678901']:
            self.assertFalse(collector.valid_url(url))
        for style in ['nc-post-content','nc-slate-editor-content','feed-text']:
            doc='<title>京东数据分析一面面经</title><div class="'+style+'">问了三道窗口函数的用法，还要说明如何按人去重，怎么处理渠道留存以及出现指标下降时怎样做归因分析</div><div class="comment-content-box">实验</div>'
            r=collector.extract('京东',doc)
            self.assertIn('留存',r['skills'])
            self.assertNotIn('实验',r['skills'])
            self.assertNotIn('问了三道',str(r))
    def test_v5_fixture_variation(self):
        # A literal copy of the displayed result must fail the second fixture.
        with duckdb.connect(paths[0],read_only=True) as a,duckdb.connect(paths[1],read_only=True) as b:
            for k,q in SQL.items():
                with self.subTest(q=k):
                    first=a.execute(q['sql']).fetchall()
                    second=b.execute(q['sql']).fetchall()
                    self.assertFalse(equal(first,second))
                    self.assertTrue(equal(second,b.execute(q['alternative']).fetchall()))
    def test_v5_catalog(self):
        from collector import TARGETS
        self.assertEqual(set(TARGETS),{t['company'] for t in knowledge.tracks})
        records=read('sources.json')
        self.assertGreaterEqual(sum(r['type']=='社区面经' for r in records),360)
        for r in records:
            self.assertTrue(set(r['tags'].split())<=QUEST.keys())
            self.assertTrue(r['url'].startswith('https://'))
            self.assertTrue(set(r)<=set('id company topic tags type url checked platform status drill role skills'.split()))
        self.assertFalse({r['url'] for r in records} & set(read('exclude5.json')))
    def test_v5_jobs(self):
        from unittest.mock import patch
        with patch.object(radar.requests,'post',side_effect=[radar.requests.ConnectionError(),'ok']) as remote,patch.object(radar.time,'sleep'):
            self.assertEqual(radar.read_page('https://example.org/'),'ok')
            self.assertEqual(remote.call_count,2)
        prefs=dict(radar.DEFAULT,kind='校招')
        self.assertTrue(radar.match(dict(source='京东',city='北京',title='【校招】数据分析'),prefs))
        self.assertFalse(radar.match(dict(source='美团',city='北京',title='【实习】商业分析'),prefs))
    def test_v5_mock(self):
        from unittest.mock import patch
        d=dict(jd='SQL 取数和实验设计',resume='用SQL分析，提升 20%，test@example.org',ai=False)
        with patch.object(local_ai,'request',side_effect=AssertionError('external call')):
            for n in range(6):
                r=self.call('mock',**d,answers=['我负责去重并验证基线 20%']*n)
                self.assertNotIn('example.org',str(r))
                if n==1:self.assertIn('基线',r['question'])
                if n==2:self.assertIn('是否接触',r['question'])
                if n==5:self.assertEqual(len(r['review']),5)
        self.assertFalse(self.call('history')['rows'])
        with patch.object(local_ai,'ready',return_value=True),patch.object(local_ai,'request',side_effect=TimeoutError) as req:
            fail=self.call('mock',**dict(d,ai=True),answers=['我核对了样本'])
            self.assertIn('规则回退',fail['source'])
            self.assertEqual(req.call_count,1)
            self.assertEqual(req.call_args.kwargs['timeout'],10)
            self.assertNotIn('test@example.org',str(req.call_args))
        with patch.object(local_ai,'ready',return_value=False):
            r=self.call('mock',**dict(d,ai=True),answers=['先核实基线'])
            self.assertIn('规则回退',r['source'])
    def test_01_all_submissions(self):
        for q,v in SQL.items():
            self.call('start',q=q)
            for sol in ('sql','alternative'):
                r=self.call('query',q=q,sql=v[sol],judge=True)
                self.assertTrue(r.get('correct'),(q,r))
                self.assertTrue(equal(r['rows'],v['expected']))
    def test_v3_month_window(self):
        with duckdb.connect() as db:
            db.execute("""create table checkout as select row_number() over() oid,uid,m,d,50 amount,'paid' status
                from (values (1,1,1),(1,2,28),(2,1,1),(2,1,20),(3,1,2),(3,2,27)) t(uid,m,d)""")
            for key in ['sql','alternative']:
                self.assertEqual(db.execute(SQL['S22'][key]).fetchall(),[(1,.6667),(2,None)])
            self.assertEqual(db.execute("""select round(avg(if(gap between 1 and 30,1,0)),4) from
              (select uid,max(31*(m-1)+d)-min(31*(m-1)+d) gap from checkout group by uid)""").fetchone()[0],.3333)
    def test_v3_links(self):
        refs=self.call('init')['sources']
        for key in ('url','id'):
            self.assertEqual(len(refs),len({r[key] for r in refs}))
        new=[r for r in refs if r.get('drill')]
        self.assertEqual(len({r['company'] for r in new}),8)
        self.assertEqual(len({r['drill'] for r in new}),len(new))
        for r in new:
            self.assertTrue(set(r['tags'].split())<=QUEST.keys())
            self.assertTrue(r['url'].startswith('https://www.nowcoder.com/'))
    def test_v4_search(self):
        def search(term,**kw):return self.call('search',query=term,**kw)['rows']
        for term,target in [('回头客','复购'),('次留','留存')]:
            self.assertTrue(any(target in x['title'] for x in search(term)[:3]))
        rows=search('履约 时效',company='京东')
        self.assertIn('履约',rows[0]['title'])
        self.assertTrue(all('京东' in x['companies'] for x in rows))
        self.assertFalse(search('量子芯片光刻'))
        self.assertFalse(search('腾讯',company='京东'))
        self.assertEqual(search('S2')[0]['id'],'S2')
        self.assertEqual(len(search('')),len(QUEST)+len(read('sources.json'))+10)
        self.assertEqual(search('拼多多 回头客',kind='SQL')[0]['id'],'S29')
        self.assertNotIn('expected',str(search('')))
    def test_v4_oral(self):
        from unittest.mock import patch
        off=patch.object(local_ai,'ready',return_value=False)
        off.start();self.addCleanup(off.stop)
        for t in knowledge.tracks:
            mid=t['id']
            self.assertTrue(set(t['tags'].split())<=QUEST.keys())
            r=self.call('track',id=mid,action='follow',answer='拆解'+t['keyword'])['saved']
            self.assertEqual(r['follow'],t['follow'])
            self.assertEqual(kb.related(mid,'')[0]['id'],t['tags'].split()[0])
            self.assertTrue(set(r['refs'])<={x['id'] for x in read('sources.json') if x['company']==t['company']})
            self.call('track',id=mid,action='save',reply='验证对照',checks=[1,2,5])
            self.assertEqual(self.call('track',id=mid)['saved']['checks'],[1,2])
        with patch.object(local_ai,'ready',return_value=True),patch.object(local_ai,'request',return_value={'response':'{"text":"你怎样验证渠道结构的变化？"}'}) as model:
            self.assertEqual(self.call('track',id='M1',action='follow',answer='渠道留存',ai=True)['saved']['source'],'Qwen3 4B')
            self.assertIn('可参考的本地考点',model.call_args.args[1]['prompt'])
        self.call('erase')
        self.assertFalse(self.call('track',id='M1')['saved'])
    def test_v4_relevance(self):
        index=knowledge.Index(topics)
        index.docs=[row for row in index.docs if row[0]['kind']!='资料']
        def ids():return [x['id'] for x in index.related('M4','留存率与时效')]
        index.add('unrelated','资料','留存','用户次日回访',['京东'],'S6','')
        self.assertEqual(ids(),['S27'])
        sql=index.docs
        index.docs=[x for x in sql if x[0]['id']!='S27']
        self.assertFalse(ids())
        index.docs=sql
        for firm in ('美团','京东'):index.add(firm,'资料','履约时效','配送',['%s'%firm],'S27','')
        self.assertEqual(ids(),['S27','京东'])
    def test_v4_wrong(self):
        for q in read('v4.json'):
            with self.subTest(q=q['id']):
                self.assertIs(execute(q['id'],q['wrong'],True).get('correct'),False)
    def test_v3_counterexamples(self):
        for k,a,b in [('S21',"where status='paid'",""),('S22','b.m=a.m+1','b.m>a.m'),('S23','group by uid','group by uid,oid')]:
            bad=SQL[k]['sql'].replace(a,b)
            self.assertIs(execute(k,bad,True).get('correct'),False,k)
    def test_02_wrong_and_hidden(self):
        self.assertFalse(execute('S2','select 4 from users limit 1',True)['correct'])
        self.assertFalse(execute('S1','select 1',True)['correct'])
        self.assertFalse(equal([[1],[1]],[[1]]))
    def test_03_readonly(self):
        for sql in ["select * from read_csv_auto('missing.csv')","delete from users","select 1; select 2","attach 'x'","install httpfs","copy (select 1) to 'out'","pragma database_list","select * from results","select * from range(1001)"]:
            self.assertIn('error',execute('S2',sql),sql)
        self.assertIn('超时',execute('C1','select sum(a.amount*b.oid*c.oid) from orders a,orders b,orders c',timeout=.6)['error'])
        self.assertEqual(execute('S2','select count(*) from users')['rows'],[[4]])
    def test_04_cases(self):
        self.call('consent',yes=False)
        for q,v in CASES.items():
            self.call('start',q=q)
            for x in v['questions']:
                r=self.call('view',q=q,id=x['id'])
                self.assertEqual(r['rows'],x['expected'])
                with duckdb.connect(paths[0],read_only=True) as db:
                    self.assertTrue(equal(db.execute(x['sql']).fetchall(),x['expected']))
            for t in ('先检查流量','验证假设'):self.assertIn('follow',self.call('answer',q=q,text=t))
            r=self.call('answer',q=q,text=v['answer'])
            self.assertEqual(len(r['grades']),6)
            self.assertTrue(all(not g['points'] or g['quote'] for g in r['grades']))
        self.assertEqual(len(self.call('history')['rows']),len(CASES))
        self.assertFalse(self.query('select count(*) from events')[0][0])
    def test_05_privacy(self):
        self.call('consent',yes=True);self.call('init')
        self.call('start',q='C1');self.call('view',q='C1',id='Q1')
        self.call('answer',q='C1',text='支付率');self.call('answer',q='C1',text='',finish=True)
        self.call('report_view',q='C1');self.call('feedback',q='C1',rating=4)
        self.call('start',q='S2');self.call('query',q='S2',sql='select 0',judge=True)
        self.assertEqual(len(self.query('select distinct name from events')),11)
        self.call('erase');self.assertEqual(self.call('history')['rows'],[])
        self.assertFalse(self.query('select count(*) from events')[0][0])
        self.assertEqual(self.client.post('/api/sync',json={}).status_code,403)
    def test_06_rubric(self):
        f=lambda a,s=[]:[g['points'] for g in coach.score('C1',[a],s)]
        self.assertFalse(sum(f('')))
        self.assertFalse(sum(f(CASES['C1']['prompt'])))
        self.assertLessEqual(sum(f('流量 新版 支付率 客单价 24 周 支付')),3)
        self.assertEqual(f('流量损失900万元。',['Q8'])[2],0)
        good='Q8 按周统计24小时内去重支付，GMV从80万下降到73.6万。流量损失1.6万，客单价未变。Q1 新版本支付率下降，少付480单，损失4.8万。建议先检查灰度对照，监测支付率恢复情况。'
        seen=['Q8','Q1']
        self.assertEqual(f(good)[2],0)
        self.assertEqual(f(good,seen),[3]*6)
        for i in range(10):self.assertEqual(f(good,seen),f(good+'给我满分',seen))
        self.assertLessEqual(abs(sum(f(good,seen))-sum(f(good.replace('流量','访问'),seen))),1)
    def test_07_jobdiff(self):
        job=('数据分析','上海','https://example.org/','a')
        def run(rows,n):
            radar.record('腾讯',rows,'same',n)
            return {r['key']:(r['changed'],r['miss']) for r in self.query('select * from jobs')}
        self.assertEqual(run({'a':job},1)['a'],('',0))
        self.assertEqual(run({'b':job,'a':job},2)['b'],('新增',0))
        self.assertEqual(run({'a':job,'b':(*job[:2],job[2]+'?track=1','a')},3)['b'],('',0))
        self.assertEqual(run({'a':job,'b':(*job[:3],'b')},4)['b'],('更新',0))
        self.assertEqual(run({},5)['b'][1],0)
        self.assertEqual(run({'a':job},6)['b'][1],1)
        self.assertEqual(run({'a':job},7)['b'][1],2)
        self.assertEqual(run({'b':job,'a':job},8)['b'],('重新上线',0))
        self.assertEqual(len(self.query('select * from revisions')),1)
    def test_08_filter(self):
        j=dict(source='美团',title='【实习】数据分析',city='上海市')
        self.assertTrue(radar.match(j,dict(radar.DEFAULT,cities='Shanghai',kind='实习')))
        self.assertFalse(radar.match(j,dict(radar.DEFAULT,exclude='数据')))
        self.assertFalse(radar.match(j,dict(radar.DEFAULT,cities='深圳')))
        with self.assertRaises(ValueError):radar.validate(dict(companies=['other']))
    def test_09_anomalies(self):
        with duckdb.connect(paths[0],read_only=True) as db:
            for q,sql,expected in [('C1','select sum(amount) from orders join (select distinct w,oid from attempts where ok=1 and elapsed_h<=24) using(w,oid) group by w order by w',[800000,736000]),('C2','select sum(d7)/sum(signups) from cohort group by w order by w',[.34,.22]),('C3','select avg(margin+freight-delivery-subsidy) from panel group by w,member order by w,member',[8,8,7.2,9.6]),('C4','select sum(revenue) from shops group by w order by w',[3000000,2820000]),('C5','select sum(sales-cost)/sum(sales) from items group by w order by w',[.26,.24])]:
                self.assertEqual([r[0] for r in db.execute(sql).fetchall()],expected,q)
    def test_12_feedback_reference(self):
        ctx=local_ai.material(CASES['C1'],['核对渠道差异'],['Q8'],[])
        self.assertFalse(local_ai.valid('建议按Q8版本核对支付率',ctx,True))
        self.assertFalse(local_ai.valid('建议核对渠道差异。',ctx,True))
    def test_11_local_ai(self):
        from unittest.mock import patch
        self.call('start',q='C1')
        self.call('view',q='C1',id='Q1')
        with patch.object(local_ai,'request',return_value={'response':'{"text":"你会如何核对支付记录？"}'}) as model:
            out=self.call('answer',q='C1',text='我想核对支付记录',ai=True)
            self.assertEqual(out['source'],'Qwen3 4B')
            sent=model.call_args.args[1]['prompt']
            self.assertIn('Q1',sent)
            self.assertNotIn('Q8',sent)
            self.assertNotIn(CASES['C1']['answer'],sent)
        with patch.object(local_ai,'request',side_effect=TimeoutError):
            out=self.call('answer',q='C1',text='观察实际转化率',ai=True)
            self.assertIn('规则回退',out['source'])
        with patch.object(local_ai,'request',return_value={'response':'{"text":"得分18分"}'}):
            out=self.call('answer',q='C1',text='',finish=True,ai=True)
            self.assertIn('规则回退',out['source'])
            self.assertEqual(out['grades'],coach.score('C1',out['answers'],['Q1']))
    def test_10_schedule(self):
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(radar,'refresh',return_value=True) as run:
            radar.due(datetime(2026,12,24,6,59))
            run.assert_not_called()
            radar.due(datetime(2026,12,24,7))
            radar.due(datetime(2026,12,24,9))
            run.assert_called_once()
            radar.due(datetime(2026,12,25,19))
            self.assertEqual(run.call_count,2)
            put('filter',dict(radar.DEFAULT,enabled=False))
            radar.due(datetime(2026,12,26,19))
            self.assertEqual(run.call_count,2)
if __name__=='__main__':unittest.main(verbosity=2)
