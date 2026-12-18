"""Re-use the R20 contact fixture and game camera on the R20 and R25 gate pair."""
from pathlib import Path
import sys
import argparse
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from gate_studs_camera import main as photo,SHOTS,KEYS
from gate_studs_check import main as verify
# Blender's Python has no Pillow. The geometry module imports it only for baking.
from gate_bars import source

VIEWS=dict(orbit=SHOTS['orbit'],
           detail=([.195,-.271,1.714],[0,0,1.668],48),
           side=([.131,-.029,1.689],[0,0,1.689],32),
           rear=([-.195,.271,1.714],[0,0,1.668],48))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','variant'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--photos',type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    cli.add_argument('--create',action='store_true')
    opt=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    if opt.photos is not None:
        photo(opt.root,opt.variant,opt.photos,opt.quick,source=source,shots=VIEWS,reverse=("rear",))
    else:
        verify(opt.root,opt.variant,opt.create,source=source,detached_control=False)
