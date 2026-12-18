"""Cross-check 361 authored frames and 360 half frames from the evaluated import."""
import numpy as np
from pathlib import Path
from scipy.spatial import ConvexHull
import json,csv,sys
work=Path(sys.argv[1])
source=np.load(work/'world.npz')
def extremes(a):
    return [float(np.min(a)),float(np.max(a))]
def check(data,suffix):
    q=data['q'];tip=data['tip']
    joint=q[:,3:].reshape(-1,8,3,3)
    vi=joint[:,:,0]-joint[:,:,1]
    vo=joint[:,:,2]-joint[:,:,1]
    lengths=np.stack([np.linalg.norm(vi,axis=-1),np.linalg.norm(vo,axis=-1)],axis=-1)
    bend=np.rad2deg(np.arccos(np.clip(np.sum(vi*vo,axis=2)/np.prod(lengths,axis=2),-1,1)))
    stance=source['lift']<1e-8
    drift=[];intervals=[]
    for i in range(8):
        for l,r in np.where(np.diff(np.r_[False,stance[:,i],False].astype(int)))[0].reshape(-1,2):
            sub=tip[l*2:r*2-1,i]
            drift.append(np.linalg.norm(sub[:,:2]-sub[0,:2],axis=1).max()*1000)
            intervals.append((i,l,r-1,drift[-1]))
    support=[];active=[];roll=[]
    for f in range(len(tip)):
        feet=stance[f//2]&stance[(f+1)//2]
        hull=ConvexHull(tip[f,feet,:2])
        support.append(-max(hull.equations[:,:2]@q[f,1,:2]+hull.equations[:,2]))
        active.append(int(feet.sum()))
        roll.append(np.mean(joint[f,4:,0,2]-joint[f,:4,0,2]))
    dims=np.ptp(data['box'],axis=1)
    speed=np.linalg.norm(np.diff(q[:,0],axis=0),axis=1)*48
    # Roll proxy and shield lateral excursion relative to the hips, no inertial claim.
    fwd=q[:,2,:2]-q[:,1,:2];fwd/=np.linalg.norm(fwd,axis=1)[:,None]
    right=np.stack((-fwd[:,1],fwd[:,0]),1)
    sway=np.sum((q[:,1,:2]-q[:,0,:2])*right,axis=1)
    lift_error=np.max(abs(tip[::2,:,2]-source['lift']))*1e3
    report=dict(imported_samples=len(tip),fps_sampled=48,stance_intervals=len(intervals),active_feet=extremes(active),
        slip_max_mm=max(drift),slip_p95_mm=np.percentile(drift,95),min_z_mm=data['floor'].min()*1000,
        min_z_keys_mm=data['floor'][::2].min()*1000,max_tip_z_mm=tip[:,:,2].max()*1000,
        max_lift_error_at_keys_mm=lift_error,shield_support_margin_mm=min(support)*1000,
        sway_mm=extremes(sway*1000),hip_height_R_minus_L_mm=extremes(np.array(roll)*1000),
        max_link_length_error_mm=np.abs(lengths-[.202,.222]).max()*1000,knee_deg=extremes(bend),
        leg_triangle_crossing_samples=61,leg_triangle_crossings=len(data['cross']),
        rest_dimensions_cm=(dims[0]*100).tolist(),max_dimensions_cm=(dims.max(0)*100).tolist(),
        niche_side_margin_min_cm=55-abs(data['box'][:,:,0]).max()*100,headroom_min_cm=110-data['box'][:,1,2].max()*100,
        root_path_m=speed.sum()/48,peak_speed_m_s=speed.max(),yaw_deg=float(np.degrees(np.arccos(fwd[0]@fwd[-1]))))
    print(report)
    assert max(drift)<.5 and min(active)>=4 and min(support)>.08 and lift_error<.01
    assert min(data['floor'])>-.0005 and report['max_link_length_error_mm']<.01
    assert bend.min()>45 and bend.max()<145 and not len(data['cross'])
    assert report['niche_side_margin_min_cm']>5 and report['headroom_min_cm']>5
    with open('tick/proof/samples'+suffix+'.csv','w') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['seconds','support_feet','support_margin_mm','sway_mm','min_z_mm','knee_min_deg','knee_max_deg','root_x_m','root_y_m'])
        for i in range(len(tip)):writer.writerow(np.round([i/48,active[i],support[i]*1000,sway[i]*1000,data['floor'][i]*1000,min(bend[i]),max(bend[i]),*q[i,0,:2]],6))
    with open('tick/proof/plants'+suffix+'.csv','w') as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['leg','first_24fps','last_24fps','max_drift_mm']);writer.writerows(intervals)
    Path('tick/proof/motion'+suffix+'.json').write_text(json.dumps(report,indent=2)+'\n')
for variant in ('','_LOD1'):check(np.load(work/('read'+variant+'.npz')),variant)
