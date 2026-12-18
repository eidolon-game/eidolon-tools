"""Reuse R18 exposure, camera and Cycles recipe on the pinned R18/R19 pair."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent))
import latch_camera as camera
from latch_build import check,digest,CLIP


def validate_pair(root):
    check(digest(root/'input'/'models'/CLIP)=='c7682f544d48ca32688dc7dcb700a474ce55958498ee7fd28586eaafc4bb3a6f',
          'wrong R18 clip')


def main(root,variant,out,quick,macro):
    sys.path.append(str(root/'offline'))
    shots={'cut':([.128,.095,1.123],[.31,-.037,1.06],69,0)} if macro else camera.SHOTS
    # The R18 camera module normally asserts R10 source IDs. R19's baseline is R18.
    with patch.object(camera,'inputs',validate_pair),patch.object(camera,'SHOTS',shots):
        camera.run(root,variant,out,quick)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','variant','out'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    cli.add_argument('--macro',action='store_true')
    main(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
