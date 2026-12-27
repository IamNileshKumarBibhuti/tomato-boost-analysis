import json,base64,yaml
from pathlib import Path
out=Path('web/worker/index.js')
out.parent.mkdir(parents=True,exist_ok=True)
config={'HTML':Path('index.html').read_text(),'METRICS':yaml.safe_load(open('metrics.yaml')),'PDF':base64.b64encode(Path('Boost-CFO.pdf').read_bytes()).decode(),'DATA':json.loads(Path('../public.json').read_text())}
out.write_text(''.join(f'const {k}='+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';\n' for k,v in config.items())+Path('analyst.mjs').read_text())
