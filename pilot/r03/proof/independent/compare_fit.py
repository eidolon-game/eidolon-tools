from pathlib import Path
import numpy as np, json, os, hashlib, struct
P=Path(os.environ['P'])
def read(name):
 b=(P/'export'/name).read_bytes();n=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+n]),memoryview(b)[28+n:],hashlib.sha256(b).hexdigest()
g,a,sha=read('Kael_Guild15.glb')
new,b,fit=read('Kael_Guild15_Fit.glb')
print(sha,fit,len(a),len(b))
print('changes', [k for k in g if new[k]!=g[k]])
print('same count?',len(g['accessors']),len(new['accessors']))
def byteset(buf,gv,i):
 v=gv['bufferViews'][gv['accessors'][i]['bufferView']]
 return buf[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
for i,n in enumerate(g['nodes']):
 if 'mesh' in n:
  for p in g['meshes'][n['mesh']]['primitives']:
   for k,j in p['attributes'].items():
    if byteset(a,g,j)!=byteset(b,new,j):
     print(n['name'],k,j,g['accessors'][j],new['accessors'][j])
     if k=='POSITION':
      x=np.frombuffer(byteset(a,g,j),dtype='<f4').reshape(-1,3)
      y=np.frombuffer(byteset(b,new,j),dtype='<f4').reshape(-1,3)
      d=np.linalg.norm(x-y,axis=-1);m=d>0
      print('diff',m.sum(),'max',d.max(),'low',x[m].min(axis=0),'high',x[m].max(axis=0),'Y delta',np.max(abs((x-y)[:,1])))
changed=[j for j in range(len(g['accessors'])) if byteset(a,g,j)!=byteset(b,new,j)]
print('changed binary accessor indexes',changed)
mask=np.frombuffer(a,dtype='u1')!=np.frombuffer(b,dtype='u1')
for i in changed:
 v=g['bufferViews'][g['accessors'][i]['bufferView']]
 mask[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]=False
print('unexplained binary',mask.sum())
