function lookup(){
 const samples=['sms','call','sms_call','squad','waitlist'].map(a=>rows.find(r=>r.action===a)).filter(Boolean)
 $('view').innerHTML=`<article><form id="search" class="actions"><input id="query" aria-label="Bill ID or consumer ID" placeholder="Bill ID or consumer ID"><button class="primary">Find across months</button></form><p>Try a case from this selection</p><div class="actions">${samples.map(r=>`<button data-id="${r.id}">${names[r.action]} · ${r.id}</button>`).join('')}</div></article><div id="found"></div>`
 $('query').value=query
 $('search').onsubmit=e=>{e.preventDefault();query=$('query').value.trim().toUpperCase();lookup()}
 $('view').querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{query=b.dataset.id;lookup()})
 if(!query)return
 const found=all.filter(r=>r.id===query||r.user===query).sort((a,b)=>b.issued.localeCompare(a.issued))
 $('found').innerHTML=found.length?found.map((r,i)=>`<article><div class="row"><h2>${r.id} &nbsp; · &nbsp; ${names[r.action]}</h2><span class="tag">Issued ${r.issued} &nbsp; / &nbsp; Due ${r.due}</span></div><p>${r.reason}</p>${cards([['Open balance',money(r.balance)],['60-day unpaid risk',pct(r.risk)],['Paid by due date',pct(r.onTime)],['Days past due',Math.max(0,r.late)]])}<p>At issue · ${names[r.original]} &nbsp; / &nbsp; Total ${money(r.total)} &nbsp; / &nbsp; Linked payments ${money(r.linked)} ${r.rank?' / Rank '+r.rank+' · Priority '+r.priority.toFixed(2):''}</p><div id="follow${i}"></div></article>`).join(''):'<p>No bill found by this date. Check the ID or review date.</p>'
 found.forEach((r,i)=>follow(r,$('follow'+i)))
}
function follow(r,box){
 const calls=['Call answered','Call unanswered'],stages={call:calls,sms:['SMS sent',...calls],sms_call:['SMS sent',...calls],squad:['Squad visited']}[r.action]
 if(!stages)return
 box.innerHTML='<h3>After-action follow-up</h3><p>Scenario preview only · Changes are temporary</p><label>Last action<select>'+options(['Select action',...stages])+'</select></label><div></div>'
 const stage=box.querySelector('select'),extra=box.lastElementChild
 stage.onchange=()=>{
  extra.innerHTML=''
  if(!stage.selectedIndex)return
  const visit=r.action==='squad',date=`<label>Date of ${visit?'visit':'last action'}<input type="date" min="${r.issued}" max="${r.day}"></label>`
  if(visit){extra.innerHTML=date;return}
  extra.innerHTML=`<div class="grid">${date}<label>Payment status<select>${options(['Unconfirmed','Still unpaid','Partly paid','Fully paid'])}</select></label><label style="display:none">Remaining balance (₹)<input type="number" min="0" step=".01"></label></div><div class="note"></div>`
  const [dateInput,amount]=extra.querySelectorAll('input'),pay=extra.querySelector('select')
  function change(){
   const sms=stage.value==='SMS sent',partial=pay.selectedIndex===2,remaining=partial?+amount.value:r.balance
   amount.parentElement.style.display=partial?'grid':'none'
   function message(){
    if(pay.selectedIndex===3)return 'Closed) Payment complete. Stop follow-up.'
    if(!pay.selectedIndex)return 'Verify payment) Confirm the current balance.'
    if(partial&&!(remaining>0&&remaining<r.balance))return 'Check balance) Enter a positive amount below the previous balance.'
    if(!dateInput.value||!dateInput.validity.valid)return 'Check date) Choose an action date between issue and review.'
    const delay=sms?policy.sms:policy.call
    if(days(r.day,dateInput.value)<delay)return 'Wait for payment) Recheck on '+new Date(Date.parse(dateInput.value)+delay*86400000).toISOString().slice(0,10)+' before '+(sms?'calling.':'squad review.')
    if(sms)return r.mobile?'Call) Confirm the balance before calling.':'Contact review) Check mobile number.'
    const why=[r.late<=0&&'not overdue',remaining<policy.min&&'balance below minimum',r.risk<.3&&'risk below 30%'].filter(Boolean)
    if(why.length)return 'Squad review on hold) '+why.join(' · ')
    return 'Refresh squad ranking) Confirm the ledger and capacity before allocating a visit.'
   }
   extra.lastElementChild.textContent='Next action ('+message()
  }
  extra.oninput=change;change()
 }
}
function shadow(){
 $('view').innerHTML='<p>Historical outcomes are used for evaluation only. Lower Brier scores indicate smaller probability errors.</p>'+[['60-day unpaid','risk','unpaid'],['Paid by due date','onTime','paid']].map(([t,p,y])=>{
 const rate=rows.reduce((a,r)=>a+r[y],0)/rows.length,error=rows.reduce((a,r)=>a+(r[p]-r[y])**2,0)/rows.length
 return '<article><h2>'+t+'</h2>'+cards([[local?'Verified outcomes':'Sample outcomes',num(rows.length)],['Observed rate',pct(rate)],['Brier score',error.toFixed(4)]])+'</article>'
 }).join('')+'<article><h2>Staff action coverage</h2>'+cards([['Recorded','0'],['Missing',num(rows.length)],['Coverage','0%']])+'<p>No staff action logs in this snapshot. Actual outreach and collection impact are unknown.</p></article>'
}
function fairness(){
 $('view').innerHTML=`<article><div class="row"><h2>Recommendation rates</h2><select id="segment" aria-label="Segment"><option>Urban / rural</option><option>Socio-economic band</option></select></div><p>Groups are joined after ranking. Call and SMS use unique consumers. Combined actions count in both. Selection uses ranked candidates.</p><div id="summary"></div></article><article><div class="row"><h2>Compare similar cases</h2><select id="riskFilter" aria-label="Risk band">${options(['All risk bands',...risks])}</select></div><p>Each person counts once per range. A dash indicates no candidates. Small groups can vary widely.</p><div id="detail"></div><div class="actions"><button id="totals">Export both segments</button><button id="bands">Export all bands</button></div></article>`
 const heads=['Group','Consumers','Calls','SMS','Candidates','Selected','Call %','SMS %','Visit %','Selection %'],more=['Risk','Overdue ₹',...heads]
 function draw(){
 const seg=$('segment').selectedIndex?'band':'area',summary=audit(rows,seg,false)
 $('summary').innerHTML=summary.map((r,i)=>r[4]?bar(r[0],r[5],r[4],i):'').join('')+table(heads,summary)
 $('detail').innerHTML=table(more,audit(rows,seg,true).filter(x=>!$('riskFilter').selectedIndex||x[0]===$('riskFilter').value))
 }
 $('segment').onchange=$('riskFilter').onchange=draw;draw()
 for(const detail of [true,false])$(detail?'bands':'totals').onclick=()=>download(detail?'fairness_bands':'fairness',[['Segment',...(detail?more:heads)],...['band','area'].flatMap(s=>audit(rows,s,detail).map(r=>[s,...r]))])
}
refresh()
