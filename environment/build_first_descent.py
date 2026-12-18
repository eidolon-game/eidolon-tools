"""Generate and round-trip the First Descent presentation with Blender 4.3.2."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
from math import cos, sin, pi
import random
import shutil
import sys
import tempfile

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ("assets", "creatures")]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from valdris_court import hall, descent, courtyard
from refine_catalog_surfaces import upgrade
from refine_catacomb_armor import check_tangent_channels, import_glb, reset, statistics
from export_mine_borer_parts import ue_bounds, assert_geometry, cloud

# All dimensions in metres. The Veyr front faces Blender -Y.
PALETTE = {
    "ashlar": (.35, .29, .226), "limestone": (.52, .43, .32), "shale": (.17, .16, .145),
    "basalt": (.065, .061, .055), "oak": (.245, .092, .029), "heartwood": (.095, .039, .015),
    "iron": (.12, .10, .09), "bronze": (.53, .29, .09), "slate": (.07, .107, .118),
    "wood crimson": (.47, .047, .017), "wood honey": (.67, .32, .073),
}


class Masonry:
    """One indexed mesh per loading unit. Bevels, mortar and bond are geometry."""
    def __init__(self):
        self.rng = random.Random(1902)
        self.vertices, self.faces, self.styles = [], [], []

    def block(self, mat, pos, size, angle=0, wear=0):
        x, y, z = pos
        w, d, h = (a * .5 for a in size)
        first = len(self.vertices)
        for t in (-h, h):
            for u, v in ((-w, -d), (w, -d), (w, d), (-w, d)):
                # Slightly chipped corners, never perturb the slab walking plane.
                offset = self.rng.uniform(-wear, wear)
                self.vertices.append((x + cos(angle)*u - sin(angle)*t + offset,
                                      y + v + self.rng.uniform(-wear, wear),
                                      z + sin(angle)*u + cos(angle)*t + offset))
        for face in ((0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)):
            self.faces.append(tuple(first+i for i in face))
            self.styles.append(mat)

    def wheel(self, x, y):
        n = 20
        first = len(self.vertices)
        for depth in (-.02, .02):
            for i in range(n):
                t = 2*pi*i/n
                self.vertices.append((x+.079*cos(t), y+depth, .079+.079*sin(t)))
        for i in range(n):
            j = (i+1) % n
            self.faces.append((first+i,first+j,first+j+n,first+i+n))
        self.faces += [tuple(range(first,first+n)), tuple(reversed(range(first+n,first+2*n)))]
        self.styles += ["wood crimson"]*(n+2)

    def arch(self, x, y, base, radius, width, depth, count=15, rise=1):
        for i in range(count):
            angle = pi * (i + .5) / count
            key = i == count // 2
            mid = radius + width / 2
            first = len(self.vertices)
            for back in (-1, 1):
                for r, sign in ((radius,-1), (mid+width/2, -1), (mid+width/2, 1), (radius,1)):
                    a = angle + sign * .49 * pi/count
                    self.vertices.append((x + cos(a)*r, y + back*depth/2 - (.035 if key else 0),
                                          base + sin(a)*r*rise))
            for face in ((0,1,2,3), (4,7,6,5), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)):
                self.faces.append(tuple(first+i for i in face))
                self.styles.append("limestone" if key or i % 3 == 0 else "ashlar")

    def finish(self, name, bevel):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mats = sorted(set(self.styles))
        for key in mats:
            m = bpy.data.materials.new(name+" "+key)
            m.use_nodes = True
            shader = m.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*PALETTE[key], 1)
            metal = key in ("iron", "bronze")
            shader.inputs["Roughness"].default_value = .43 if metal else .76
            shader.inputs["Metallic"].default_value = .83 if metal else 0
            mesh.materials.append(m)
        for poly, style in zip(mesh.polygons, self.styles):
            poly.material_index = mats.index(style)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                         affect="EDGES", clamp_overlap=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for p in mesh.polygons:
            normal = max(range(3), key=lambda k: abs(p.normal[k]))
            a, b = ((1, 2), (0, 2), (0, 1))[normal]
            for i in p.loop_indices:
                point = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (point[a] * .75, point[b] * .75)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        return obj


def house(m):
    # Front wall 5.70 m wide with an inset door and a shutter on either side.
    b = m.block
    b("basalt", (0, .074, 1.65), (5.7, .14, 3.3))
    for j in range(10):
        for side in (-1, 1):
            n = 3 + j % 2
            step = 2.12 / n
            for i in range(n):
                b(m.rng.choice(["ashlar","shale","ashlar","limestone"]),
                  (side*(.73 + (i+.5)*step), -.032, .163+j*.325),
                  (step-.015, m.rng.uniform(.115,.16), .31), wear=.009)
    for i in range(8):
        x = (i-3.5)*.178
        h = 2.02 + (.72**2-x*x)**.5
        b("oak" if i%3 else "heartwood", (x,-.097,h/2), (.171,.158,h))
    for i in range(6):
        for side in (-1,1):
            b("limestone", (side*.874,-.135,.17+i*.34), (.29,.32,.329), wear=.005)
    m.arch(0,-.135,2.035,.728,.302,.32)
    for z in (.41,1.66):
        b("iron",(-.21,-.205,z),(.99,.058,.081))
        for i in range(5):
            b("bronze",(-.62+i*.206,-.241,z),(.04,.023,.04),.785)
    for side in (-1,1):
        x = side*1.83
        for offset in (-.6,.6):
            b("heartwood",(x+offset,-.175,1.663),(.12,.18,1.62))
        for i in range(6):
            b("oak",(x+(i-2.5)*.179,-.143,1.67),(.168,.065,1.38))
        for z in (.952,2.402):
            b("heartwood",(x,-.211,z),(1.39,.21,.115))
        b("heartwood",(x,-.186,1.68),(1.62,.08,.105),side*.892)
        b("heartwood",(side*2.7,-.139,1.68),(.205,.207,3.35))
    b("heartwood",(0,-.12,3.178),(5.83,.38,.202))
    for j in range(5):
        for i in range(16):
            b("slate",((i-7.5)*.367,-.56+j*.149,3.34+j*.071),(.36,.206,.063),wear=.008)
    for i in range(12):
        t = i*pi/6
        b("bronze",(.463+.097*cos(t),-.252,1.075+.097*sin(t)),(.036,.042,.063),t)
    b("iron",(.463,-.22,1.159),(.146,.051,.157),pi/4)
    for x in (-2.5,-1.23):
        b("heartwood",(x,-.33,.24),(.134,.375,.47))
    b("oak",(-1.865,-.33,.478),(1.576,.415,.088))


def horse(m):
    # Pull toy on the doorstep, revealed only by the durable household change.
    b = m.block
    b("oak",(0,0,.088),(.56,.19,.04))
    for x in (-.191,.191):
        for y in (-.115,.115):
            m.wheel(x,y)
            b("wood honey",(x,1.24*y,.079),(.052,.031,.052),pi/4)
        b("wood honey",(x*.77,0,.194),(.07,.105,.18),-.16 if x>0 else .16)
    b("wood honey",(0,0,.313),(.417,.15,.123))
    b("wood crimson",(-.026,0,.347),(.165,.173,.092))
    b("wood honey",(.172,0,.412),(.105,.103,.25),-.31)
    b("wood honey",(.24,0,.517),(.172,.127,.083),-.34)
    b("wood crimson",(.126,0,.455),(.046,.126,.191),-.31)
    for side in (-1,1):
        b("wood honey",(.203,.032*side,.581),(.041,.032,.076),.31)
        b("heartwood",(.229,.065*side,.536),(.021,.012,.02),.7)
    b("heartwood",(-.22,0,.251),(.065,.083,.237),-.38)


def catacombs(m, layout):
    # Origin at the gate. Blender X follows world Y, Blender Y follows world X.
    b = m.block
    cells = {tuple(c) for c in layout["cells"]}
    if layout["gate_x"] != 10 or len(cells) != 52 or layout["cell_cm"] != 200:
        raise ValueError("Check the gate origin against the First Descent plan")
    for u,v in sorted(cells):
        x,y = v*2-4,u*2-19
        for i in (-.5,.5):
            for j in (-.5,.5):
                b(m.rng.choice(["shale","shale","ashlar","basalt"]),(x+i,y+j,-.047),(.992,.991,.1))
        b("basalt",(x,y,-.078),(2.01,2.01,.10))
        b("basalt",(x,y,3.085),(2,2,.19))
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            if (u+dy,v+dx) in cells:
                continue
            b("basalt",(x+1.052*dx, y+1.052*dy, 1.5),
              (.18,2.01,3) if dx else (2.01,.18,3))
            for row in range(8):
                widths = (.5,1,.5) if row%2 else (1,1)
                shift = -1
                for span in widths:
                    mid = shift + span/2
                    shift += span
                    pos = (x + .993*dx + mid*dy, y+.993*dy + mid*dx, .1875+row*.375)
                    size = (.267,span-.016,.356) if dx else (span-.016,.267,.356)
                    b(m.rng.choice(["shale","ashlar","shale","basalt"]),pos,size,wear=.009)
    for x in (-.891,.891):
        for i in range(6):
            b("limestone" if i in (0,5) else "ashlar",(x,-.045,.2+i*.4),(.274,.41,.388),wear=.003)
        for z in (.27,1.98,2.32):
            b("bronze",(x,-.26,z),(.245,.061,.071))
    m.arch(0,-.13,2.408,.76,.275,.267,13,.54)
    # Piers occupy only the perimeter of the arena.
    for x in (-4.65,6.65):
        for y in (-8.4,-5.5,-2.6):
            for i in range(6):
                b("ashlar",(x,y,.25+i*.5),(.47,.62,.49),wear=.008)
            for z in (.163,2.84):
                b("limestone",(x,y,z),(.68,.77,.298))
            b("bronze",(x,y,1.72),(.508,.68,.092))


def grate(m):
    # Closed pose. Gameplay owns the rigid door and its exact collision.
    for i in range(-4,5):
        m.block("iron",(i*.173,0,1.2),(.064,.078,2.397))
    for z in (.15,1.3,2.26):
        m.block("iron",(0,-.062,z),(1.49,.051,.097))
        for i in range(-4,5):
            m.block("bronze",(i*.173,-.092,z),(.041,.023,.041),pi/4)
    for side in (-1,1):
        m.block("bronze",(side*.174,-.113,1.54),(.047,.054,.609),side*.61)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def export(obj, path):
    obj.name = path.stem
    obj.data.name = path.stem
    if "FINISHED" not in bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB",
            export_tangents=True, use_selection=True, export_apply=True):
        raise RuntimeError(f"Export failed: {path}")


def build(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    plan = args.game / "Content/Eidolon/Data/Dungeons/abyss_001_authored.json"
    source = ROOT / "previews/art-fidelity/crawler/CatacombCrawler.glb"
    report = {"schema": 1, "origin": "Original EIDOLON studio assets. All rights reserved.",
              "layout_sha256": digest(plan), "crawler_source_sha256": digest(source),
              "blender": bpy.app.version_string, "meshes": {}, "sounds": {}}
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        civic = {"Hall": hall, "Descent": descent, "Court": courtyard}
        for name in ("Veyr", "Toy", "Catacombs", "Grate", "Crawler", *civic):
            reset()
            if name == "Crawler":
                meshes = list(import_glb(source).values())
                bpy.ops.object.select_all(action="DESELECT")
                for mesh in meshes:
                    world = mesh.matrix_world.copy()
                    mesh.parent = None
                    mesh.matrix_world = world
                    mesh.select_set(True)
                bpy.context.view_layer.objects.active = meshes[0]
                bpy.ops.object.join()
                obj = bpy.context.view_layer.objects.active
                bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
                # Retain the master. Centre the proxy on its existing 100 cm collider.
                low = min(v.co.z for v in obj.data.vertices)
                for v in obj.data.vertices:
                    v.co.z -= low
                    v.co *= .34
            else:
                kit = Masonry()
                if name in civic:
                    civic[name](kit)
                elif name == "Veyr":
                    house(kit)
                elif name == "Toy":
                    horse(kit)
                elif name == "Grate":
                    grate(kit)
                else:
                    catacombs(kit, json.loads(plan.read_bytes()))
                obj = kit.finish(name, .004 if name == "Toy" else .012)
            bpy.context.view_layer.update()
            reference = cloud([obj])
            triangles = statistics([obj])["triangles"]
            path = out / f"SM_Descent_{name}.glb"
            if name == "Crawler":
                export(obj, path)
            else:
                raw = Path(tmp)/path.name
                export(obj, raw)
                upgrade(raw, path, 512)
            reset()
            imported, = import_glb(path).values()
            error = assert_geometry(reference, cloud([imported]), name)
            if statistics([imported])["triangles"] != triangles:
                raise ValueError(f"{name} triangle count changed")
            count = check_tangent_channels(path)
            if not count:
                raise ValueError(f"{name} lost all mapped materials")
            report["meshes"][name] = dict(file=path.name, sha256=digest(path),
                triangles=triangles, bounds_cm=ue_bounds([imported]), error_mm=error, mapped=count)
            print("Checked", name, report["meshes"][name], flush=True)
    for name, folder in (("Family","valdris-family"), ("Abyss","")):
        directory = ROOT/"previews"/"first-descent"/folder
        entry = json.loads((directory/"manifest.json").read_bytes())
        wav = directory / entry["file"]
        if digest(wav) != entry["sha256"]:
            raise ValueError(f"Incorrect audio source: {wav}")
        shutil.copyfile(wav, out / wav.name)
        report["sounds"][name] = entry
    (out/"manifest.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("output", type=Path)
    build(cli.parse_args(sys.argv[sys.argv.index("--")+1:]))
