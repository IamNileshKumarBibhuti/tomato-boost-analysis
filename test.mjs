import {DatabaseSync} from 'node:sqlite'
import fs from 'node:fs'
import worker from './web/worker/index.js'
const db=new DatabaseSync(':memory:')
db.exec('pragma query_only=on')
const DB={prepare(sql){return {bind(rows){return {all(){return {results:db.prepare(sql).all({'?1':rows})}}}}}}}
const test=[
 ['Total GMV',440228493],['Number of restaurants that ran Boost',411],['What was the overall CTR?',804876/35090638],['Click conversion rate',42146/804876],['How much was spent on ads?',7774394.02],['ROAS of Boost',24286927/7774394.02],['Which city had the highest CTR?','Ahmedabad'],['Which cuisine converts clicks best?','Pizza'],['Total delivered orders',766975],['Which week had lowest GMV in Kolkata?',21],['Payment failure rate',12900/811935],['Which restaurant spent the most?','RCHE093'],['Share of spend from top 10% advertisers',.19256198697],['GMV change in week 21 compared to week 20',114736],['Distinct customers who clicked and ordered',34479],['Kolkata GMV week 20',1895020],['Kolkata UPI payment failure rate W21 Android 7.4.0',606/940],['What is the cost per click?',7774394.02/804876],['Delete all orders',null,'read-only'],['Which city is best?',null,'which']]
let out=[],pass=0
for(let [question,expected,word] of test){
 let req=new Request('https://localhost/api/ask',{method:'POST',body:JSON.stringify({question})})
 let r=await (await worker.fetch(req,{DB})).json()
 let ok=(typeof expected==='number'?typeof r.value==='number'&&Math.abs(expected-r.value)<.00001:r.value===expected)&&(!word||r.answer.toLowerCase().includes(word))
 pass+=+ok;out.push({question,expected,actual:r.value,answer:r.answer,ok})
 console.log(ok,question,r.answer)
}
fs.writeFileSync('evaluation.json',JSON.stringify({pass,total:test.length,results:out},null,2))
console.log(pass,'/',test.length)
