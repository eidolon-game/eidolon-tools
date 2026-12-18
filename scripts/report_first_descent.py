"""Audit a staged Development package and the 2 x 3 x 2 Crawler log matrix.

No screenshot interpretation or assertion that a playtest passed.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import re
import sys
from zipfile import ZipFile

REQUIRED = set(product((140,190), (0,60,100), (0,1)))
START = "/Game/Eidolon/Maps/ValdrisPrologue"
LAUNCH = "Launch-Campaign-Prototype.bat"


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1<<20), b""):
            h.update(block)
    return h.hexdigest()


def delivery(folder, revision, rig):
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Use a full game revision")
    data = json.loads((folder/"manifest.json").read_text(encoding="utf-8-sig"))
    name = f"Eidolon-Campaign-Prototype-Win64-{revision}.zip"
    expected = {"archive":name, "platform":"Win64", "configuration":"Development",
                "commit":revision, "map":START, "launcher":LAUNCH, "cook_input_manifest":"authored-maps.json"}
    if any(data.get(k)!=v for k,v in expected.items()) or data.get("crawler_rig_requested") is not True:
        raise ValueError("Wrong Campaign, revision or rig")
    if (data["engine"]["MajorVersion"],data["engine"]["MinorVersion"]) != (5,6) or data["automationTestsPassed"]<1:
        raise ValueError("Check engine or automation")
    for path,key in ((folder/name,"sha256"),(folder/"authored-maps.json","cook_input_sha256"),
                     (rig,"crawler_glb_sha256")):
        if digest(path)!=data[key].lower():
            raise ValueError(f"SHA-256 mismatch for {path.name}")
    maps = json.loads((folder/"authored-maps.json").read_text(encoding="utf-8-sig"))
    if maps["startup_map"] != START or maps["maps"] != [START]+[f"/Game/Eidolon/Maps/AbyssFloor{i:03d}" for i in range(1,22)]:
        raise ValueError("Campaign map list changed")
    with ZipFile(folder/name) as archive:
        if archive.namelist().count(LAUNCH)!=1 or archive.getinfo("Eidolon.exe").file_size<2:
            raise ValueError("Incomplete launch folder")
        launcher = archive.read(LAUNCH).decode("ascii").splitlines()
        if f"Eidolon.exe {START} -EidolonAuthoredCampaign" not in launcher:
            raise ValueError("Wrong campaign launcher")
    return data["sha256"]


def trial(lines):
    settings = set()
    total = blocked = crossing = hidden = outside = around = 0
    last = -1
    preparing = contact = recovery = bound = False
    for line in lines:
        if "discard rig test" in line:
            raise ValueError("Runtime rig rejection")
        if "EIDOLON Crawler rig bound " in line:
            bound = True
        if "EIDOLON_VIEW " not in line:
            continue
        if not bound:
            raise ValueError("No rig binding before capture")
        fields = dict(word.split("=",1) for word in line.split("EIDOLON_VIEW ",1)[1].split(" eye=",1)[0].split())
        reach,side,aid,rig,body,hide,wall,screen,w,h = (int(fields[k]) for k in
            "reach shoulder aid rig body hidden wall frame w h".split())
        t,clip,distance,u,v = (float(fields[k]) for k in "t clip distance u v".split())
        if not all(math.isfinite(f) for f in (t,clip,distance,u,v)) or not 0<=clip<=1.801 or distance<0:
            raise ValueError("Invalid sample")
        if (reach,side,aid) not in REQUIRED or rig!=1 or min(w,h)<=0 or t<last:
            raise ValueError("Mixed or invalid gameplay samples")
        if not {body,hide,wall,screen} <= {0,1} or (hide and not (body and aid)):
            raise ValueError("Invalid visibility flags")
        if screen and not (0<=u<w and 0<=v<h):
            raise ValueError("Screen projection outside reported viewport")
        settings.add((reach,side,aid,w,h))
        last = t
        total += 1
        blocked += wall
        crossing += body
        hidden += hide
        outside += 1-screen
        if abs(distance-reach)<=5:
            around += 1
            if .10<=clip<.50:
                preparing = True
            if preparing and abs(clip-.55)<=.035:
                contact = True
            if contact and clip>=.65:
                recovery = True
    if len(settings)!=1 or around<10 or not recovery:
        raise ValueError("Need one setting per file and a full strike near requested reach")
    return settings.pop(),dict(samples=total,near=around,proxy=crossing,hidden=hidden,wall=blocked,offscreen=outside)


def collect(folder):
    rows = {}
    resolutions = set()
    for file in sorted(folder.glob("*.log")):
        with file.open(encoding="utf-8-sig") as stream:
            try:
                (d,s,a,w,h),counts = trial(stream)
            except (KeyError,ValueError) as error:
                raise ValueError(f"{file.name} {error}") from error
        if (d,s,a) in rows:
            raise ValueError("Duplicate setting")
        resolutions.add((w,h))
        rows[d,s,a]=dict(file=file.name,sha256=digest(file),reach=d,shoulder=s,aid=a,**counts)
    if rows.keys()!=REQUIRED or len(resolutions)!=1:
        raise ValueError(f"Use one resolution. Missing trials {sorted(REQUIRED-rows.keys())}")
    return dict(viewport=resolutions.pop(),trials=[rows[k] for k in sorted(rows)])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("delivery","logs","rig"):
        cli.add_argument("--"+key,type=Path,required=True)
    cli.add_argument("--commit",required=True)
    args=cli.parse_args()
    checksum=delivery(args.delivery,args.commit,args.rig)
    print(json.dumps(dict(commit=args.commit,archive=checksum,**collect(args.logs),
        status="Input coverage only. Verify footage, identity of runs, GPU and gameplay independently."),indent=2))


if __name__=="__main__":
    try:
        main()
    except (OSError,KeyError,ValueError) as error:
        sys.exit(str(error))
