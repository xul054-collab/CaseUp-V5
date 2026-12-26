import os,sys,json,pathlib,sqlite3,time
ROOT=pathlib.Path(__file__).resolve().parent
DATA=pathlib.Path(os.getenv("CASEUP_HOME",str(pathlib.Path.home()/'.caseup-local')))
DATA.mkdir(parents=True,exist_ok=True)
def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf8'))
class LocalDB(sqlite3.Connection):
    def __exit__(self,*args):
        try:return super().__exit__(*args)
        finally:self.close()
def connect():
    con=sqlite3.connect(DATA/'local.sqlite',timeout=10,factory=LocalDB)
    con.row_factory=sqlite3.Row
    return con
def init():
    with connect() as c:
        c.executescript("""
        pragma journal_mode=WAL;
        create table if not exists events(uid,name,q,t,info);
        create table if not exists results(uid,q,t,score,report);
        create table if not exists prefs(k primary key,v);
        create table if not exists jobs(source,key,title,city,link,detail,first,last,changed,miss,primary key(source,key));
        create table if not exists runs(source primary key,stamp,success,note,scope);
        """)
def get(k,default=None):
    with connect() as c:
        r=c.execute("select v from prefs where k=?",(k,)).fetchone()
        return json.loads(r[0]) if r else default
def put(k,v):
    with connect() as c:c.execute('insert or replace into prefs values(?,?)',(k,json.dumps(v)))
