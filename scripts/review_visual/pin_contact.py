"""Reopen both files. Measure head support from the mesh alone on off-axis samples."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from iron_contact import tangent_check, tree


def inspect(src, candidate):
    raw = src.read_bytes()
    length = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+length])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(src)):
        raise ValueError("import")
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    trees = {o.name: tree(o) for o in objects}
    report = {}
    for o in objects:
        if not o.name.startswith("Upset brace pin"):
            continue
        name = "Diagonal shoulder brace "+o.name.split()[-2]
        pin, wood = trees[o.name], trees[name]
        # Include every other component. The metal must enter its designated brace only.
        crossing = {k: len(v.overlap(pin)) for k, v in trees.items() if k != o.name and v.overlap(pin)}
        xyz = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        cx, _, cz = (xyz.min(0)+xyz.max(0))*.5
        rays = [(cx, -.50, cz)]
        for radius in (.008, .015, .022, .028, .034, .038):
            for angle in np.linspace(.037, 2*np.pi+.037, 72, endpoint=False):
                rays.append((cx+radius*np.cos(angle), -.50, cz+radius*np.sin(angle)))
        axis, covered, embedded, visible = False, 0, [], []
        for i, orig in enumerate(rays):
            front = pin.ray_cast(orig, (0, 1, 0))[0]
            rear = pin.ray_cast((orig[0], .50, orig[2]), (0, -1, 0))[0]
            seat = wood.ray_cast(orig, (0, 1, 0))[0]
            if seat is None or front is None or rear is None:
                continue
            covered += 1
            visible.append((seat.y-front.y)*1000)
            # Deep contact is expected in the central 22 mm radius, not beneath a bevel.
            if i <= 3*72:
                embedded.append((rear.y-seat.y)*1000)
            if i == 0:
                axis = bool(front.y < seat.y < rear.y)
        frame = tangent_check(doc, raw[28+length:], o)
        row = dict(axis_through_wood=axis, samples=len(rays), head_rays_with_backing=covered,
                   core_contact_samples=len(embedded), core_contact_hits=sum(v>0 for v in embedded),
                   min_core_embed_mm=min(embedded, default=None), min_visible_mm=min(visible, default=None),
                   component_intersections=crossing, frame=frame)
        if candidate and not (set(crossing) == {name} and axis and covered == len(rays)
                              and len(embedded) == 217 and min(embedded) > 0 and min(visible) > 0
                              and frame["sign_errors"] == 0 and frame["max_angle_deg"] < .1):
            raise ValueError((o.name, row))
        report[o.name] = row
    if len(report) != 4:
        raise ValueError("count")
    return dict(sha256=sha256(raw).hexdigest(), pins=report)


if __name__ == "__main__":
    a, b = [Path(p) for p in sys.argv[sys.argv.index("--")+1:]]
    print("READBACK", json.dumps(dict(A=inspect(a, False), B=inspect(b, True)), sort_keys=True))
