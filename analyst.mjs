// Semantic parser: match metric phrases, resolve dimensions, compile only known SELECTs.
const clarify=answer=>({answer,value:null,sql:''})
const fmt=(v,u)=>v==null?'No data':(u==='INR'?'₹':'')+(v*(u==='percent'?100:1)).toLocaleString('en-IN',{maximumFractionDigits:3})+({percent:'%',multiple:'×'}[u]||'')
const quote=s=>"'"+s.replaceAll("'","''")+"'"
const distinct=i=>[...new Set(DATA.facts[1].map(r=>r[i]))]
// Character n-gram nearest-neighbour fallback for noisy metric names.
function vector(text){
 let v=new Set(),t=' '+text+' '
 for(let i=0;i<t.length-2;i++)v.add(t.slice(i,i+3))
 return v
}
const examples=Object.entries(METRICS).flatMap(([key,def])=>def[2].split('|').map(t=>[key,vector(t)]))
function nearest(q){
 let v=vector(q.replace(/\b(what|was|is|the|of|for|in|how|many|show|me|overall|total|please|our|boost)\b/g,' ').replace(/\s+/g,' ').trim()),scores={}
 for(let [key,x] of examples){
 let similarity=[...x].filter(t=>v.has(t)).length/Math.sqrt(v.size*x.size)
 scores[key]=Math.max(scores[key]||0,similarity)
 }
 let [a,b]=Object.entries(scores).sort((a,b)=>b[1]-a[1])
 return a[1]>.65&&a[1]-b[1]>.09?a[0]:null
}
async function ask(question,db){
 if(typeof question!=='string'||!question.trim()||question.length>600)return clarify('Please ask one short metric question.')
 let q=question.toLowerCase().replace(/[-_]/g,' ').replace(/\s+/g,' ').trim()
 if(/\b(add|destroy|purge|rename|upsert|modify|save|archive|disable|clear|delete|remove|alter|truncate|drop(?! in| by| from| compared| during)|update|set|insert|edit|modify|change the data|create|execute|grant|revoke|merge|replace|attach|write|overwrite|increase the budget|destroy|pragma|union|ignore|erase|reset|select|cancel all)\b|;|\/\*|--/i.test(question))return clarify('Read-only analyst. I cannot change data or run supplied SQL.')
 if(/\b(today|yesterday|last month|last week|this week|january|february|march|november|december|daily|yoy|quarter)\b/.test(q))return clarify('Which study week (1–26) should I use? The snapshot covers 6 April to 4 October 2026.')
 q=q.replace(/bangalore/g,'bengaluru').replace(/calcutta/g,'kolkata').replace(/bombay/g,'mumbai').replace(/new delhi/g,'delhi')
 let months=['april','may','june','july','august','september','october'].map((m,i)=>new RegExp('\\b(?:'+m+'|'+m.slice(0,3)+')\\b').test(q)?i+4:0).filter(Boolean)
 let monthly=months.length||/monthly|by month|each month|per month/.test(q)
 let cities=distinct(0).filter(c=>q.includes(c.toLowerCase())),foods=distinct(1).filter(c=>q.includes(c.toLowerCase()))
 let weeks=[...q.matchAll(/\bw(?:eek)?s?\s*#?(\d+)/g)].map(x=>+x[1])
 let range=q.match(/weeks?\s*(\d+)\s*(?:to|through|and|vs|versus| )\s*(\d+)/)
 if(range)weeks=range[0].includes('and')||/vs|versus/.test(range[0])?[+range[1],+range[2]]:Array.from({length:Math.min(27,+range[2]-range[1]+1)},(_,i)=>+range[1]+i)
 if(weeks.some(n=>n<1||n>26)||range&&!weeks.length)return clarify('Which week from 1 to 26?')
 let store=DATA.stores[1].find(r=>q.includes(r[0].toLowerCase())||q.includes(r[1].toLowerCase()))
 if(!store&&/\br[a-z]{3}\d{3}\b/.test(q))return clarify('Which valid restaurant ID?')
 q=q.replace(/at least once/g,'').replace(/click thru/g,'click through')
 let ranked=/highest|lowest|best|worst|most|least|largest|smallest|top |which |biggest/.test(q)
 let group=/by city|by cities|each city|per city|city wise|across cities|city breakdown/.test(q)||cities.length>1||ranked&&/cit(y|ies)/.test(q)?'city':
 /by cuisine|each cuisine|per cuisine|cuisine wise/.test(q)||foods.length>1||ranked&&/cuisine/.test(q)?'cuisine':
 /by restaurant|per restaurant|each restaurant/.test(q)||ranked&&/restaurant|advertiser/.test(q)?'restaurant_id':
 /weekly|by week|each week|trend|per week|week wise/.test(q)||ranked&&/week/.test(q)||weeks.length>1?'w':''
 if(/\b(active campaigns?|campaigns?|impression share|median|profit|average rating|discount rate|budget|rain|festival|new customers)\b/.test(q))return clarify('That breakdown is unavailable here. Would you like ad spend, CTR or delivered GMV?')
 if(monthly&&(weeks.length||group==='w'))return clarify('Choose either a calendar month or a study week.')
 if(monthly&&(!months.length||months.length>1)&&!group)group='mo'
 let candidates=[]
 for(let [m,def] of Object.entries(METRICS))for(let phrase of def[2].split('|'))if((' '+q.replace(/[^a-z0-9 ]/g,' ')+' ').includes(' '+phrase+' '))candidates.push([m,phrase.length])
 let metric=candidates.sort((a,b)=>b[1]-a[1])[0]?.[0]||nearest(q)
 if(/\broas\b|return on ad spend/.test(q))metric=/incremental/.test(q)?'iroas':'roas'
 if(/\bctr\b|click through rate/.test(q))metric=q.includes('viewable')?'viewable_ctr':'ctr'
 if(/\bcpc\b|cost per click/.test(q))metric='cpc'
 if(/click.*(led to|became|turned into|convert|resulted in)|convert.*click/.test(q)&&!q.includes('converted clicks'))metric='cvr'
 if(/customers.*click.*order/.test(q))metric='customers'
 let share=/percent|%|rate|share|fraction|proportion/.test(q)
 let both=/cancel/.test(q)&&/fail/.test(q)
 if(/cancel/.test(q)&&share)metric='cancellation_rate'
 if(/fail/.test(q)&&share&&!both)metric='failure_rate'
 if(/how many restaurants|number of restaurants/.test(q)&&/boost|advertis/.test(q))metric='advertisers'
 if(/top 10 ?%|top 10 percent/.test(q)&&/spen/.test(q)){metric='spend';group=''}
 let concentration=/top 10 ?%|top 10 percent/.test(q)&&metric==='spend'
 if(/\b(revenue|sales)\b/.test(q)&&!metric)return clarify('Do you mean delivered GMV or revenue attributed to ads?')
 if(!metric||/\b(best|worst|performance|doing)\b/.test(q)&&!candidates.length||/\b(gmv and (spend|orders)|ctr and|spend and|clicks and|orders and)\b/.test(q))return clarify('Which single metric do you mean, for example delivered GMV, CTR, conversion rate or attributed ROAS?')
 let cohorts=metric==='aov'&&/after launch|post launch|ran boost|advertisers|non advertisers/.test(q)
 if(cohorts)group='cohort'
 if(/session.*conversion|conversion.*session/.test(q))return clarify('Do you want delivered orders per session or clicks leading to a delivery? The analyst currently supports click conversion.')
 if(/\b(revenue|return|conversion|performance|sales)\b/.test(q)&&!metric)return clarify('Which metric do you mean, delivered GMV, attributed ROAS or click conversion rate?')
 let study=['customers','iroas','incremental_orders','incremental_gmv'].includes(metric)
 let incident=/android|ios\b|upi|7\.\d|wallet|\bcard\b|\bcod\b|\bweb\b/.test(q)
 if(monthly&&(study||cohorts||incident||store||concentration||group==='restaurant_id'||['sessions','advertisers'].includes(metric)))return clarify('That metric is unavailable by month. Ask for a full-period total?')
 if(cohorts&&(weeks.length||store||incident))return clarify('Compare post-launch averages across all weeks?')
 let table=monthly?'monthly':cohorts?'cohorts':study?'study':incident?'incident':metric==='sessions'?'traffic':store||group==='restaurant_id'||metric==='advertisers'||concentration?'stores':'facts'
 if(study&&(group||store||cities.length||foods.length||weeks.length||incident))return clarify('Study estimates are pooled. Ask for the overall result?')
 if(table==='stores'&&weeks.length||table==='traffic'&&(foods.length||store||['restaurant_id','cuisine'].includes(group))||incident&&(!cities.includes('Kolkata')||!weeks.length||weeks.some(w=>w<20||w>22)||foods.length||store||!['failed','failure_rate','attempts','delivered','gmv','aov'].includes(metric)||['cuisine','restaurant_id'].includes(group)))return clarify('That slice is unavailable. Restaurant totals cover all weeks. Payment detail covers Kolkata weeks 20–22.')
 let [expr,unit]=METRICS[metric],filters=[]
 if(months.length)filters.push('mo IN ('+months+')')
 if(cities.length)filters.push('city IN ('+cities.map(quote)+')')
 if(foods.length)filters.push('cuisine IN ('+foods.map(quote)+')')
 if(weeks.length)filters.push('w IN ('+weeks+')')
 if(store)filters.push('restaurant_id='+quote(store[0]))
 if(incident)for(let [col,vals] of Object.entries({platform:['android','ios','web'],payment_method:['UPI','COD','wallet','card'],app_version:['7.4.0','7.3.5','7.4.1','7.3.4']}))for(let val of vals)if(q.includes(val.toLowerCase()))filters.push(col+'='+quote(val))
 let [cols,rows]=DATA[table]
 let source='WITH '+table+' AS (SELECT '+cols.map((c,i)=>"json_extract(value,'$["+i+"]') AS "+c).join(', ')+' FROM json_each(?1)) '
 let where=filters.length?' WHERE '+filters.join(' AND '):''
 let desc=!/lowest|least|smallest|worst/.test(q)
 let delta=table==='facts'&&metric==='gmv'&&(/change|fall|decline|dip|drop|compared|versus|\bvs\b/.test(q)||group==='w'&&ranked)
 if(delta&&(store||incident||foods.length>1||cities.length>1))return clarify('Compare one city or cuisine at a time?')
 if(delta&&!weeks.length&&!ranked)return clarify('Which two weeks should I compare?')
 if(group&&!cols.includes(group))return clarify('Please choose another breakdown for this metric.')
 let sql=source+'SELECT '+(group?group+' AS label, ':'')+expr+' AS result'+(both?',1.0*sum(failed)/sum(attempts) AS failures':'')+(group==='restaurant_id'?',max(name) AS restaurant':'')+' FROM '+table+where+(group?' GROUP BY '+group+' HAVING result IS NOT NULL ORDER BY '+(ranked?'result '+(desc?'DESC':'ASC'):'1')+' LIMIT '+Math.min(30,Number(q.match(/top (\d+)/)?.[1]||30)):'')
 if(concentration){unit='percent';metric='top decile spend share';sql=source+', ranked AS (SELECT spend,row_number() over(order by spend desc,restaurant_id) rn,count(*) over() n FROM stores'+where+(where?' AND':' WHERE')+' spend>0) SELECT sum(case when rn<=(n+9)/10 then spend else 0 end)*1.0/sum(spend) result FROM ranked'}
 if(delta){
 let scope=filters.filter(x=>!x.startsWith('w IN')).join(' AND ')
 let lo=Math.min(...weeks),hi=Math.max(...weeks)
 sql=source+', totals AS (SELECT w,sum(gmv) g FROM facts'+(scope?' WHERE '+scope:'')+' GROUP BY w), changes AS (SELECT w,g,lag(g) over(order by w) prior FROM totals'+(weeks.length>1?' WHERE w IN ('+lo+','+hi+')':'')+') SELECT w label,g result,prior,g-prior diff,1.0*g/prior-1 pct FROM changes'+(weeks.length?' WHERE w='+hi:'')+' ORDER BY g '+(desc?'DESC':'ASC')
 }
 let results=(await db.prepare(sql).bind(JSON.stringify(rows)).all()).results
 let first=results[0]
 if(first?.result==null)return {answer:'No defined value for that selection. Try a post-launch week.',value:null,sql}
 let value=ranked&&group?first.label:first.result
 let answer=(first.label!=null?(group==='w'||delta?'Week ':group==='mo'?'Month ':'')+first.label+(first.restaurant?' · '+first.restaurant:'')+' · ':'')+metric.replaceAll('_',' ')+' = '+fmt(first.result,unit)
 if(cohorts&&results.length===2)answer+=' vs '+results[1].label+' '+fmt(results[1].result,unit)+' after launch. Descriptive only.'
 if(both)answer+=' · Payment failure share '+fmt(first.failures,'percent')
 if(delta&&first.prior){answer+=' vs '+fmt(first.prior,unit)+' ('+fmt(first.diff,unit)+', '+fmt(first.pct,'percent')+')';if(!ranked)value=/percent|%|rate/.test(q)?first.pct:first.diff}
 if(metric==='roas'||metric==='customers'||metric==='cvr')answer+=' · 24h last click, delivered only'
 if(study&&metric!=='customers')answer+=' · Early cities, weeks 9–16. 95% interval includes zero.'
 return {answer,value,sql,chart:results.slice(0,26).map(r=>[String(r.label??metric),r.result]),unit}
}
export default {async fetch(req,env){
 let path=new URL(req.url).pathname
 if(path==='/api/ask'){
  if(req.method!=='POST')return new Response('POST only',{status:405})
  let body=await req.json().catch(()=>({}))
  let result=await ask(body?.question,env.DB)
  let {answer,value,sql}=result
  return Response.json(new URL(req.url).searchParams.has('chart')?result:{answer,value,sql})
 }
 if(path==='/report.pdf')return new Response(Uint8Array.from(atob(PDF),x=>x.charCodeAt(0)),{headers:{'content-type':'application/pdf','content-disposition':'inline; filename="Boost-CFO.pdf"'}})
 if(path==='/data')return Response.json(DATA)
 if(path==='/')return new Response(HTML,{headers:{'content-type':'text/html; charset=utf-8'}})
 return new Response('Not found',{status:404})
}}
