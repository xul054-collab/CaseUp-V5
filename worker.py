import sys,pathlib,json,math
import duckdb,sqlglot
from sqlglot import exp
def validate(sql,tables):
    tree=sqlglot.parse(sql,read='duckdb')
    if len(tree)!=1 or not isinstance(tree[0],(exp.Select,exp.SetOperation)):
        raise ValueError("只支持单条 SELECT / WITH 查询。")
    names=set(tables)|{t.alias.lower() for t in tree[0].find_all(exp.CTE)}
    for n in tree[0].walk():
        if isinstance(n,(exp.DDL,exp.DML,exp.Into,exp.Command,exp.Pragma,exp.Copy,exp.Attach)):
            raise ValueError("只允许只读查询。")
        if isinstance(n,exp.Table):
            if isinstance(n.this,exp.GenerateSeries):continue
            if n.db or n.catalog or n.name.lower() not in names:raise ValueError("请只使用题目列出的数据表。")
        if isinstance(n,exp.Func):
            f=n.name.upper() if isinstance(n,exp.Anonymous) else n.sql_name()
            if f not in """AND OR NOT IF CASE COALESCE NULLIF CAST TRY_CAST FILTER COUNT COUNT_IF SUM MIN MAX AVG MEDIAN ROUND FLOOR CEIL ABS POWER SQRT MOD GREATEST LEAST LENGTH UPPER LOWER SUBSTRING CONCAT ROW_NUMBER RANK DENSE_RANK LAG LEAD FIRST_VALUE LAST_VALUE GENERATE_SERIES EXISTS STRFTIME DATE_DIFF DATE_TRUNC NTILE PERCENT_RANK BOOL_AND BOOL_OR ARG_MAX ARG_MIN ANY_VALUE""".split():
                raise ValueError("当前练习未开放函数 "+f)
def run(db,sql):
    cur=db.execute(sql)
    rows=cur.fetchmany(1001)
    if len(rows)>1000 or len(cur.description)>60:raise ValueError("超过 1000 行或 60 列，请先聚合或 LIMIT。")
    return {'cols':[c[0] for c in cur.description],'rows':rows}
def equal(a,b):
    def norm(rows):
        return sorted(tuple('N' if x is None else 'F'+format(float(x),'.8g') if isinstance(x,(float,int)) or type(x).__name__=='Decimal' else 'S'+str(x) for x in row) for row in rows)
    return norm(a)==norm(b)
def main():
    d=json.load(sys.stdin)
    validate(d['sql'],d['tables'])
    for i,path in enumerate(sys.argv[1:]):
        db=duckdb.connect(path,read_only=True,config={'enable_external_access':False,'threads':1,'memory_limit':'96MB','max_temp_directory_size':'0B','autoinstall_known_extensions':False,'autoload_known_extensions':False})
        db.execute('SET lock_configuration=true')
        cur=run(db,d['sql'])
        if not i:result=cur
        if d.get('answer'):
            ref=run(db,d['answer'])
            result['correct']=len(ref['cols'])==len(cur['cols']) and equal(cur['rows'],ref['rows'])
            if not result['correct']:
                result['reason']='新增样本未通过，请检查重复记录、边界与分母。' if i else '结果与预期不符。检查列顺序、行数与数值。'
                break
        db.close()
    return result
if __name__=='__main__':
    try:
        s=json.dumps(main(),default=str,allow_nan=False)
        if len(s)>500000:raise ValueError("结果过大，请缩小范围。")
        print(s)
    except Exception as e:print(json.dumps({'error':str(e)[:350]}))
