"""Build or check a standalone tangent-only repair of the pinned Crawler GLB."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

import numpy as np
import PIL

MODEL = "CatacombCrawler.glb"
REF = Path("previews/art-fidelity/crawler") / MODEL
INPUTS = {
    REF: "9b670d65475e087e5bbc87b87c915f0e68248196b945d9095fed758ff8ee8094",
    Path("scripts/assets/refine_catalog_surfaces.py"): "0317b3eb389bddf7d97fcbf596053558e14b266a89135da3383783b4d56e517d",
    Path("scripts/assets/surface_tiles.py"): "dd4c4fb90a628721f29e9771424c8f9afb9efb5d171db01a750313696e819d01",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def channel(doc, data, number):
    # These particular files only use dense little-endian U16 indices and F32 attributes.
    acc = doc["accessors"][number]
    view = doc["bufferViews"][acc["bufferView"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    dtype = np.dtype({5126: "<f4", 5123: "<u2"}[acc["componentType"]])
    require("sparse" not in acc and not acc.get("byteOffset", 0) and "byteStride" not in view
            and view["byteLength"] == acc["count"] * width * dtype.itemsize, "unexpected accessor")
    return np.frombuffer(data, dtype, acc["count"] * width, view["byteOffset"]).reshape(-1, width)


def primitives(doc):
    return [p for m in doc["meshes"] for p in m["primitives"]]


def inspect(doc, data):
    mapped = missing = triangles = tangents = vertices = 0
    max_dot = max_length_error = 0.
    for p in primitives(doc):
        a = p["attributes"]
        pos, uv, n = (channel(doc, data, a[k]) for k in ("POSITION", "TEXCOORD_0", "NORMAL"))
        idx = channel(doc, data, p["indices"]).reshape(-1, 3)
        require(len(pos) == len(uv) == len(n) and idx.max() < len(pos), "vertex layout")
        require(all(np.isfinite(v).all() for v in (pos, uv, n)), "non-finite geometry")
        require(np.all(np.abs(np.linalg.det(uv[idx[:, 1:]] - uv[idx[:, :1]])) > 1e-10), "degenerate UV")
        triangles += len(idx)
        textured = "normalTexture" in doc["materials"][p["material"]]
        mapped += textured
        if "TANGENT" not in a:
            missing += textured
            continue
        t = channel(doc, data, a["TANGENT"])
        require(t.shape == (len(pos), 4) and np.isfinite(t).all() and
                np.all(np.abs(t[:, 3]) == 1), "invalid tangent or handedness")
        tangents += 1
        vertices += len(t)
        max_dot = max(max_dot, float(abs((n * t[:, :3]).sum(axis=1)).max()))
        for v in (n, t[:, :3]):
            max_length_error = max(max_length_error, float(abs(np.linalg.norm(v, axis=1) - 1).max()))
    require(max(max_dot, max_length_error) < .001, "non-orthonormal frame")
    return dict(mapped=mapped, missing=missing, triangles=triangles, tangents=tangents,
                tangent_vertices=vertices, max_dot=max_dot, max_length_error=max_length_error)


def verify_maps(api, doc, data):
    hashes = {}
    for image in doc["images"]:
        family, rough, metal, role = image["name"].split("-", 3)
        layers = api.render_maps(family, 1024, float(rough), float(metal))
        expected = layers[("base-color", "normal", "roughness-metal").index(role)]
        view = doc["bufferViews"][image["bufferView"]]
        start = view["byteOffset"]
        require(data[start:start + view["byteLength"]] == expected, "map drift: " + image["name"])
        hashes[image["name"]] = sha256(expected).hexdigest()
    require(len(hashes) == 15, "incomplete PBR maps")
    return hashes


def bake(api, src, temp, blender):
    doc, data = api.decode_glb(src)
    arrays = {}
    for i, p in enumerate(primitives(doc)):
        a = p["attributes"]
        for k in ("POSITION", "NORMAL", "TEXCOORD_0"):
            arrays[f"{i}_{k}"] = channel(doc, data, a[k]).copy()
        arrays[f"{i}_indices"] = channel(doc, data, p["indices"]).copy()
    np.savez(temp / "geometry.npz", **arrays)
    blender("tangents", temp)
    with np.load(temp / "frames.npz") as frames:
        for i, p in enumerate(primitives(doc)):
            a = p["attributes"]
            t = frames[str(i)]
            if "TANGENT" in a:
                old = channel(doc, data, a["TANGENT"]).copy()
                require(np.array_equal(t[:, 3], old[:, 3]) and
                        np.min((t[:, :3] * old[:, :3]).sum(axis=1)) > .999, "basis drift")
                continue
            view = api.append_view(doc, data, t.astype("<f4").tobytes(), target=34962)
            a["TANGENT"] = len(doc["accessors"])
            doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(t), type="VEC4"))
    return api.encode_glb(doc, data)


def verify_change(api, src, result):
    old, buf = api.decode_glb(src)
    new, extended = api.decode_glb(result)
    stats = inspect(new, extended)
    require(stats["missing"] == 0, f'{stats["missing"]} normal-mapped primitives without TANGENT')
    require(extended.startswith(buf), "existing binary data changed")
    # Strip only the added references, descriptors and byte count. Everything else must match.
    pairs = zip(primitives(old), primitives(new), strict=True)
    for original, modified in pairs:
        if "TANGENT" not in original["attributes"]:
            modified["attributes"].pop("TANGENT")
    for key in ("accessors", "bufferViews"):
        del new[key][len(old[key]):]
    new["buffers"] = old["buffers"]
    require(new == old, "existing GLB structure changed")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Tools tree containing the pinned Cloud files")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="fresh directory outside version control")
    mode.add_argument("--check", type=Path, help="compare a GLB with the reproducible build")
    parser.add_argument("--render", action="store_true", help="also render the two reimports")
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    root = args.source.resolve()
    for path, digest in INPUTS.items():
        require(sha256((root / path).read_bytes()).hexdigest() == digest, f"input drift: {path}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / "scripts/assets"))
    import refine_catalog_surfaces as api

    def blender(*commands):
        worker = Path(__file__).with_name("blender_crawler.py")
        subprocess.run([args.blender, "-b", "--factory-startup", "--python-exit-code", "1",
                        "-t", "4", "-P", str(worker), "--", *map(str, commands)], check=True)

    src = (root / REF).read_bytes()
    doc, buf = api.decode_glb(src)
    before = inspect(doc, buf)
    if args.check:
        require(not args.render, "use --render with --out")
        candidate = args.check.read_bytes()
        verify_change(api, src, candidate)
    else:
        out = args.out.resolve()
        require(not out.exists() and root not in out.parents and
                not any((p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in out.parents), "use a new, external directory")
    maps = verify_maps(api, doc, buf)
    with tempfile.TemporaryDirectory() as temp:
        result = bake(api, src, Path(temp), blender)
    after = verify_change(api, src, result)
    digest = sha256(result).hexdigest()
    if args.check:
        require(candidate == result, "candidate differs from deterministic rebuild")
        print("PASS", digest, after)
        return
    out.mkdir(parents=True, exist_ok=False)
    (out / MODEL).write_bytes(result)
    blender("reimport", root / REF, out, "render" if args.render else "measure")
    report = dict(source_sha256=INPUTS[REF], output_sha256=digest, before=before, after=after,
                  python=platform.python_version(), numpy=np.__version__, pillow=PIL.__version__,
                  reimport=json.loads((out / "reimport.json").read_text()), maps_sha256=maps)
    (out / "review.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", digest, before, after)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"FAIL: {exc}")
