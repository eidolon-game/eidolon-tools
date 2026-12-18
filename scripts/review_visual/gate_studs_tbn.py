"""Run R19's per-loop Blender checks on the two static gate files without rewriting them."""
from pathlib import Path
import sys
import json
root,folder=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
sys.path.insert(0,str(root/'offline'))
from endgrain_finish import imports,tangent_data,check
gl,lab=imports(root)
result={}
for key,f in [('A',root/'input'),('B',folder)]:
    result[key]=tangent_data(f/'models'/'SM_Abyss001_CombatGate.glb',gl,lab)[0]
    check(sum(v['corners'] for v in result[key].values())==19800,'mesh')
    check(all(v['sign_mismatch']==0 and v['max_tangent_error']<.001 for v in result[key].values()),'TBN')
print('R20_TBN '+json.dumps(result,sort_keys=True))
