from core import *
import subprocess,threading,hashlib
import duckdb
SQL={q['id']:q for q in read('sql.json')+read('extra.json')+read('v3.json')+read('v4.json')+read('sql5.json')}
CASES={q['id']:q for q in read('bank.json')+read('case_v2.json')+read('case5.json')}
QUEST={**SQL,**CASES}
schema={}
paths=[]
limit=threading.BoundedSemaphore(2)
extra="""
insert into acquisition values (5,'C',34,0),(6,'B',33,0),(7,'B',33,1);
insert into outlets values (4,0,1,20),(4,1,1,50),(5,0,0,0),(5,1,1,70);
insert into campaign values ('b',90,55,55,30),('c',80,50,20,10),('a',120,30,10,5);
insert into parcels values (6,'南',7,7),(7,'东',7,8),(8,'东',7,4);
insert into trial values (5,'B',0,1),(5,'B',0,1),(6,'A',0,0);
insert into rebuy values (5,4),(5,34),(6,1),(6,2),(6,9),(7,10);
insert into notes values (1,'新',10,70),(5,'老',20,10),(6,'新',5,500);
insert into rides values ('东',19,20,10),('北',17,0,0),('西',17,50,48);
insert into checkout values (9,4,3,5,100,'paid'),(10,5,4,1,49,'paid'),(11,4,4,2,100,'paid'),(12,4,4,2,60,'cancelled'),(13,5,4,1,49,'paid');
insert into trade values (3,22,30),(4,30,20),(5,31,10);
insert into visits values(7,0,'B',0),(8,1,'A',1),(8,1,'A',1);
insert into refunds values (6,20),(6,15);
insert into activity values (1,2),(1,3),(1,4),(1,4);
insert into users values(5,1),(6,17),(7,34);
insert into sales values(6,5,30,90),(7,5,30,60),(8,6,31,40);
insert into lines values(6,'果',90),(7,'茶',60),(8,'米',40);
insert into activity values(5,2),(5,8),(5,8),(6,19),(6,24);
insert into daily select '沪',7,d,revenue from daily where store=2;
insert into daily values('沪',1,-1,500);
insert into funnel values(6,0,1,3,2),(7,1,3,4,5);
insert into shops values(0,33,false,false,250,25,2500),(1,33,false,false,360,27,2700);
insert into shops values(0,31,false,false,0,0,0),(1,31,true,false,0,0,0),(1,32,false,false,200,10,1000);
"""
def prepare():
    seed='\n'.join((ROOT/f).read_text(encoding='utf8') for f in ['seed.sql','sql5.sql','case5.sql'])
    paths.clear()
    for i,script in enumerate([seed,seed+extra+(ROOT/'extra5.sql').read_text(encoding='utf8')]):
        p=DATA/(hashlib.sha256((script+duckdb.__version__).encode()).hexdigest()[:16]+'.duckdb')
        if not p.exists():
            tmp=p.with_suffix('.tmp'+str(os.getpid()))
            with duckdb.connect(str(tmp)) as db:db.execute(script)
            os.replace(tmp,p)
        paths.append(str(p))
    with duckdb.connect(paths[0],read_only=True) as db:
        for name, in db.execute('show tables').fetchall():
            c=db.execute('select * from "'+name+'" limit 3')
            schema[name]=dict(cols=[x[0] for x in c.description],rows=c.fetchall())
def tables(q):
    return [n.strip() for n in (q['tables'] if 'tables' in q else q['prompt'].split('·')[0]).split('/')]
def execute(qid,sql,judge=False,timeout=5):
    if not isinstance(sql,str) or not 0<len(sql.strip())<=5000:return {'error':'请输入 1–5000 个字符的 SQL。'}
    data=dict(sql=sql,tables=tables(QUEST[qid]),answer=SQL[qid]['sql'] if judge else '')
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP','SYSTEMDRIVE')}
    with limit:
        try:
            r=subprocess.run([sys.executable,'-I','-X','utf8',str(ROOT/'worker.py'),*paths[:2 if judge else 1]],input=json.dumps(data).encode(),capture_output=True,env=env,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            return json.loads(r.stdout)
        except subprocess.TimeoutExpired:return {'error':'查询超时，已停止。请缩小关联范围。'}
        except ValueError:return {'error':'执行进程异常，请检查查询或运行环境。'}
