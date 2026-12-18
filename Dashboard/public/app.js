const $=id=>document.getElementById(id),num=n=>n.toLocaleString('en-US'),pct=n=>(100*n).toFixed(1)+'%',money=n=>n==null?'Check balance':'₹'+n.toLocaleString('en-IN',{maximumFractionDigits:2})
const colors=['#71e2c1','#8fb7ff','#c0a3ff','#ffbe78','#70d3ee','#ffa6b0','#c7d0e0','#9eabc3','#89dba6']
const tabs=['Overview','Bill lookup','Squad visits','Shadow comparison','Fairness audit']
const options=(arr,i=0)=>arr.map((x,j)=>'<option '+(i===j?'selected':'')+'>'+x+'</option>').join('')
const cards=items=>'<div class="grid">'+items.map(([title,value,sub],i)=>`<div class="card" style="--accent:${colors[i%4]}">${title}<b>${value}</b>${sub||''}</div>`).join('')+'</div>'
const table=(heads,rows)=>'<div class="scroll"><table><thead><tr>'+heads.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+(x===''?'—':x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
let data=sample(),all,rows,tab=0,query='',policy,local=false
$('fields').innerHTML=[['min','Minimum overdue (₹)',2000,1],['cost','Visit cost (₹)',200,1],['slots','Visit slots',50,0],['wait','Call trigger (days overdue)',5,1],['sms','SMS to call (days)',7,0],['call','Call to squad review (days)',0,0]].map(([id,t,v,m])=>`<label>${t}<input id="${id}" type="number" required min="${m}" value="${v}"></label>`).join('')
function settings(){return Object.fromEntries([...$('policy').querySelectorAll('input')].map(e=>[e.id,e.type==='date'?e.value:+e.value]))}
policy=settings()
$('settings').onclick=()=>{for(const key in policy)$(key).value=policy[key];$('panel').showModal()}
$('close').onclick=()=>$('panel').close()
$('policy').onsubmit=e=>{e.preventDefault();policy=settings();$('panel').close();refresh()}
$('open').onclick=()=>$('file').click()
$('file').onchange=async e=>{
 try{
 const arr=JSON.parse(await e.target.files[0].text())
 const date=x=>typeof x==='string'&&/^\d{4}-\d\d-\d\d$/.test(x)&&Number.isFinite(Date.parse(x))
 if(!Array.isArray(arr)||!arr.length||!arr.every(r=>Array.isArray(r)&&r.length===15&&[0,1,7,8,9,10].every(i=>typeof r[i]==='string'&&/^[\w -]+$/.test(r[i]))&&date(r[2])&&date(r[3])&&[4,5,6,11,12,13].every(i=>Number.isFinite(r[i]))&&Array.isArray(r[14])&&r[14].length&&r[14][0][0]===r[2]&&r[14].every(h=>Array.isArray(h)&&h.length===5&&date(h[0])&&h.slice(1).every(v=>v===null||Number.isFinite(v)))))throw Error()
 data=arr;local=true;query='';tab=0;$('mode').textContent='Local data · '+num(data.length);$('month').innerHTML='';refresh()
 }catch{alert('Choose the supplied Bills-private.json file.')}
 e.target.value=''
}
function refresh(){
 $('day').min=data.reduce((min,r)=>r[2]<min?r[2]:min,'2025-12-16')
 if(policy.day<$('day').min)policy.day=$('day').min
 all=decide(data,policy)
 const months=['All months',...new Set(all.map(r=>r.month).sort())]
 $('month').innerHTML=options(months,Math.max(0,months.indexOf($('month').value)))
 render()
}
$('month').onchange=()=>{query='';render()}
function render(){
 rows=all.filter(r=>$('month').selectedIndex===0||r.month===$('month').value)
 const count=f=>num(rows.filter(f).length)
 $('title').textContent=tabs[tab]
 $('stats').innerHTML=cards([['Bills issued',num(rows.length),num(new Set(rows.map(r=>r.user)).size)+' consumers'],['Calls proposed',count(isCall),'Includes SMS + Call'],['SMS proposed',count(isSMS),'Includes SMS + Call'],['Squad visits',count(r=>r.action==='squad'),num(policy.slots)+' slots across all months']])
 $('status').textContent=(local?'Local replay':'Synthetic preview')+'   /   '+policy.day+'   ·   '+count(r=>r.action==='waitlist')+' waitlisted   ·   '+count(r=>r.action.startsWith('review'))+' need checks'
 $('tabs').innerHTML=tabs.map((t,i)=>`<button class="${i===tab?'active':''}">${t}</button>`).join('')
 Array.from($('tabs').children).forEach((b,i)=>b.onclick=()=>{tab=i;render()})
 ;[overview,lookup,squad,shadow,fairness][tab]()
}
function download(title,lines){
 const csv=lines.map(line=>line.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv'}));a.download=title+'_'+policy.day+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function bar(name,n,total,i){return `<div class="bar"><span>${name}</span><div class="track"><i style="width:${100*n/total}%;background:${colors[i]}"></i></div><b>${num(n)}</b><div class="dim">${pct(n/total)}</div></div>`}
function overview(){
 const counts=Object.keys(names).map(k=>[k,rows.filter(r=>r.action===k).length]).filter(x=>x[1]).sort((a,b)=>b[1]-a[1])
 $('view').innerHTML=`<div class="split"><article><h2>Action breakdown</h2><p>One recommendation per bill</p>${counts.map(([k,n],i)=>bar(names[k],n,rows.length,i)).join('')}<p>Linked cases help avoid duplicate outreach. Balance review requires payment reconciliation.</p></article><article id="list"></article></div>`
 list('Collection worklist',['All actions',...counts.map(([k])=>names[k])],rows)
}
function squad(){
 const pool=rows.filter(r=>r.rank)
 $('view').innerHTML='<article><h2>Visit priority</h2><p>60-day risk × overdue balance ÷ visit cost. Only eligible overdue cases at or above 30% risk and '+money(policy.min)+' qualify. Staff approval required.</p>'+cards([['Candidates',num(pool.length)],['Waitlist',num(pool.filter(r=>r.action==='waitlist').length)],['Proposed spend',money(policy.cost*pool.filter(r=>r.action==='squad').length)]])+'</article><article id="list"></article>'
 list('Squad queue',['Squad visit','Squad waitlist','All candidates'],pool)
}
function list(title,choices,source){
 $('list').innerHTML=`<div class="row"><h2>${title}</h2><div class="actions"><select aria-label="Filter action" id="filter">${options(choices)}</select><button id="csv">Export CSV</button></div></div><div id="table"></div>`
 let page=0
 function draw(){
 const f=$('filter').value,items=source.filter(r=>f.startsWith('All ')||names[r.action]===f)
 const slice=items.slice(page*10,page*10+10)
 $('table').innerHTML=(items.length?table(['Bill ID','Recommendation','Balance','60d risk','Rank','Priority','Days past due','Reason'],slice.map(r=>[`<button class="link">${r.id}</button>`,names[r.action],money(r.balance),pct(r.risk),r.rank||'',r.priority?.toFixed(2)||'',r.late,r.reason])):'<p>No matching bills</p>')+`<div class="row"><span class="dim">${items.length?page*10+1:0}–${page*10+slice.length} of ${num(items.length)}</span><div><button id="prev">Previous</button> <button id="next">Next</button></div></div>`
 $('table').querySelectorAll('.link').forEach(b=>b.onclick=()=>{query=b.textContent;tab=1;render()})
 $('prev').disabled=!page;$('next').disabled=page*10+10>=items.length
 $('prev').onclick=()=>{page--;draw()};$('next').onclick=()=>{page++;draw()}
 $('csv').onclick=()=>download(title,[['bill_id','consumer_id','recommended_action','reason','issue_action','due_date','review_date','days_past_due','total_payable','linked_paid','balance','p_unpaid_at_60d','p_paid_by_due','rank','squad_priority'],...items.map(r=>[r.id,r.user,names[r.action],r.reason,r.original,r.due,r.day,r.late,r.total,r.linked,r.balance,r.risk,r.onTime,r.rank,r.priority])])
 }
 $('filter').onchange=()=>{page=0;draw()};draw()
}

