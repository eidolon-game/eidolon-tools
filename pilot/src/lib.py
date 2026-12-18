import bpy, bmesh, random, json, sys, os
from pathlib import Path
from math import *
from mathutils import Vector as V, Matrix, Quaternion
import numpy as np

P = Path.cwd()
rnd = random.Random(277)
U = rnd.uniform
C = rnd.choice
tau = pi * 2
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 24
S.unit_settings.system = "METRIC"
bpy.context.preferences.filepaths.save_version = 0


def mat(name, rgb=None, rough=0.52, metal=0, emit=0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    new = nt.nodes.new
    link = nt.links.new
    bs = nt.nodes.get("Principled BSDF")
    i = bs.inputs
    if rgb:
        rgba = [(v / 255.0) ** 2.2 for v in rgb] + [1]
        i["Base Color"].default_value = rgba
        i["Roughness"].default_value = rough
        i["Metallic"].default_value = metal
        if emit:
            i["Emission Color"].default_value = rgba
            i["Emission Strength"].default_value = emit
    else:

        def tex(s, y):
            t = new("ShaderNodeTexImage")
            t.location = (-820, y)
            t.image = bpy.data.images.load(str(P / "maps" / f"{name}_{s}.png"))
            if s != "BC":
                t.image.colorspace_settings.name = "Non-Color"
            return t.outputs[0]

        link(tex("BC", 350), i["Base Color"])
        split = new("ShaderNodeSeparateColor")
        split.location = (-430, 0)
        link(tex("ORM", 0), split.inputs[0])
        link(split.outputs[1], i["Roughness"])
        link(split.outputs[2], i["Metallic"])
        nm = new("ShaderNodeNormalMap")
        nm.location = (-400, -295)
        link(tex("N", -310), nm.inputs["Color"])
        link(nm.outputs[0], i["Normal"])
    return m


def mesh(name, verts, faces, m, uvs=None, smooth=True, bind=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    me.materials.append(mat(m) if isinstance(m, str) else m)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    if uvs is not None:
        uv = me.uv_layers.new()
        uv.data.foreach_set(
            "uv", np.asarray([t for f in uvs for t in f], dtype="f").ravel()
        )
    if bind:
        if type(bind) == str:
            ob.vertex_groups.new(name=bind).add(list(range(len(verts))), 1, "REPLACE")
        else:
            vg = {}
            for j, p in enumerate(verts):
                for b, w in bind(p, j).items():
                    if w < 1e-5:
                        continue
                    if b not in vg:
                        vg[b] = ob.vertex_groups.new(name=b)
                    vg[b].add([j], w, "REPLACE")
    return ob


def apply(o, kind, **props):
    mod = o.modifiers.new(kind, kind)
    for k, v in props.items():
        setattr(mod, k, v)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)


def join(obs, name):
    if len(obs) == 1:
        return obs[0]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs):
        bpy.ops.object.join()
    obs[0].name = name
    return obs[0]


def sub(o, n=1):
    apply(o, "SUBSURF", levels=n, render_levels=n)
    return o


def proj(me, scale=1, axis=0, offset=(0, 0), top=False):
    uv = me.uv_layers.new()
    for f in me.polygons:
        a = max(range(3), key=lambda j: abs(f.normal[j]))
        b = axis if axis != a else (a + 1) % 3
        c = 3 - a - b
        for i in f.loop_indices:
            p = me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv = (
                (p.x / 2.4 + 0.5, p.y / 0.8 + 0.5)
                if top and a == 2
                else (p[b] * scale + offset[0], p[c] * scale + offset[1])
            )


