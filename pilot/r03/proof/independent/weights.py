import os,json,struct,numpy as np,hashlib
from pathlib import Path
P=Path(os.environ['P'])
def read(p):
 b=p.read_bytes()
 assert b[:4]==b'glTF'
 length=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+length]),memoryview(b)[28+length:],hashlib.sha256(b).hexdigest()
old,buf0,sha0=read(P.parent/'export/Kael.glb')
new,buf,sha=read(P/'export/Kael_Guild15.glb')
def arr(i):
 a=new['accessors'][i];v=new['bufferViews'][a['bufferView']]
 dtype={5121:'u1',5123:'<u2',5126:'<f4'}[a['componentType']]
 assert 'byteStride' not in v and a['type']=='VEC4'
 return np.frombuffer(buf,dtype,count=a['count']*4,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,4)
sames={k:old[k]==new[k][:len(old[k])] for k in ['nodes','skins','meshes','accessors','bufferViews','materials','animations']}
sames['binary']=buf[:old['buffers'][0]['byteLength']]==buf0[:old['buffers'][0]['byteLength']]
joints=new['skins'][0]['joints'];names=[new['nodes'][i]['name'] for i in joints]
out=dict(sha=sha,R02=sha0,retained=sames,joints=names,rows=[])
for no in new['nodes']:
 if 'mesh' not in no:continue
 assert no['skin']==0
 mesh=new['meshes'][no['mesh']]
 for prim in mesh['primitives']:
  attr=prim['attributes']
  assert 'JOINTS_1' not in attr and 'WEIGHTS_1' not in attr
  w=arr(attr['WEIGHTS_0']);j=arr(attr['JOINTS_0'])
  assert np.all(np.isfinite(w)) and w.min()>=0 and w.max()<=1 and j.max()<len(joints)
  counts=(w>0).sum(axis=1)
  assert counts.min()>0 and len(counts)==new['accessors'][attr['POSITION']]['count']
  active=[names[i] for i in sorted(set(j[w>0].tolist()))]
  out['rows'].append(dict(mesh=no['name'],vertices=len(w),blend=int(np.sum(counts>1)),maximum=int(counts.max()),max_error=float(np.max(abs(w.astype(float).sum(axis=1)-1))),active=active))
for k in ['vertices','blend']:out[k]=sum(i[k] for i in out['rows'])
for k in ['maximum','max_error']:out[k]=max(i[k] for i in out['rows'])
print({k:v for k,v in out.items() if k!='rows'})
print([v for v in out['rows'] if 'Spalle' in v['mesh']])
Path('weights.json').write_text(json.dumps(out,indent=2))
steps=np.load('steps.npy');roots=np.load('roots.npy')
for f in [72,102,192,267]:
 print(f,(steps[f].mean(axis=1)-roots[f]).round(4).tolist())
print('delta 192-267',np.linalg.norm(steps[192]-roots[192]-steps[267]+roots[267],axis=-1).max())
print('delta 72-102',np.linalg.norm(steps[72]-roots[72]-steps[102]+roots[102],axis=-1).max())
