import numpy as np
from pathlib import Path
class Geometry:
    def __init__(self):
        self.pos=[];self.tri=[];self.uv=[];self.bone=[];self.weight=[]
    def add(self,p,j=0,j2=0,w=0):
        self.pos.append(p)
        self.bone.append([j,j2,0,0]);self.weight.append([1-w,w,0,0])
        return len(self.pos)-1
    def face(self,ids,uv):
        for i in range(1,len(ids)-1):
            self.tri.append([ids[0],ids[i],ids[i+1]])
            self.uv.append([uv[0],uv[i],uv[i+1]])
    def quad(self,ids,x,y,u,v):
        self.face(ids,[(x,y),(u,y),(u,v),(x,v)])
    def dump(self,path,name,**extra):
        np.savez(Path(path)/(name+'.npz'),pos=self.pos,bone=self.bone,weight=self.weight,tri=self.tri,uv=self.uv,label=name,**extra)