def bevel(o, b=0.004, n=2):
    if b > 0:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=b,
            segments=n,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def box(name, loc, dim, m, b=0.004, axis=None, rot=None, bind=None, scale=1):
    v = [
        [s * dim[j] / 2 for j, s in enumerate(x)]
        for x in [
            (-1, -1, -1),
            (1, -1, -1),
            (1, 1, -1),
            (-1, 1, -1),
            (-1, -1, 1),
            (1, -1, 1),
            (1, 1, 1),
            (-1, 1, 1),
        ]
    ]
    o = mesh(
        name,
        v,
        [
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ],
        m,
        None,
        False,
    )
    bevel(o, min(b, min(dim) * 0.28))
    if rot:
        o.data.transform(rot.to_4x4())
    o.data.transform(Matrix.Translation(V(loc)))
    proj(
        o.data,
        scale,
        max(range(3), key=lambda j: dim[j]) if axis == None else axis,
        (rnd.random(), rnd.random()),
        m == "Piano",
    )
    if bind:
        o.vertex_groups.new(name=bind).add(
            list(range(len(o.data.vertices))), 1, "REPLACE"
        )
    return o


def grid(
    name,
    rows,
    m,
    closed=True,
    cap=True,
    bind=None,
    rep=(1, 1),
    uvfun=None,
    rev=False,
    smooth=True,
):
    n = len(rows[0])
    h = len(rows)
    faces = []
    uv = []
    for j in range(h - 1):
        for i in range(n if closed else n - 1):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
            uv.append(
                [
                    uvfun(k, l)
                    if uvfun
                    else (rep[0] * k / (n if closed else n - 1), rep[1] * l / (h - 1))
                    for k, l in [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                ]
            )
    if cap:
        for j, inds in [(0, range(n - 1, -1, -1)), (h - 1, range(n))]:
            faces.append([j * n + i for i in inds])
            uv.append(
                [
                    (0.5 + 0.47 * cos(tau * i / n), 0.5 + 0.47 * sin(tau * i / n))
                    for i in inds
                ]
            )
    if rev:
        faces = [f[::-1] for f in faces]
        uv = [f[::-1] for f in uv]
    return mesh(name, [p for row in rows for p in row], faces, m, uv, smooth, bind)


def oval(name, c, r, m, bind=None, n=18, k=11):
    rows = []
    for j in range(k):
        t = -1.52 + 3.04 * j / (k - 1)
        rows.append(
            [
                (
                    c[0] + r[0] * cos(t) * cos(tau * i / n),
                    c[1] + r[1] * cos(t) * sin(tau * i / n),
                    c[2] + r[2] * sin(t),
                )
                for i in range(n)
            ]
        )
    return grid(name, rows, m, bind=bind)


def tube(name, ps, r, m, bind=None, n=8):
    ps = list(map(V, ps))
    rows = []
    for j, p in enumerate(ps):
        d = (ps[min(j + 1, len(ps) - 1)] - ps[max(j - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if not j else (a - d * a.dot(d)).normalized()
        b = d.cross(a)
        rows.append(
            [
                p
                + (a * cos(i * tau / n) + b * sin(i * tau / n))
                * (r[j] if type(r) in (tuple, list) else r)
                for i in range(n)
            ]
        )
    return grid(name, rows, m, bind=bind)


def loft(name, profile, m, bind=None, n=48, wr=None, rep=(1, 1), cap=True):
    rows = []
    for j, (z, x, y, w, d) in enumerate(profile):
        row = []
        for i in range(n):
            a = tau * i / n
            u = wr(a, z) if wr else 0
            row.append((x + (w + u) * sin(a), y - (d + u) * cos(a), z))
        rows.append(row)
    return grid(name, rows, m, bind=bind, rep=rep, cap=cap)


def rot(a, axis="Z"):
    return Matrix.Rotation(a, 3, axis)


def bake(name, animated=False):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(P / "scene" / (name + ".blend")))
    for o in list(S.objects):
        if o.type == "MESH":
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
    opts = dict(
        filepath=str(P / "export" / (name + ".glb")),
        export_format="GLB",
        export_yup=True,
        export_tangents=True,
        export_animations=animated,
        export_image_format="AUTO",
        export_materials="EXPORT",
        export_skins=animated,
    )
    if animated:
        opts.update(
            export_animation_mode="ACTIONS",
            export_force_sampling=True,
            export_frame_range=False,
            export_reset_pose_bones=True,
        )
    bpy.ops.export_scene.gltf(**opts)
