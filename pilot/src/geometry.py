import numpy as np, struct, json, hashlib
from pathlib import Path
from PIL import Image
import io


def check(path):
    b = path.read_bytes()
    l = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20 : 20 + l])
    buf = memoryview(b)[28 + l :]

    def get(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return np.frombuffer(
            buf,
            dtype={5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[
                a["componentType"]
            ],
            count=a["count"]
            * {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]],
            offset=v.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(a["count"], -1)

    out = dict(
        sha256=hashlib.sha256(b).hexdigest(),
        images={},
        primitives=[],
        animations=[a["name"] for a in g.get("animations", [])],
    )
    for i in g["images"]:
        v = g["bufferViews"][i["bufferView"]]
        pos = v.get("byteOffset", 0)
        im = Image.open(io.BytesIO(buf[pos : pos + v["byteLength"]]))
        im.load()
        out["images"][i["name"]] = im.size
    for mesh in g["meshes"]:
        for pr in mesh["primitives"]:
            m = g["materials"][pr["material"]]
            a = {k: get(i).astype("d") for k, i in pr["attributes"].items()}
            tri = get(pr["indices"]).ravel()
            assert all(np.isfinite(v).all() for v in a.values())
            p = a["POSITION"][tri].reshape(-1, 3, 3)
            u = a["TEXCOORD_0"][tri].reshape(-1, 3, 2)
            cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            da = np.linalg.norm(cross, axis=1)
            du = u[:, 1] - u[:, 0]
            dv = u[:, 2] - u[:, 0]
            area = abs(du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0])
            t = a["TANGENT"]
            n = a["NORMAL"]
            e = dict(
                material=m["name"],
                triangles=len(p),
                tex="baseColorTexture" in m["pbrMetallicRoughness"],
                collapsed=int(sum(da < 1e-14)),
                flat_uv=int(sum(area < 1e-14)),
                bad_normals=int(sum(abs(np.linalg.norm(n, axis=1) - 1) > 0.0001)),
                bad_tangents=int(
                    sum(
                        (abs((t[:, :3] * n).sum(1)) > 0.001)
                        | (abs(np.linalg.norm(t[:, :3], axis=1) - 1) > 0.001)
                    )
                ),
                opposed=int(
                    sum(
                        (cross * a["NORMAL"][tri].reshape(-1, 3, 3).mean(1)).sum(1)
                        < -1e-12
                    )
                ),
            )
            if "WEIGHTS_0" in a:
                assert abs(a["WEIGHTS_0"].sum(1) - 1).max() < 0.0001
            out["primitives"].append(e)
            if sum(
                v for k, v in e.items() if k not in ["material", "triangles", "tex"]
            ):
                print(path, e)
    return out


report = {p.stem: check(p) for p in Path("export").glob("*.glb")}
Path("proof/geometry.json").write_text(json.dumps(report, indent=2))
