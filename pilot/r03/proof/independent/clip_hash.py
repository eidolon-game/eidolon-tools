import os,json,struct,numpy as np,hashlib
from pathlib import Path
P=Path(os.environ['P']); p=P/'export/Kael_Guild15.glb'
b=p.read_bytes()
sha=hashlib.sha256(b).hexdigest()
length=struct.unpack_from('<I',b,12)[0]
g=json.loads(b[20:20+length]); data=memoryview(b)[28+length:]
out={}
for anim in g['animations']:
 h=hashlib.sha256()
 for c in anim['channels']:
  s=anim['samplers'][c['sampler']]
  h.update(json.dumps([c['target'],s['interpolation']],sort_keys=True).encode())
  for k in ('input','output'):
   a=g['accessors'][s[k]];v=g['bufferViews'][a['bufferView']]
   h.update(json.dumps([a['count'],a['type'],a['componentType'],a.get('byteOffset',0)],sort_keys=True).encode())
   h.update(data[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])
 out[anim['name']]=h.hexdigest()
print(sha,out['Guild15'])
Path('clip_hash_'+sha[:8]+'.json').write_text(json.dumps(out,indent=2))
