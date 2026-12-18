"""Optional A/B on the pinned R1 output only. Keep all non-bone data."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

import crawler as c

BASE = "677f7967fb815fdc9b70968380e167d124900d8b6985b0104f4028c8e21f208e"
ROLES = ("base-color", "normal", "roughness-metal")
SIZE = 1024


def bone_maps(surface):
    """Periodic mottle, mineral grain and sparse pores. No connected cellular boundaries."""
    def noise(x, y, seed):
        return surface.lattice(SIZE, x, y, seed)

    wash = noise(8, 11, 23)
    grain = .58 * noise(52, 35, 24) + .42 * noise(131, 73, 25)
    fine = noise(360, 371, 26)
    stains = np.clip((.48 * wash + .32 * grain + .20 * noise(22, 24, 27) - .55) * 4, 0, 1)
    pores = np.clip((noise(198, 187, 28) - .77) * 5, 0, 1) * (.35 + .65 * wash)
    height = .12 * grain + .10 * fine - .17 * pores - .05 * stains
    value = .74 + .14 * grain + .09 * fine - .16 * stains - .15 * pores
    color = np.stack((value, value - .025 * stains, value - .07 * stains), axis=-1)
    rough = np.clip(.60 + .20 * grain + .10 * fine + .09 * stains + .07 * pores, .48, .96)
    packed = np.stack((np.ones_like(rough), rough, np.zeros_like(rough)), axis=-1)
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    normal = np.stack((-2.9 * dx, 2.9 * dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return [surface.encode(color, jpeg=True), surface.encode(.5 * normal + .5), surface.encode(packed)]


def pixels(blob):
    with Image.open(BytesIO(blob)) as image:
        c.require(image.size == (SIZE, SIZE) and image.mode == "RGB", "wrong map format")
        return np.asarray(image, dtype=np.float32) / 255


def metrics(blobs, seams):
    color, normals, packed = map(pixels, blobs)
    length_error = np.abs(np.linalg.norm(normals * 2 - 1, axis=-1) - 1).max()
    c.require(length_error < .008 and np.all(normals[:, :, 2] > .5), "normal map invalid")
    c.require(np.all(packed[:, :, 2] == 0) and np.all(packed[:, :, 0] == 1), "packing drift")
    # Compare the actual former cell boundaries with regions away from them.
    gray = color.mean(axis=2)
    contrast = gray[seams < .05].mean() - gray[seams > .7].mean()
    return dict(former_seam_contrast=float(contrast), mean_color=float(gray.mean()),
                std_color=float(gray.std()), mean_roughness=float(packed[:, :, 1].mean()),
                max_normal_error=float(length_error), sha256=[sha256(b).hexdigest() for b in blobs])


def replace(api, surface, source):
    doc, data = api.decode_glb(source)
    views = doc["bufferViews"]
    by_name = {image["name"]: image["bufferView"] for image in doc["images"]}
    ids = [by_name["bone-0.8-0-" + role] for role in ROLES]

    def payload(view, binary):
        start = view["byteOffset"]
        return binary[start:start + view["byteLength"]]

    proposed = bone_maps(surface)
    seams = surface.cellular_seams(SIZE, 23, 101)
    before = metrics([payload(views[i], data) for i in ids], seams)
    after = metrics(proposed, seams)
    c.require(abs(after["former_seam_contrast"]) < .01, "cell grid still present")
    c.require(abs(before["mean_color"] - after["mean_color"]) < .03, "albedo drift")
    c.require(after["std_color"] > .035, "flat color")
    c.require(abs(before["mean_roughness"] - after["mean_roughness"]) < .05, "roughness drift")
    changes = dict(zip(ids, proposed, strict=True))
    new = bytearray()
    for i, view in enumerate(views):
        part = changes[i] if i in changes else payload(view, data)
        new.extend(b"\0" * (-len(new) % 4))
        view.update(byteOffset=len(new), byteLength=len(part))
        new.extend(part)
    result = api.encode_glb(doc, new)
    old, buf = api.decode_glb(source)
    check, out = api.decode_glb(result)
    diff = [i for i, (a, b) in enumerate(zip(old["bufferViews"], check["bufferViews"], strict=True))
            if payload(a, buf) != payload(b, out)]
    c.require(sorted(ids) == diff, "unexpected changed views")
    for key in ("bufferViews", "buffers"):
        check[key] = old[key]
    c.require(check == old, "scene or material assignments changed")
    c.require(c.inspect(doc, out)["missing"] == 0, "lost R1 tangent frames")
    return result, dict(before=before, after=after, changed_buffer_views=diff, total_views=len(views))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cloud", type=Path)
    parser.add_argument("r1", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--blender", default="blender")
    args = parser.parse_args()
    root, base, folder = (p.resolve() for p in (args.cloud, args.r1, args.output))
    c.require(not folder.exists() and root not in folder.parents and base.parent not in folder.parents
              and not any((p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in folder.parents),
              "use a fresh directory outside Git and R1")
    source = base.read_bytes()
    c.require(sha256(source).hexdigest() == BASE, "expected exact R1 GLB")
    for path, digest in c.INPUTS.items():
        c.require(sha256((root / path).read_bytes()).hexdigest() == digest, f"input drift: {path}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / "scripts/assets"))
    import refine_catalog_surfaces as api
    import surface_tiles as surface
    result, report = replace(api, surface, source)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / c.MODEL).write_bytes(result)
    worker = Path(__file__).with_name("blender_crawler.py")
    subprocess.run([args.blender, "-b", "--factory-startup", "--python-exit-code", "1", "-t", "4",
                    "-P", str(worker), "--", "reimport", str(base), str(folder), "render"], check=True)
    report.update(source_sha256=BASE, output_sha256=sha256(result).hexdigest(),
                  reimport=json.loads((folder / "reimport.json").read_text()))
    for view in ("whole", "close"):
        a, b = [np.asarray(Image.open(folder / f"{i}-{view}.png").convert("RGB"), dtype=int)
                for i in ("before", "after")]
        report[f"{view}_pixels_changed"] = int(np.any(a != b, axis=2).sum())
    (folder / "bone.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", report["output_sha256"])


if __name__ == "__main__":
    main()
