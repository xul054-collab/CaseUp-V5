// Local dictionaries only. Localize text nodes in place so changing language
// never restarts an interview, resets a form or replaces the editor.
const Locale=(()=>{
 const key='caseup.language'
 const labels=Object.create(null)
 const texts=new WeakMap(),attributes=new WeakMap()
 const inputs=['aria-label','placeholder','title']
 const valid=v=>['en','zh','auto'].includes(v)?v:'auto'
 let preference='auto'
 try{preference=valid(localStorage.getItem(key))}catch{}
 function preferred(languages){
   for(const value of languages){
     const primary=value.toLowerCase().split(/[-_]/)[0]
     if(primary==='zh'||primary==='en')return primary
   }
   return 'en'
 }
 const browserLang=()=>preferred([navigator.language,...(navigator.languages||[])].filter(Boolean))
 const lang=()=>preference==='auto'?browserLang():preference
 const english=()=>lang()==='en'
 const patterns=[
   [/^(\d+) 道 SQL 练习$/,n=>n+' SQL exercises'],
   [/^(\d+) 道业务面试$/,n=>n+' business cases'],
   [/^已完成 (\d+) 道$/,n=>n+' completed'],
   [/^已完成 (\d+) \/ 4$/,n=>n+' / 4 complete'],
   [/^(\d+(?: \/ \d+)?) 条匹配$/,n=>n+' matches'],
   [/^(\d+ \/ \d+) 条资料$/,n=>n+' sources'],
   [/^(\d+) 列$/,n=>n+' columns'],
   [/^(\d+) 行(?: 已核对 (.+))?$/,(n,v)=>n+(n==='1'?' row':' rows')+(v?' · Verified '+v:'')],
   [/^(\d+) 分$/,n=>n+' pts'],
   [/^我的订阅 · (\d+) 家可选$/,n=>'Subscriptions · '+n+' companies'],
   [/^(正在同步…\s*)?匹配 (\d+) 条 · 本轮新增 (\d+)$/,(busy,n,add)=>(busy?'Syncing… ':'')+n+' matches · '+add+' new'],
   [/^(.+?)　上次成功 (.+)$/,(s,t)=>en(s)+' · Last success '+en(t)],
   [/^首次发现 (.+)$/,t=>'First seen '+en(t)],
   [/^命中 (.+)$/,s=>'Matched '+s],
   [/^今日推荐\s*\/\s*(\w+)$/,k=>'Today’s pick / '+k],
   [/^错题回练\s*\/\s*(\w+)$/,k=>'Review / '+k],
   [/^基于已完成的 (\d+) 道 Case，自测参考。$/,n=>'For self-assessment, based on '+n+' completed cases.'],
   [/^已保存 · 自评覆盖 (\d+) \/ 3$/,n=>'Saved · '+n+' / 3 covered'],
   [/^第 (\d+) \/ 5 轮$/,n=>'Round '+n+' of 5'],
   [/^第 ([\d、]+) 轮提到$/,n=>'Mentioned in rounds '+n.replaceAll('、',', ')],
   [/^简历中提到「([\s\S]+)」。请说明业务目标、你负责的环节和最终产出。$/,x=>'Your resume mentions “'+x+'”. What was the business goal, what did you own and what did you deliver?'],
   [/^「(.+)」的口径、基线和观察周期是什么？如何拆出你本人的贡献？$/,x=>'How did you define “'+x+'”? What was the baseline and observation window? How did you isolate your contribution?'],
   [/^你刚才提到「([\s\S]+)」。用什么指标和基线验证这一点？$/,x=>'You mentioned “'+x+'”. What metric and baseline would you use to validate that?'],
   [/^JD 提到了(.+)，简历中未检出相关词。你是否接触过？若没有，请讲一个可迁移的经验。$/,x=>'The job mentions '+en(x).toLowerCase()+' but your resume has no matching term. What experience or transferable skills could you bring?'],
   [/^首答 (\d+) 分\s*·\s*查阅 (.+)$/,(n,v)=>'First answer '+n+' pts · Data checked '+en(v)],
   [/^优先改进「(.+?)」\s*(.+)$/,(s,t)=>'Focus on '+en(s).toLowerCase()+'. '+en(t)],
   [/^追问 (\d+)$/,n=>'Follow-up '+n],
   [/^练习 (.+)$/,s=>'Practice '+en(s)],
   [/^([SCM]\d+)\s+(?!·)(.+)$/,(k,s)=>k+' '+en(s)],
   [/^(.+?)\s+([→↗])$/,(s,a)=>en(s)+' '+a],
   [/^(.+?)　／?\/　(.+)$/,(a,b)=>en(a)+' / '+en(b)],
   [/^(.+?)　(.+)$/,(a,b)=>en(a)+'  '+en(b)],
   [/^(.+) · (.+)$/,(a,b)=>en(a)+' · '+en(b)],
   [/^(.+) \/ (.+)$/,(a,b)=>en(a)+' / '+en(b)]
 ]
 function en(src){
   if(labels[src])return labels[src]
   if(!/[\u3400-\u9fff]/.test(src)||src.length>700)return src
   for(const [re,fn] of patterns){
     const m=re.exec(src)
     if(m)return fn(...m.slice(1))
   }
   return src
 }
 function text(s){return english()?en(s):s}
 function visit(node){
   if(node.nodeType===Node.TEXT_NODE){
     const original=texts.get(node)??node.nodeValue
     if(!/[\u3400-\u9fff]/.test(original))return
     const raw=original.trim()
     const translated=english()?original.replace(raw,()=>en(raw)):original
     if(translated!==node.nodeValue){texts.set(node,original);node.nodeValue=translated}
     return
   }
   if(node.nodeType!==Node.ELEMENT_NODE||node.matches('pre,script,style,svg,table,[translate="no"],.locale'))return
   // Form values, keys, table cells and SQL literals are language-neutral data.
   if(node.tagName==='OPTION'&&!node.hasAttribute('value'))node.value=node.textContent
   if(node.matches('textarea,input,select,button,[title],[aria-label]')){
     for(const attr of inputs){
       if(!node.hasAttribute(attr))continue
       if(!attributes.has(node))attributes.set(node,{})
       const attrs=attributes.get(node)
       attrs[attr]??=node.getAttribute(attr)
       node.setAttribute(attr,text(attrs[attr]))
     }
     if(node.tagName==='TEXTAREA')return
   }
   for(const child of node.childNodes)visit(child)
 }
 function refresh(){
   document.documentElement.lang=english()?'en':'zh-CN'
   document.title=english()?'CaseUp · Analytics interview practice':'CaseUp · 分析面试训练'
   for(const el of document.querySelectorAll('.locale select')){
     el.value=preference
     el.setAttribute('aria-label',english()?'Language':'语言')
     el.options[0].textContent=(english()?'Auto':'自动')+' · '+(browserLang()==='en'?'English':'中文')
   }
   visit(document.body)
 }
 function change(value){
   preference=valid(value)
   try{localStorage.setItem(key,preference)}catch{}
   refresh()
 }
 async function init(){
   const packs=await Promise.all(['en.json','sql.en.json','cases.en.json'].map(async name=>{
     const response=await fetch('/'+name)
     if(!response.ok)throw Error(name)
     return response.json()
   }))
   Object.assign(labels,...packs)
   for(const el of document.querySelectorAll('.locale select'))el.addEventListener('change',()=>change(el.value))
   addEventListener('languagechange',refresh)
   addEventListener('storage',e=>{
     if(e.key===key||e.key===null){preference=valid(e.newValue);refresh()}
   })
   refresh()
   // Only new UI fragments are localized. Editing text, code or form values is never observed.
   new MutationObserver(changes=>{
     for(const c of changes){
       if(c.target.closest('pre,script,style,svg,table,textarea,[translate="no"],.locale'))continue
       for(const node of c.addedNodes)visit(node)
     }
   }).observe(document.body,{childList:true,subtree:true})
 }
 function bilingualSearch(fields,query){
    const q=query.trim().toLowerCase()
    return !q||fields.some(v=>v&&(String(v).toLowerCase().includes(q)||en(String(v)).toLowerCase().includes(q)))
 }
 return {init,english,text,en,preferred,bilingualSearch}
})()
