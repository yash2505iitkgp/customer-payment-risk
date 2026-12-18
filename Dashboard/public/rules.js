const names={squad:'Squad visit',waitlist:'Squad waitlist',sms_call:'SMS + Call',call:'Call',sms:'SMS',review_balance:'Balance review',review_contact:'Contact review',review_eligibility:'Eligibility review',superseded:'Linked case',no_action:'No action'}
const isCall=r=>['call','sms_call'].includes(r.action), isSMS=r=>['sms','sms_call'].includes(r.action)
const days=(a,b)=>(Date.parse(a)-Date.parse(b))/86400000
function decide(data,{day,min,cost,slots,wait}){
 const rows=[],queue=[]
 for(const [id,user,issued,due,total,risk,onTime,original,month,area,band,unpaid,paid,mobile,history] of data){
  if(issued>day)continue
  const [,linked,balance,older,allowed]=history.findLast(h=>h[0]<=day)
  let action=original,reason={call:'60-day unpaid risk is at least 30%.',sms:'On-time payment probability is below 50%.',review_contact:'Verify contact details.',no_action:'Below contact thresholds.'}[action]
  const set=(a,s)=>{action=a;reason=s},late=days(day,due)
  if(late>=wait&&original==='sms')set('call','SMS proposed at issue. Open balance at the call trigger. Check contact history.')
  if(!mobile&&['sms','call'].includes(action))set('review_contact','Verify the phone number.')
  if(balance===0)set('no_action','Linked payments cover the bill.')
  if(balance===null)set('review_balance','Check payment allocation for unlinked, reversed or other-bill receipts.')
  if(older)set('superseded','Review the more recent overdue bill to avoid duplicate outreach.')
  if(!allowed)set('review_eligibility','Verify account status, disputes and protections.')
  if(risk>=.3&&balance>0&&balance<min&&action==='call')set('sms_call','High risk with a balance below the visit threshold.')
  const r={id,user,issued,due,total,risk,onTime,original,month,area,band,unpaid,paid,mobile,linked,balance,late,action,reason,day}
  if(!older&&allowed&&late>0&&balance>=min&&risk>=.3){r.priority=risk*balance/cost;queue.push(r)}
  rows.push(r)
 }
 const routed=new Set()
 queue.sort((a,b)=>b.priority-a.priority||a.id.localeCompare(b.id)).forEach((r,i)=>{
  r.rank=i+1;r.action=i<slots?'squad':'waitlist'
  r.reason=i<slots?'High risk and significant overdue balance. Staff verification required.':'Eligible, outside available visit capacity.'
  routed.add(r.user)
 })
 for(const r of rows)if(routed.has(r.user)&&(isCall(r)||isSMS(r))){r.action='superseded';r.reason='Coordinate with the existing squad case.'}
 return rows.sort((a,b)=>(a.rank??Infinity)-(b.rank??Infinity)||a.id.localeCompare(b.id))
}
const risks=['<30%','30–<50%','50–<80%','80–<95%','95–100%']
function audit(rows,segment,detail){
 const groups=new Map()
 for(const r of rows){
  const b=r.late>0?r.balance:0
  const risk=risks[[.3,.5,.8,.95,2].findIndex(t=>r.risk<t)]
  const bal=b===null?'Unknown':['0','(0, 2k]','(2k, 5k]','(5k, 15k]','(15k, 50k]','(50k, 150k]','(150k, 300k]','>300k'][[0,2000,5000,15000,50000,150000,300000,Infinity].findIndex(t=>b<=t)]
  const keys=detail?[risk,bal,r[segment]]:[r[segment]],key=keys.join('|')
  if(!groups.has(key))groups.set(key,{keys,sets:Array.from({length:5},()=>new Set())})
  const sets=groups.get(key).sets
  ;[true,isCall(r),isSMS(r),r.rank,r.action==='squad'].forEach((v,i)=>{if(v)sets[i].add(r.user)})
 }
 return [...groups.values()].map(({keys,sets})=>{
  const [n,c,s,q,v]=sets.map(x=>x.size),rate=(x,y)=>y?(100*x/y).toFixed(2):''
  return [...keys,n,c,s,q,v,rate(c,n),rate(s,n),rate(v,n),rate(v,q)]
 }).sort((a,b)=>a.join('|').localeCompare(b.join('|')))
}
function sample(){
 return Array.from({length:480},(_,i)=>{
  const user='D'+String(i+1).padStart(5,'0'),issued='2025-'+(10+i%2)+'-01',due=issued.slice(0,8)+'22'
  const risk=(i*37%100)/100,onTime=(i*53%100)/100,b=500+(i*731%22500),phone=+(i%13!==0)
  const initial=risk>=.3?'call':onTime<.5?'sms':'no_action'
  const history=[[issued,0,b,0,+(i%47!==0)]]
  if(i%4===0||i%17===0)history.push([issued.slice(0,8)+'20',i%4?0:b,i%4?null:0,0,1])
  return [user+'-01',user,issued,due,b,risk,onTime,!phone&&initial!=='no_action'?'review_contact':initial,issued.slice(0,7),i%5<2?'Rural':'Urban',['High','Low','Middle'][i%3],+(risk>(i*23%100)/100),+(onTime>(i*17%100)/100),phone,history]
 })
}
