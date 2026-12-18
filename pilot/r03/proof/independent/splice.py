from clip_hash import *
from scipy.spatial.transform import Rotation
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 assert a['componentType']==5126 and 'byteStride' not in v
 return np.frombuffer(data,dtype='<f4',count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1).astype(float)
anims={a['name']:a for a in g['animations']}
joints=g['skins'][0]['joints'];nodes=g['nodes']
root=next(i for i in joints if nodes[i]['name']=='Root')
def poses(name):
 a=anims[name];channels={};N=None
 for ch in a['channels']:
  s=a['samplers'][ch['sampler']]
  t=read(s['input']);values=read(s['output'])
  assert np.max(abs(t[:,0]-np.arange(len(t))/48))<1e-6
  if N is None:N=len(t)
  assert len(t)==N==len(values)
  channels[ch['target']['node'],ch['target']['path']]=values
 mats={}
 def fill(i,mat):
  n=nodes[i]
  R=channels[i,'rotation']
  assert np.max(abs(np.linalg.norm(R,axis=-1)-1))<1e-6
  A=np.tile(np.eye(4),(N,1,1))
  A[:,:3,3]=channels.get((i,'translation'),n.get('translation',[0,0,0]))
  A[:,:3,:3]=Rotation.from_quat(R).as_matrix()
  mats[i]=mat@A
  for j in n.get('children',[]):
   if j in joints:fill(j,mats[i])
 fill(root,np.eye(4))
 return np.stack([mats[i] for i in joints],axis=1)
full=poses('Guild15');assert len(full)==721
j0=joints.index(root)
anchor=full[96,j0]
err={};limits=[];last=None
for name,f,l in [('Start',48,72),('Stride',72,102),('TurnLeft90',102,192),('Approach',192,267),('Brake',267,312)]:
 x=poses(name)
 assert len(x)==(l-f)*2+1
 align=anchor@np.linalg.inv(x[0,j0]);world=align@x
 if last is not None:limits.append(float(np.max(np.linalg.norm(last[:,:3,3]-world[0,:,:3,3],axis=-1))))
 anchor=world[-1,j0];last=world[-1]
 y=full[f*2:l*2+1]
 pos=np.linalg.norm(world[:,:,:3,3]-y[:,:,:3,3],axis=-1)
 rot=Rotation.from_matrix((world[:,:,:3,:3]@y[:,:,:3,:3].swapaxes(-2,-1)).reshape(-1,3,3)).magnitude()
 err[name]=[float(pos.max()),float(np.degrees(rot.max()))]
d=dict(sha=sha,clips_m_deg=err,joins_m=limits)
Path('splice.json').write_text(json.dumps(d,indent=2))
print(d)
