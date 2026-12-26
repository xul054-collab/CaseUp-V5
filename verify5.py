"""Check both solutions independently on two fixtures before updating expected rows."""
import json,sys
from pathlib import Path
from worker import validate,equal,duckdb
root=Path(__file__).resolve().parent
bank=json.loads((root/'sql5.json').read_text('utf8'))
errors=0
for sample in (0,1):
    with duckdb.connect() as db:
        db.execute((root/'sql5.sql').read_text('utf8'))
        if sample:db.execute((root/'extra5.sql').read_text('utf8'))
        for q in bank:
            try:
                vals=[]
                for k in ['sql','alternative']:
                    validate(q[k],[t.strip() for t in q['prompt'].split('·')[0].split('/')])
                    vals.append(db.execute(q[k]).fetchall())
                assert equal(*vals),vals
                if not sample:
                    q['expected']=vals[0]
                    if not vals[0]:print(q['id'],'empty')
            except Exception as e:
                if sample==0:print(q['id'],str(e)[:160])
                errors+=1
if errors:sys.exit(errors)
if '--write' in sys.argv:(root/'sql5.json').write_text(json.dumps(bank,indent=2,ensure_ascii=False,default=float),encoding='utf8')
print(len(bank),'pairs passed')
