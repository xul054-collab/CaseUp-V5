const $=s=>document.querySelector(s), root=$('#root'), esc=v=>String(v??'NULL').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
const names={home:'训练概览',sql:'SQL 练习',cases:'Case 面试',mock:'简历面试',jobs:'岗位雷达',history:'练习记录',links:'题源索引',kb:'本地知识库',special:'大厂专项',privacy:'隐私设置'}
const icons=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18','M3 4h18v13H9l-6 4z M7 9h10M7 13h6','M4 19v-9h16v9zM8 10V6h8v4M4 14h16M12 13v3','M4 4v6h6M4 10a9 9 0 1 1 0 5M12 7v6l4 2','M8 13l6-6M11 5l2-2a5 5 0 0 1 7 7l-3 3M13 17l-3 3a5 5 0 1 1-7-7l3-3','M4 11h16v10H4zM8 11V7a4 4 0 1 1 8 0v4']
icons.splice(6,0,'M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14 M15 15l6 6','M3 21V8h6v13M9 21V3h12v18H3M13 8h4M13 12h4M13 16h4')
icons.splice(3,0,'M4 3h16v14h-8l-6 4v-4H4zM8 8h8M8 12h5')
$('nav').innerHTML=Object.entries(names).map(([k,n],i)=>'<button data-go="'+k+'"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="'+icons[i]+'"/></svg>'+n+'</button>').join('')
let data,hist=[],page,topic,rounds=[],watch,timer,mix='',epoch=0
function toast(t){$('output').textContent=t;$('output').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('output').hidden=true,4400)}
async function api(k,d={}){let r=await fetch('/api/'+k,{method:'POST',headers:{'Content-Type':'application/json','X-CaseUp':'local'},body:JSON.stringify(d)});if(!r.headers.get('content-type')?.includes('json'))throw Error('连接已失效，请刷新页面');let v=await r.json();if(!r.ok)throw Error(v.error);return v}
const question=k=>data.topics.find(x=>x.id===k),date=t=>t?new Date(t*1000).toLocaleString('sv-SE',{hour12:false}):'尚无记录',go=(k,n)=>'<button data-go="'+k+'">'+n+'</button>',start=(k,t='开始练习')=>'<button class="primary" data-start="'+k+'">'+t+'　→</button>'
const result=k=>hist.find(x=>x.q===k),done=k=>result(k)?.score>=(k.startsWith('S')?100:60)
function line(x){return '<div class="between list"><em>'+x.id+'</em><div><b>'+esc(x.title)+'</b><small>'+esc(x.id.startsWith('S')?group(x)+' · '+x.prompt.split(' · ')[0].slice(0,48):x.prompt)+'</small></div>'+(result(x.id)?'<small>'+result(x.id).score+' 分</small>':'')+start(x.id,result(x.id)?'再练一次':'开始')+'</div>'}
function table(t){return '<div class="scroll"><table><thead><tr>'+t.cols.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+t.rows.map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
async function route(p){
 let ver=++epoch;clearTimeout(watch);page=p;mockRound=null;mix='';window.scrollTo(0,0)
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.go===p))
 $('#pageTitle').innerHTML='<h1>'+names[p]+'</h1><small>●　本地练习　 /　DA · BA</small>'
 root.textContent='正在载入…'
 hist=(await api('history')).rows;if(ver!==epoch)return
 let ss=data.topics.filter(x=>x.id[0]==='S'),cs=data.topics.filter(x=>x.id[0]==='C'),wrong=ss.filter(x=>result(x.id)&&!done(x.id)),next=cs.find(x=>!result(x.id))||cs.slice().sort((a,b)=>result(a.id).score-result(b.id).score)[0]
 if(p==='home'){
 let rad=await api('radar');if(ver!==epoch)return
 dashboard(ss,cs,wrong,next,rad)
 }else if(p==='sql'||p==='cases')library(p==='sql'?ss:cs)
 else if(p==='history')root.innerHTML='<section><h3>错题本</h3>'+(wrong.map(line).join('')||'暂无待重练的 SQL。')+'</section><section><h3>最近 150 次提交</h3>'+hist.map((h,i)=>'<div class="between list"><div>'+h.q+' · '+esc(question(h.q).title)+'<small>'+date(h.t)+'</small></div><em>'+h.score+' 分</em><button data-record="'+i+'">复盘</button>'+start(h.q,'重练')+'</div>').join('')+'</section>'
 else if(p==='mock')mockPage()
 else if(p==='jobs')await jobs()
 else if(p==='kb')knowledgePage()
 else if(p==='special')await specialPage()
 else if(p==='links'){
  const options=k=>[...new Set(data.sources.map(s=>s[k]).filter(Boolean))].map(x=>'<option>'+esc(x)+'</option>').join('')
  root.innerHTML='<section><div class="filters"><input id="filter" placeholder="搜索技能、公司或题号" aria-label="搜索题源"><select id="companyRef" aria-label="选择公司"><option value="">全部公司与平台</option>'+options('company')+'</select><select id="typeRef" aria-label="选择类型"><option value="">全部类型</option>'+options('type')+'</select><select id="roleRef" aria-label="岗位方向"><option value="">全部岗位方向</option>'+options('role')+'</select></div><p class="note">面经来自社区分享，含公开摘要与免费导读。岗位与考点按关键词归类，DA 含数据科学等相近方向。练习为原创，JD 为历史样本。</p><h3 id="refCount" aria-live="polite"></h3><div id="refs"></div></section>'
  for(const k of ['#filter','#companyRef','#typeRef','#roleRef'])$(k).oninput=refs
  refs()
 }
 else root.innerHTML='<section><h2>数据保存在此 Windows 用户目录</h2><p>同一电脑同一用户下的浏览器共享练习记录和岗位订阅。SQL 在独立进程对模拟库运行。本机模型可处理题面、已查视图、岗位职责、简历项目片段和作答片段。简历面试不写入历史，不调用云端。刷新腾讯职位会发送岗位词，其他来源在本机筛选。</p><p>匿名使用统计：'+(data.consent?'已开启':'未开启')+'</p><div class="row"><button data-consent="yes">同意本地统计</button><button data-consent="no">关闭统计</button><button id="erase">清除成绩和事件</button></div></section>'
}
function refs(){
 const term=$('#filter').value.trim().toLowerCase(),company=$('#companyRef').value,type=$('#typeRef').value,role=$('#roleRef').value
 const rows=data.sources.filter(s=>(!company||s.company===company)&&(!type||s.type===type)&&(!role||s.role===role)&&
  (/^[sc]\d+$/.test(term)?s.tags.split(' ').includes(term.toUpperCase()):Locale.bilingualSearch([s.company,s.topic,s.tags,s.platform,s.type,s.status,s.role,...(s.skills||[]),...s.tags.split(' ').map(k=>question(k)?.title)],term)))
 $('#refCount').textContent=rows.length+' / '+data.sources.length+' 条资料'
 $('#refs').innerHTML=rows.map(s=>'<div class="list"><small>'+esc([s.id,s.platform,s.type,s.role,s.status,s.checked].filter(Boolean).join(' · '))+'</small><a target="_blank" rel="noopener noreferrer" href="'+esc(s.url)+'">'+esc(s.company+'　'+s.topic)+' ↗</a>'+(s.drill?'<p>'+esc(s.drill)+'</p>':'')+'<div class="row">'+s.tags.split(' ').filter(k=>question(k)).map(k=>start(k,esc(k+' '+question(k).title))).join('')+'</div></div>').join('')||'<p>没有符合条件的资料。试试其他关键词或公司。</p>'
}
async function practice(q){
 clearTimeout(watch);let ver=++epoch;topic=q;rounds=[];let z=await api('start',{q});if(ver!==epoch)return
 let x=question(q),isCase=q.startsWith('C')
 $('#pageTitle').innerHTML='<h1>'+q+'　'+esc(x.title)+'</h1>'+(page==='special'?go('special','返回专项'):page==='kb'?go('kb','返回知识库'):go(isCase?'cases':'sql','返回题单'))
 let hints={C6:'uid 为用户，arm 为实验组，bought=1 代表购买，日志可能重复。',C7:'uid 为买家，d 为日序号，amount 是订单金额。',C1:'oid 为周内订单号，ver 为版本。attempts 中 ok=1 表示成功，elapsed_h 为下单后小时数。',C2:'signups 为注册人数，d7 为注册第七天回访人数，样本都已满七天。',C3:'按调整前身份锁组，每人每期一行。margin 是商品毛利，freight 为运费收入，delivery 为物流成本，subsidy 为补贴，均为整期合计。',C4:'closed 表示整月停业，near_rival 为附近有新竞店，visits、tickets 分别为客流和成交单数。',C5:'promo 表示促销，purchase_ratio 是采购成本占销售额比例，loss_rate 是损耗率。'}
 let tables=Object.entries(z.tables).map(([k,t])=>'<details><summary>'+k+'　<small>'+t.cols.length+' 列</small></summary>'+table(t)+'</details>').join('')
 let editor='<textarea class="code" spellcheck="false" id="sql" placeholder="SELECT … FROM …"></textarea><div class="row"><button id="run">运行 SQL</button>'+(isCase?'':'<button id="judge" class="primary">提交判题</button><button id="solution">看解法</button>')+'</div><div id="res"></div><div id="sol"></div>'
 let views='<h3>向面试官索取数据</h3><div class="stack">'+z.views.map(v=>'<button data-view="'+v.id+'">'+v.id+'　'+esc(v.prompt)+'</button>').join('')+'</div><div id="evidence"></div>'
 root.innerHTML='<section><p>'+esc(x.prompt)+'</p><small>'+(isCase?(x.hint?'使用独立模拟数据。':hints[q]&&['C6','C7'].includes(q)?'d 为模拟日序号。':'w=0 为基期，w=1 为对比期。金额单位为元。'):Number(q.slice(1))>=24?'各题使用独立模拟数据，比例用 0–1 表示。':x.prompt.startsWith('checkout ·')?'m 为连续自然月编号，d 为月内日。金额单位为元。':'第 0 日是周一，观察到第 34 日结束。比例请输出 0–1。')+'</small></section><div class="cols"><section>'+(isCase?'<p class="note">'+esc(x.hint||hints[q])+'</p>'+views+'<details><summary>自行编写 SQL</summary>'+editor+'</details>':'<h3>SQL 编辑器</h3>'+editor)+'<div class="pad"></div><h3>数据表 · 样例</h3>'+tables+'</section><section id="right">'+(isCase?'<h3>面试对话</h3><p class="note">'+(z.ai?'<label><input type="checkbox" id="useAI" '+(Locale.english()?'':'checked')+'> Qwen3 4B · 本机追问与反馈</label>':'<span>本机模型未就绪，使用规则追问。</span>')+' 六维分数由规则计算。评分核对已查看的 Q 编号及对应数值，自写 SQL 仅在匹配完整视图时计入。每轮最多 3000 字。</p><div id="busy" role="status"></div><div id="chat"></div><textarea maxlength="3000" id="reply" placeholder="我的判断是… 依据 Q… 下一步我会…"></textarea><div class="row"><button class="primary" id="answer">提交首答</button><button id="finish">结束并评分</button></div>':'<h3>检查清单</h3><p>按题意输出列，先用运行按钮检查结果，再提交公开与隐藏样本。</p><p>只允许单条查询，限 5 秒、1000 行。支持常用聚合、窗口与 CTE。</p><p>结果比较保留 8 位有效数字，忽略行顺序。</p><div id="next"></div>')+'</section></div>'
 const ed=$('#sql');if(ed){ed.value=sessionStorage.getItem('draft'+q)||'';ed.oninput=()=>sessionStorage.setItem('draft'+q,ed.value)}
 window.scrollTo(0,0)
}
async function query(judge){
 let q=topic,ver=epoch
 $('#res').textContent='正在执行…'
 let r=await api('query',{q,sql:$('#sql').value,judge});if(ver!==epoch)return
 $('#res').innerHTML=r.error?'<p class="error">'+esc(r.error)+'</p>':'<div class="pad">'+(judge?'<em class="'+(r.correct?'':'bad')+'">'+(r.correct?'两组样本均通过':esc(r.reason))+'</em>':'')+'　'+r.rows.length+' 行 '+(r.seen?'已核对 '+r.seen.join('、'):'')+'</div>'+table(r)
 if(judge&&r.correct)$('#next').innerHTML=page==='special'?go('special','继续公司专项'):mix?start(mix,'继续模拟面试'):start('S'+(Number(q.slice(1))%data.topics.filter(x=>x.id[0]==='S').length+1),'下一题')
}
function report(q,r){
 let weakest=r.grades.reduce((a,b)=>a.points<=b.points?a:b)
 root.innerHTML='<section><div class="between"><h2>'+esc(question(q).title)+' · 诊断报告</h2><b class="number">'+r.total+' / 18</b></div><p>首答 '+r.initial+' 分　·　查阅 '+(r.seen.join('、')||'无已核验视图')+'</p><progress max="18" value="'+r.total+'"></progress><blockquote>'+(weakest.points===3?'六维均命中。换一个场景检验你的方法。':'优先改进「'+weakest.name+'」　'+esc(weakest.tip))+'</blockquote>'+(r.note?'<h3>'+esc(r.source)+' · 面试反馈</h3><blockquote>'+esc(r.note)+'</blockquote>':'')+'<small>本机规则 v1 · 根据线索、查询及数值匹配，无法可靠理解否定和所有推导。分数供自测。</small></section><div class="grid">'+r.grades.map(g=>'<article><div class="between"><b>'+g.name+'</b><em>'+g.points+' / 3</em></div><blockquote>'+esc(g.quote||'未找到可核验的依据')+'</blockquote><small>'+esc(g.tip)+'</small></article>').join('')+'</div><section><h3>参考分析</h3><p>'+esc(r.reference)+'</p><details><summary>回看我的作答</summary>'+r.answers.map((a,i)=>'<blockquote translate="no">'+esc(a)+'</blockquote>'+esc(r.prompts?.[i]||'')).join('')+'</details><div class="row">'+start(q,'再练一次')+start(question(q).related||({C1:'S8',C2:'S6',C3:'S9',C4:'S10',C5:'S1',C6:'S16',C7:'S15'})[q],'关联 SQL')+go('cases','其他 Case')+'</div><div id="feedback" class="row pad">反馈有帮助吗？ '+(data.consent?[1,2,3,4,5].map(n=>'<button data-rate="'+n+'" data-q="'+q+'">'+n+'</button>').join(''):'本地统计已关闭')+'</div></section>'
 window.scrollTo(0,0);api('report_view',{q})
}
async function reply(finish){
 let text=$('#reply').value.trim(),ver=epoch
 if(!text&&(!finish||!rounds.length))return toast('请写下你的判断')
 const enabled=!!$('#useAI')?.checked, controls=[$('#answer'),$('#finish'),$('#reply'),$('#useAI')].filter(Boolean)
 controls.forEach(el=>el.disabled=true)
 const busy=$('#busy')
 busy.textContent=enabled?'本机推理中，首次加载可能需要数十秒…':'正在核对依据…'
 let r
 try{r=await api('answer',{q:topic,text,finish,ai:enabled})}finally{controls.forEach(el=>el.disabled=false);busy.textContent=''}
 if(ver!==epoch)return
 if(!r.follow){report(topic,r);return}
 rounds.push(text);$('#chat').insertAdjacentHTML('beforeend','<blockquote translate="no">'+esc(text)+'</blockquote><p><b>追问 '+rounds.length+' · '+esc(r.source)+'　</b>'+esc(r.follow)+'</p>')
 $('#reply').value='';$('#answer').textContent=rounds.length===2?'提交并评分':'继续回答';$('#reply').focus()
}
async function jobs(poll=false){
 clearTimeout(watch);watch=null
 let v=epoch,r=await api('radar');if(v!==epoch)return
 let p=r.prefs
 if(!poll)root.innerHTML='<section><div class="between"><h2>我的订阅 · '+r.sources.length+' 家可选</h2><small>每日按北京时间刷新，错过后启动补抓</small></div><div class="row">'+r.sources.map(n=>'<label><input name="co" type="checkbox" value="'+n+'" '+(p.companies.includes(n)?'checked':'')+'> '+n+'</label>').join('')+'</div><div class="grid">'+[['terms','岗位关键词 · 逗号分隔'],['cities','城市 · 留空不限'],['exclude','排除词'],['hour','刷新时间 · 北京时间整点 0–23']].map(([k,n])=>'<label>'+n+'<input id="'+k+'" value="'+esc(p[k])+'"></label>').join('')+'</div><label>招聘类型 · 按标题推断，以官方为准<select id="kind">'+['不限','实习','校招','社招'].map(x=>'<option '+(x===p.kind?'selected':'')+'>'+x+'</option>').join('')+'</select></label><label><input type="checkbox" id="enabled" '+(p.enabled===false?'':'checked')+'> 开启每日刷新</label><button id="campus5">填入 DA / BA 校招条件</button> <button class="primary" id="sync">保存并立即刷新</button><p class="note">腾讯为社招搜索，修改岗位词后重新建基线。美团、京东覆盖校招与实习。所有来源按标题匹配。首次同步不标新增。以下官网仅手动查看： <a target="_blank" href="https://jobs.bytedance.com/campus/position">字节校招 ↗</a></p></section><div id="feed"></div>'
 watch=null;$('#sync').disabled=r.busy
 visibleJobs=r.jobs
 $('#feed').innerHTML='<section><h3>'+(r.busy?'正在同步…　':'')+'匹配 '+r.jobs.length+' 条 · 本轮新增 '+r.jobs.filter(j=>j.changed==='新增').length+'</h3>'+r.runs.map(x=>'<div class="note">'+esc(x.source)+' · '+esc(x.note)+'　上次成功 '+date(x.success)+'</div>').join('')+'<small>失败时显示上次结果。仅按岗位名称推荐练习，不代表招聘方考题。</small></section>'+r.jobs.map((j,i)=>'<article><div class="between"><div><small>'+esc(j.source)+'　·　'+esc(j.city)+'　·　'+esc(j.kind)+'</small><h3><a translate="no" href="'+esc(j.link)+'" target="_blank" rel="noopener">'+esc(j.title)+' ↗</a></h3></div>'+(j.changed?'<em>'+esc(j.changed)+'</em>':'')+'</div>'+(j.previous?'<details><summary>更新前的职位信息</summary>'+esc(j.previous)+'</details>':'')+(j.detail?'<details><summary>职位职责</summary>'+esc(j.detail)+'<div class="pad"><button data-match="'+esc(j.key)+'" data-company="'+esc(j.source)+'">本机 AI 匹配练习</button></div></details>':'')+'<div class="between"><small>命中 '+esc(j.hit)+' · 首次发现 '+date(j.first)+'</small>'+'<button data-interview="'+i+'">按此 JD 面试</button>'+start(j.rec,'练习 '+question(j.rec).title)+'</div></article>').join('')
 if(r.busy)watch=setTimeout(()=>jobs(true).catch(e=>toast(e.message)),1800)
}
document.addEventListener('click',async e=>{
 let b=e.target.closest('button');if(!b||b.disabled)return
 let d=b.dataset; b.disabled=true
 try{
 if(d.go)await route(d.go)
 if(d.interview!==undefined){const j=visibleJobs[+d.interview];await route('mock');if(page==='mock')mockPage([j.source,j.title,j.detail||''].join(' '))}
 if(b.id==='fillMock'&&Locale.english()){$('#jobText').value='Data analyst · Use SQL to build growth dashboards and design experiments to track channel retention.';$('#cvText').value='I owned an e-commerce channel analysis. I used SQL to deduplicate signups and found a 12% improvement in week-two retention.'}
 else if(b.id==='fillMock'){$('#jobText').value='数据分析师 · 用 SQL 搭建用户增长看板，设计实验追踪渠道留存。';$('#cvText').value='我负责电商渠道分析，使用 SQL 对注册事件去重，发现第二周留存改善 12%。'}
 if(['beginMock','nextMock'].includes(b.id))await askMock()
 if(d.track||d.findfirm||d.term||['follow4','save4','resetKB','redoMini'].includes(b.id))await handle4(b,d)
 if(d.group){$('#topicFilter').value=d.group;$('#topicFilter').dispatchEvent(new Event('input'))}
 if(d.start){mockRound=null;mix=d.mix||'';await practice(d.start)}
 if(d.consent){data.consent=d.consent==='yes';await api('consent',{yes:data.consent});$('dialog').close();await route(page||'home')}
 if(b.id==='erase'&&confirm(Locale.text('清除本机全部练习成绩、口述复盘、提交内容和事件？订阅保留。'))){await api('erase');sessionStorage.clear();location.reload()}
 if(b.id==='campus5'){$('#kind').value='校招';$('#terms').value='数据分析,商业分析,经营分析,策略分析,数据科学,数据运营,Data Analyst,Business Analyst,Analytics';$('#enabled').checked=true;toast('已填入校招筛选，点击保存后生效')}
 if(b.id==='sync'){
 let p={enabled:$('#enabled').checked,companies:Array.from(document.querySelectorAll('[name=co]:checked')).map(x=>x.value)}
 for(let k of ['cities','terms','kind','exclude','hour'])p[k]=$('#'+k).value
 await api('sync',p);toast('设置已保存，正在同步官网');await jobs(true)
 }
 if(d.match){
 b.textContent='正在分析岗位…'
 try{let r=await api('job_ai',{source:d.company,key:d.match});b.parentElement.innerHTML='<b>Qwen3 4B · '+esc(r.skill)+'</b><blockquote translate="no">'+esc(r.quote)+'</blockquote>'+start(r.q,'练习 '+question(r.q).title)}
 finally{b.textContent='本机 AI 匹配练习'}
 }
 if(d.view){let r=await api('view',{q:topic,id:d.view});if(!$('#evidence'))return
 if(!$('#'+d.view))$('#evidence').insertAdjacentHTML('beforeend','<div id="'+d.view+'"><em>'+d.view+'</em>'+table(r)+'<details><summary>查看视图 SQL</summary><pre>'+esc(r.sql)+'</pre></details></div>')
 $('#'+d.view).scrollIntoView({block:'nearest'})}
 if(b.id==='run'||b.id==='judge')await query(b.id==='judge')
 if(b.id==='solution'){let r=await api('solution',{q:topic});$('#sol').innerHTML='<h3>解法一</h3><pre>'+esc(r.sql)+'</pre><h3>解法二</h3><pre>'+esc(r.alternative)+'</pre>'}
 if(b.id==='answer'||b.id==='finish')await reply(b.id==='finish')
 if(d.rate){await api('feedback',{q:d.q,rating:+d.rate});$('#feedback').textContent='已记录，谢谢！'}
 if(d.record!==undefined){let h=hist[d.record];if(h.q.startsWith('C'))report(h.q,h.report);else root.innerHTML='<section><h2>'+h.q+' · '+h.score+' 分</h2><pre>'+esc(h.report.sql)+'</pre><p>'+esc(h.report.reason)+'</p>'+start(h.q,'再次练习')+'</section>';window.scrollTo(0,0)}
 }catch(e){toast(e.message)}finally{if(b.id!=='sync'||!watch)b.disabled=false}
})
$('dialog').oncancel=e=>e.preventDefault()
async function boot(){await Locale.init();data=await api('init');if(data.consent===null)$('dialog').showModal();await route('home')}
boot().catch(e=>root.textContent='加载失败，请重新启动 CaseUp。'+e.message)
const group=x=>x.id[0]==='C'?'业务分析':x.group||({'1':'交易','2':'用户','3':'门店','4':'交易','5':'门店','6':'用户','7':'用户','8':'转化','9':'用户','10':'门店','11':'用户','12':'交易','13':'交易','14':'用户','15':'交易','16':'转化','17':'交易','18':'用户','19':'门店','20':'转化','21':'交易','22':'用户','23':'交易','24':'用户','25':'门店','26':'交易','27':'交易','28':'转化','29':'用户','30':'用户','31':'转化'})[x.id.slice(1)]||'综合'
function library(xs){
 root.innerHTML='<section><div class="between"><h2>'+xs.length+' 道'+(page==='sql'?' SQL 练习':'业务面试')+'</h2><small>已完成 '+xs.filter(doneQ).length+' 道</small></div><div class="filters"><input id="search" placeholder="搜索题号、标题或考点"><select id="topicFilter"><option>全部主题</option>'+Array.from(new Set(xs.map(group)),x=>'<option>'+x+'</option>').join('')+'</select><select id="statusFilter"><option>全部进度</option><option>未开始</option><option>待复习</option><option>已达标</option></select></div><div id="matches"></div></section>'
 function refresh(){let ys=xs.filter(x=>(/^[sc]\d+$/i.test($('#search').value.trim())?x.id===$('#search').value.trim().toUpperCase():Locale.bilingualSearch([x.title,x.id,x.prompt,group(x)],$('#search').value))&&(!$('#topicFilter').selectedIndex||group(x)===$('#topicFilter').value)&&(!$('#statusFilter').selectedIndex||$('#statusFilter').selectedIndex===(!result(x.id)?1:done(x.id)?3:2)))
 $('#matches').innerHTML=ys.map(line).join('')||'<p class="note">没有匹配题目，试试其他关键词或进度。</p>'}
 document.querySelectorAll('.filters>*').forEach(e=>e.oninput=refresh);refresh()
}
function doneQ(x){return x.id[0]==='C'?!!result(x.id):done(x.id)}
function dashboard(ss,cs,wrong,next,rad){
 const jobs=rad.jobs.filter(j=>!j.miss),all=ss.concat(cs),completed=all.filter(doneQ).length
 const focus=wrong[0]||next
 const avg=cs.map(x=>result(x.id)?.report?.grades).filter(Boolean)
 let bars=avg.length?avg[0].map((g,i)=>[g.name,avg.reduce((t,r)=>t+r[i].points,0)/avg.length,3]):[...new Set(ss.map(group))].map(t=>[t,ss.filter(x=>group(x)===t&&doneQ(x)).length,ss.filter(x=>group(x)===t).length])
 const cards=bars.map(([k,n,d])=>'<div class="skill"><div class="between"><b>'+k+'</b><small>'+Number(n.toFixed(1))+' / '+d+'</small></div><progress max="'+d+'" value="'+n+'"></progress></div>').join('')
 const routes=[['S8','C1','电商漏斗'],['S6','C2','用户留存'],['S10','C4','门店经营']].map(([a,b,t])=>'<button data-mix="'+b+'" data-start="'+a+'">'+t+'　<small>'+a+' → '+b+'</small></button>').join('')
 root.innerHTML='<div class="overview"><div class="hero"><div class="kicker">'+(wrong.length?'错题回练':'今日推荐')+'　 /　'+focus.id+'</div><h2>'+esc(focus.title)+'</h2><p>'+(wrong.length?'再试一次，用两组样本检查边界。':'查阅模拟数据，解释变化，再接受最多两轮追问。')+'</p>'+start(focus.id,wrong.length?'重做这道题':'进入面试')+'<svg viewBox="0 0 240 200" aria-hidden="true"><circle cx="127" cy="102" r="89" fill="#b5e2eb"/>'+[0,1,2].map((i)=>'<g transform="translate('+(17+i*61)+' '+(125-i*41)+')"><path d="M0 0l31 -16 31 16 -31 16z" fill="'+['#8abff4','#99dccf','#a6edda'][i]+'"/><path d="M0 0l31 16v'+(23+i*31)+'l-31 -16z" fill="'+['#63a7e6','#56c5b4','#53c9a6'][i]+'"/><path d="M62 0l-31 16v'+(23+i*31)+'l31 -16z" fill="'+['#3e8bcf','#269c90','#289f8a'][i]+'"/></g>').join('')+'<path d="M30 86L93 28M65 28h28v28" fill="none" stroke="#2782bd" stroke-width="6" stroke-linecap="round"/></svg></div><section class="total"><small>训练完成度</small><div class="ring" style="--pct:'+completed*100/all.length+'%"><b>'+Math.round(completed*100/all.length)+'%</b></div><span>SQL '+ss.filter(doneQ).length+' / '+ss.length+'　 ·　Case '+cs.filter(doneQ).length+' / '+cs.length+'</span></section></div><div class="overview"><div><section><div class="between"><h3>'+(wrong.length?'优先复习':'练习队列')+'</h3>'+go('sql','全部题目')+'</div>'+[...wrong,...ss.filter(x=>!result(x.id)),...ss.filter(x=>done(x.id))].slice(0,3).map(line).join('')+'</section><section><div class="between"><h3>岗位雷达　<em>'+jobs.length+' 条匹配</em></h3>'+go('jobs','管理订阅')+'</div>'+(jobs.slice().sort((a,b)=>b.first-a.first).slice(0,3).map(j=>'<div class="list"><small>'+esc(j.source)+'　·　'+esc(j.city)+'　·　首次发现 '+date(j.first)+'</small><a target="_blank" rel="noopener" translate="no" href="'+esc(j.link)+'">'+esc(j.title)+' ↗</a></div>').join('')||'<p>暂无匹配，请检查订阅与来源状态。</p>')+'</section></div><div><section><h3>'+(avg.length?'六维能力 · 各题最近一次':'SQL 主题进度')+'</h3>'+cards+'<small>'+(avg.length?'基于已完成的 '+avg.length+' 道 Case，自测参考。':'完成首次面试后，这里将展示六维能力。')+'</small></section><section><div class="between"><h3>模拟面试</h3>'+go('mock','用 JD 和简历练习')+'</div><div class="stack">'+routes+'</div></section></div></div>'
}
let chosen=sessionStorage.getItem('caseupFirm')||'M1',search4={query:'',company:'',kind:''},searchSeq=0
const trackBy=id=>data.tracks.find(t=>t.id===id)
const sourceBy=id=>data.sources.find(s=>s.id===id)
const link4=r=>'<a target="_blank" rel="noopener noreferrer" href="'+esc(r.url)+'">'+esc(r.company+' · '+r.topic)+' ↗</a>'
function knowledgePage(){
 const options=arr=>arr.map(k=>'<option>'+esc(k)+'</option>').join('')
 root.innerHTML='<section><div class="between"><h2>本地知识库</h2>'+go('special','公司专项')+'</div><div class="filters"><input id="kQuery" aria-label="查询知识库" maxlength="120" placeholder="搜索考点、公司、题号"><select id="kCompany" aria-label="按公司查找"><option value="">所有公司与平台</option>'+options([...new Set(data.sources.map(s=>s.company))])+'</select><select id="kKind" aria-label="按题型查找"><option value="">全部类型</option>'+options(['SQL','口述','Case','资料'])+'</select></div><div class="row">'+['回头客','次留','京东 履约','AB测试'].map(k=>'<button data-term="'+k+'">'+k+'</button>').join('')+'<button id="resetKB">清空筛选</button></div><p class="note">离线检索题目与题源摘要。公司表示练习场景或关联资料，社区自述未经企业认证。</p><h3 id="kCount" aria-live="polite"></h3><div id="kRows"></div></section>'
 const fields=[$('#kQuery'),$('#kCompany'),$('#kKind')]
 fields.forEach((e,i)=>{e.value=Object.values(search4)[i];e.oninput=refreshKB})
 refreshKB()
}
async function refreshKB(){
 const seq=++searchSeq
 search4={query:$('#kQuery').value,company:$('#kCompany').value,kind:$('#kKind').value}
 try{
 const {rows,total}=await api('search',search4)
 if(seq!==searchSeq||!$('#kRows'))return
 $('#kCount').textContent=rows.length+' / '+total+' 条匹配'
 $('#kRows').innerHTML=rows.map(x=>{
 const r=sourceBy(x.id),mini=trackBy(x.id)
 let action=r?r.tags.split(' ').filter(question).map(k=>start(k,k+' '+esc(question(k).title))).join(''):mini?'<button class="primary" data-track="'+mini.id+'">进入专项 →</button>':start(x.id)
 return '<article class="list"><small>'+esc(x.id+' · '+(r?r.type+' · '+r.status:'原创模拟 · '+x.kind)+(r?'':'　'+x.companies.slice(0,3).join(' / ')))+'</small><b>'+(r?link4(r):esc(x.title))+'</b><p>'+esc(x.body)+'</p><div class="row">'+action+'</div></article>'
 }).join('')||'<p>未找到相关资料。可换用较短的考点词或清空筛选。</p>'
 }catch(e){toast(e.message)}
}
async function specialPage(fresh=false){
 const t=trackBy(chosen),ver=epoch
 const {saved,ai}=await api('track',{id:t.id})
 if(page!=='special'||ver!==epoch||chosen!==t.id)return
 const s=fresh?{}:saved,ids=t.tags.split(' '),refs=data.sources.filter(r=>r.company===t.company&&r.type==='社区面经')
 const count=ids.filter(k=>doneQ(question(k))).length+Number(!!saved.reply)
 root.innerHTML='<section><div class="between"><h2>选择目标公司</h2>'+go('kb','查知识库')+'</div><div class="firmbar">'+data.tracks.map(a=>'<button aria-pressed="'+(a.id===chosen)+'" data-track="'+a.id+'">'+a.company+'</button>').join('')+'</div><p class="note">按业务场景编排的原创模拟训练，数据为虚构。SQL 通过、Case 完成和口述复盘各计一次。SQL 和 Case 按最近 150 次提交统计。</p></section>'+
 '<div class="trackHero"><div class="kicker">'+t.company+'　/　专项训练</div><h2>'+t.title+'</h2><progress max="4" value="'+count+'"></progress><span> 已完成 '+count+' / 4</span></div>'+
 '<div class="cols"><section><div class="between"><h3>'+t.id+' · 口述模拟</h3>'+(saved.answer?'<button id="redoMini">重新作答</button>':'')+'</div><h2>'+esc(t.prompt)+'</h2>'+
 (s.answer?'<blockquote translate="no">'+esc(s.answer)+'</blockquote><small>'+esc(s.source)+' · 追问</small><h3>'+esc(s.follow)+'</h3><textarea maxlength="1200" id="second4" aria-label="回答追问" placeholder="写下你的验证方法…">'+esc(s.reply||'')+'</textarea><details '+(s.reply?'open':'')+'><summary>对照三个要点自评</summary>'+t.checks.map((k,i)=>'<label class="check4"><input type="checkbox" value="'+i+'" '+(s.checks?.includes(i)?'checked':'')+'> '+esc(k)+'</label>').join('')+'</details><button class="primary" id="save4">保存复盘</button>'+(s.reply?'<p role="status">已保存 · 自评覆盖 '+s.checks.length+' / 3</p>':'')+
 '<h3>相关考点 · 本地检索</h3>'+start(ids[0],'原创 SQL · '+esc(question(ids[0]).title))+(s.refs.length?'':'<small>暂无同公司、同主题的社区面经。</small>')+s.refs.map(sourceBy).filter(Boolean).map(r=>'<div class="list">'+link4(r)+'<p>'+esc(r.drill)+'</p></div>').join(''):
 '<textarea maxlength="1200" id="first4" aria-label="口述思路" placeholder="写出关键指标、判断和验证方法…"></textarea><p><label><input type="checkbox" id="ai4" '+(ai?'':'disabled')+'> 本机 Qwen 追问'+(ai?' · 结合相关考点':' · 暂未就绪，使用题卡')+'</label></p><button class="primary" id="follow4">提交并追问 →</button><small>提交后保存在本机，重新提交会替换该题旧复盘。</small>')+
 '</section><div><section><h3>配套练习</h3>'+ids.map(k=>'<div class="list"><small>'+k+' · '+(doneQ(question(k))?'已完成':'待练习')+'</small>'+start(k,esc(question(k).title))+'</div>').join('')+'</section><section><div class="between"><h3>公司面经库 · '+refs.length+'</h3><button data-findfirm="'+t.company+'">查看全部</button></div>'+'</section></div></div>'
}
async function handle4(b,d){
 if(d.track){chosen=d.track;sessionStorage.setItem('caseupFirm',chosen);await route('special')}
 if(d.findfirm){search4={query:'',company:d.findfirm,kind:'资料'};await route('kb')}
 if(d.term||b.id==='resetKB'){search4={query:Locale.text(d.term||''),company:'',kind:''};knowledgePage()}
 if(b.id==='redoMini')await specialPage(true)
 if(b.id==='follow4'||b.id==='save4'){
  const ver=epoch,id=chosen,first=b.id==='follow4'
  const payload=first?{action:'follow',answer:$('#first4').value,ai:$('#ai4').checked}:{action:'save',reply:$('#second4').value,checks:[...document.querySelectorAll('.check4 input:checked')].map(e=>+e.value)}
  const old=b.firstChild
  b.textContent=payload.ai?'本机模型生成中…':'保存中…'
  try{await api('track',{id,...payload});if(ver===epoch&&id===chosen)await specialPage()}finally{b.replaceChildren(old)}
 }
}
let visibleJobs=[],mockRound=null
function mockPage(jd=''){
 mockRound=null
 root.innerHTML='<section class="tint"><div class="kicker">DA / BA　·　校招面试</div><h2>把岗位要求带进面试</h2><p>5 轮文字练习　·　项目复盘、量化追问、技能匹配、业务场景、方案验证</p></section><section><div class="cols"><label>目标岗位 JD<textarea maxlength="4000" id="jobText" placeholder="粘贴职责和任职要求，也可从岗位雷达直接进入。">'+esc(jd)+'</textarea></label><label>简历项目摘要<textarea maxlength="6000" id="cvText" placeholder="写下你做过的项目、使用的工具和量化结果。请移除个人联系方式。"></textarea></label></div><p class="note">文本仅用于本轮，切换页面后清除。无需姓名、联系方式或证件信息。技能匹配依据关键词，不能代表实际水平。</p><div class="row"><label><input id="useMock" type="checkbox"> 可选：第 2、5 轮启用本机 Qwen 追问，等待约 10 秒后自动使用规则</label></div><div class="row"><button class="primary" id="beginMock">开始面试 →</button><button id="fillMock">填入模拟示例</button>'+go('jobs','选择岗位')+'</div></section>'
}
async function askMock(){
 const ver=epoch
 const fresh=!mockRound
 const draft=fresh?{jd:$('#jobText').value,resume:$('#cvText').value,ai:$('#useMock').checked,answers:[],qs:[]}:{...mockRound,answers:[...mockRound.answers,$('#myReply').value]}
 const {qs,...payload}=draft
 const b=$(fresh?'#beginMock':'#nextMock')
 const old=b.firstChild
 b.textContent=draft.ai&&[1,4].includes(draft.answers.length)?'本机模型准备中，约 10 秒后回退…':'正在准备…'
 let r
 try{r=await api('mock',payload)}finally{b.replaceChildren(old)}
 if(ver!==epoch)return
 mockRound=draft
 const n=draft.answers.length
 if(r.question)draft.qs.push(r.question)
 const log=draft.answers.map((a,i)=>'<p><b>'+(i+1)+'　'+esc(qs[i])+'</b></p><blockquote translate="no">'+esc(a)+'</blockquote>').join('')
 const side='<section><h3>岗位对照</h3><small>简历与 JD 共同提及</small><p>'+esc(r.matched.join(' · ')||'未检出共同关键词')+'</p><small>JD 提到，简历未检出</small><p>'+esc(r.missing.join(' · ')||'暂无')+'</p><small>本轮项目片段</small><blockquote translate="no">'+esc(r.evidence)+'</blockquote></section>'
 const body=r.review?'<h2>本轮复盘</h2><p class="note">只标记关键词出现在哪些轮次，不判断真伪，也不预测录用率。</p>'+r.review.map(x=>'<div class="list"><b>'+esc(x.name)+'</b><small>'+(x.rounds.length?'第 '+x.rounds.join('、')+' 轮提到':'建议补充')+'</small>'+esc(x.tip)+'</div>').join('')+'<h3>匹配练习</h3><div class="row">'+r.practice.map(k=>start(k,k+' '+esc(question(k).title))).join('')+'</div>':'<div class="kicker">第 '+(n+1)+' / 5 轮　·　'+esc(r.source)+'</div><h2>'+esc(r.question)+'</h2><textarea id="myReply" aria-label="我的回答" maxlength="1000" placeholder="说明你的判断、依据和下一步验证…"></textarea><button class="primary" id="nextMock">'+(n===4?'完成并复盘':'提交回答 →')+'</button>'
 root.innerHTML='<div class="cols"><section><progress max="5" value="'+n+'"></progress>'+body+(log?'<details><summary>回顾本轮问答</summary>'+log+'</details>':'')+'</section><div>'+side+go('mock','清除本轮并重来')+'</div></div>'
 if(r.review)mockRound=null
 window.scrollTo(0,0)
}
