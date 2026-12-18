"""Non-destructive data, contact and clip tests on the packaged files."""
from pathlib import Path
from copy import deepcopy
import sys
import json
import unittest
import numpy as np
from leech_rig import (load,check,blob,arr,pieces,PIN,SOURCE,OUTPUT,CLIP,TIMES,asset)

KIT=Path(sys.argv[1]).resolve()


def gate(old,candidate):
    src=old[0]
    doc=candidate[0]
    check(len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==12,'skin')
    check(doc['nodes'][0].get('skin')==0,'mesh binding')
    check(doc['materials']==src['materials'] and doc['samplers']==src['samplers']
          and doc['textures']==src['textures'],'PBR')
    for a,b in zip(src['images'],doc['images'],strict=True):
        check(blob(old,a['bufferView'])==blob(candidate,b['bufferView']),'embedded image')
    [anim]=doc['animations']
    check(anim['name']==CLIP and len(anim['channels'])==11,'animation')
    check({c['target']['node'] for c in anim['channels']}==set(range(2,13)),'root motion')
    for channel in anim['channels']:
        check(channel['target']['path']=='rotation','rotations only')
        item=anim['samplers'][channel['sampler']]
        check(np.array_equal(arr(candidate,item['input']).ravel(),TIMES),'timing')
        q=arr(candidate,item['output'])
        check(np.max(abs(np.linalg.norm(q,axis=1)-1))<2e-6,'unit quaternion')
        check(np.array_equal(q[0],q[-1]) and np.ptp(q,axis=0).max()>.01,'closed motion')
    source={name:(mat,attrs,indices) for name,mat,attrs,indices in pieces(old)}
    seen=set()
    for p in doc['meshes'][0]['primitives']:
        attrs={k:arr(candidate,v) for k,v in p['attributes'].items()}
        ix=arr(candidate,p['indices']).ravel()
        j,w=attrs['JOINTS_0'],attrs['WEIGHTS_0']
        check(j.max()<12 and np.isfinite(w).all() and w.min()>=0 and np.abs(w.sum(1)-1).max()<1e-6,'influences')
        offset=0
        for match in p['extras']['source_parts']:
            k=match['name']
            mat,ref,original=source[k]
            check(k not in seen and mat==p['material'],'assignment')
            seen.add(k)
            start=match['first']
            region=slice(start,start+match['count'])
            for role,values in ref.items():
                check(np.array_equal(values,attrs[role][region]),role)
            check(np.array_equal(ix[offset:offset+len(original)],original+start),'topology')
            offset+=len(original)
            if k.startswith(('Ground','Mineral','Adhesion')):
                check(np.all(j[region]==0) and np.all(w[region,0]==1),'anchor')
            if k.startswith(('Tension','Anchored')):
                check(np.max((w[region]>0).sum(axis=1))==2,'soft skin')
        check(len(ix)==offset,'triangle count')
    check(seen==set(source),'missing pieces')


class CheckLeech(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=load(KIT/'input'/SOURCE,PIN)
        cls.b=load(KIT/OUTPUT)

    def test_delivery(self):
        gate(self.a,self.b)

    def test_exact_rebuild(self):
        doc,data=asset(self.a)
        self.assertEqual(self.b[0],doc)
        self.assertEqual(self.b[1],data)

    def setUp(self):
        self.doc=deepcopy(self.b[0])
        self.data=memoryview(bytearray(self.b[1]))
        self.clip=self.doc['animations'][0]

    def attr(self,semantic,primitive=0):
        index=self.doc['meshes'][0]['primitives'][primitive]['attributes'][semantic]
        return arr((self.doc,self.data),index)

    def rejects(self,reason):
        with self.assertRaisesRegex(ValueError,reason):
            gate(self.a,(self.doc,self.data))

    def test_anchor(self):
        self.attr('JOINTS_0',1)[0,0]=1
        self.rejects('anchor')

    def test_image(self):
        self.data[32]^=1
        self.rejects('embedded image')

    def test_root(self):
        self.clip['channels'][0]['target']['node']=1
        self.rejects('root motion')

    def test_reset(self):
        q=arr((self.doc,self.data),self.clip['samplers'][0]['output'])
        q[-1]=q[24]
        self.rejects('closed motion')

    def test_bad_quaternion(self):
        arr((self.doc,self.data),self.clip['samplers'][5]['output'])[10]=0
        self.rejects('unit quaternion')

    def test_timing(self):
        arr((self.doc,self.data),self.clip['samplers'][0]['input'])[2]=0
        self.rejects('timing')

    def test_weights(self):
        self.attr('WEIGHTS_0')[300]=0
        self.rejects('influences')

    def test_unbound(self):
        del self.doc['nodes'][0]['skin']
        self.rejects('mesh binding')

    def test_mat(self):
        self.doc['materials'][0]['normalTexture']['index']+=1
        self.rejects('PBR')

    def test_tangent(self):
        self.attr('TANGENT')[502,3]*=-1
        self.rejects('TANGENT')

    def test_motion_data(self):
        report=json.loads((KIT/'proof/readback.json').read_text())
        s=report['summary']
        self.assertEqual(len(report['frames']),145)
        self.assertEqual(s['hook_filament_intersections'],0)
        self.assertEqual(s['possible_normal_flips'],0)
        self.assertLess(s['skin_max_mm'],.005)
        self.assertLess(s['anchor_max_mm'],.001)
        self.assertLess(s['loop_max_mm'],.001)
        self.assertGreater(s['tip_travel_from_rest_mm'],500)
        self.assertTrue(.8<s['soft_edge_ratio'][0]<1<s['soft_edge_ratio'][1]<1.2)
        self.assertGreater(min(s['min_frame_margin_xy']),.05)


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
