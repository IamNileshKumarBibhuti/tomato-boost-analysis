import {createServer} from 'node:http'
import {DatabaseSync} from 'node:sqlite'
import worker from './web/worker/index.js'
const db=new DatabaseSync(':memory:')
db.exec('pragma query_only=on')
const DB={prepare(sql){return {bind(rows){return {all(){return {results:db.prepare(sql).all({'?1':rows})}}}}}}}
createServer(async(req,res)=>{
 try{
  const chunks=[]
  for await(const chunk of req)chunks.push(chunk)
  const request=new Request(new URL(req.url,'http://localhost:8787'),{method:req.method,body:chunks.length?Buffer.concat(chunks):undefined})
  const result=await worker.fetch(request,{DB})
  res.writeHead(result.status,Object.fromEntries(result.headers))
  res.end(Buffer.from(await result.arrayBuffer()))
 }catch{res.writeHead(400);res.end('Invalid request')}
}).listen(8787,'127.0.0.1',()=>console.log('http://127.0.0.1:8787'))
