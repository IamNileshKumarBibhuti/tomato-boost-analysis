"""Run the 20 regression checks against the public deployment without credentials."""
import json,urllib.request,concurrent.futures
base='https://tomato-boost-insights-nkb.nimblemanatee8.chatgpt.site'
def ask(t):
 q=t['question']
 req=urllib.request.Request(base+'/api/ask',json.dumps(dict(question=q)).encode(),{'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=22) as r:
   d=json.load(r)
  expected=t['expected']
  got=d['value']
  ok=abs(got-expected)<1e-5 if isinstance(expected,(float,int)) and got is not None else got==expected
  if expected is None:ok=ok and not d['sql'] and ('read-only' if 'Delete' in q else 'which') in d['answer'].lower()
  return dict(question=q,actual=got,expected=expected,ok=ok and set(d)=={'answer','value','sql'},answer=d['answer'])
 except Exception as e:return dict(question=q,ok=False,error=str(e))
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 results=list(pool.map(ask,json.load(open('evaluation.json'))['results']))
print(sum(x['ok'] for x in results),'/',len(results))
print([x for x in results if not x['ok']])
json.dump(results,open('live_results.json','w'),indent=2)
