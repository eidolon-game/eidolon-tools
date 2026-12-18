"""Dry-run the independent R1 handoff. Never execute a delivered script or update a checkout."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLOUD = "fbe3975cad233f2cd7542de212f8f8d72f51c528"
R1 = "ec1afea31889bc091b62cd97850825a632b8b389"
MASTER = "previews/art-fidelity/crawler/CatacombCrawler.glb"
MASTER_SHA256 = "9b670d65475e087e5bbc87b87c915f0e68248196b945d9095fed758ff8ee8094"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_verified(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return data


def inspect_glb(data):
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected GLB 2.0")
    gltf = json.loads(data[20:20+length])
    size, kind = struct.unpack_from("<I4s", data, 20+length)
    binary = memoryview(data)[28+length:]
    if kind != b"BIN\0" or size != len(binary) or len(gltf["buffers"]) != 1 or "uri" in gltf["buffers"][0]:
        raise ValueError("Expected one embedded GLB buffer")

    def vectors(index, width):
        acc = gltf["accessors"][index]
        view = gltf["bufferViews"][acc["bufferView"]]
        stride = view.get("byteStride", width*4)
        offset = acc.get("byteOffset", 0)
        start = view.get("byteOffset", 0)
        count = acc["count"]
        if (view["buffer"] != 0 or "sparse" in acc or acc["componentType"] != 5126
                or acc["type"] != f"VEC{width}" or count < 1 or stride < width*4
                or min(start, offset) < 0 or start + view["byteLength"] > len(binary)
                or offset + stride*(count-1) + width*4 > view["byteLength"]):
            raise ValueError("Unsupported or invalid float accessor")
        return [struct.unpack_from(f"<{width}f", binary, start+offset+i*stride) for i in range(count)]

    mapped = missing = 0
    positions = hashlib.sha256()
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            points = vectors(attrs["POSITION"], 3)
            # Ignore tangent-induced splits, but retain the set of positions per primitive.
            positions.update(json.dumps(sorted(set(points)), allow_nan=False).encode())
            if "material" not in prim or "normalTexture" not in gltf["materials"][prim["material"]]:
                continue
            mapped += 1
            if "TANGENT" not in attrs:
                missing += 1
                continue
            tangents = vectors(attrs["TANGENT"], 4)
            if len(tangents) != len(points):
                raise ValueError("Position/tangent count mismatch")
            for x, y, z, sign in tangents:
                norm = x*x + y*y + z*z
                if sign not in (-1, 1) or not math.isfinite(norm) or abs(norm-1) > 0.001:
                    raise ValueError("Non-unit or invalid tangent")
    return dict(sha256=digest(data), normal_mapped=mapped, missing=missing, positions=positions.hexdigest())


def git(*args, cwd=ROOT, env=None, data=None):
    return subprocess.run(["git", *args], input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
                          cwd=cwd, env=env).stdout


def check_patch(patch, base, paths, *, repo=ROOT, source=CLOUD, revision=R1):
    if base != source or not patch.startswith(f"From {revision} ".encode()):
        raise ValueError("Wrong Cloud base or unexpected R1 format-patch header")
    head = git("rev-parse", "HEAD", cwd=repo).decode().strip()
    git("merge-base", "--is-ancestor", source, head, cwd=repo)
    if git("status", "--porcelain", cwd=repo):
        raise ValueError("Use a clean checkout to compare staging")
    objects = git("rev-parse", "--path-format=absolute", "--git-path", "objects", cwd=repo).decode().strip()
    with tempfile.TemporaryDirectory(prefix="eidolon-r1-") as folder:
        # All index, tree and blob writes go to a disposable bare repository.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = objects
        def isolated(*args, data=None):
            return git(*args, cwd=folder, env=env, data=data)
        isolated("init", "--bare", "--quiet")
        trees = {}
        for label, ref in (("cloud", source), ("staging", head)):
            isolated("read-tree", ref)
            isolated("apply", "--cached", "--check", "-", data=patch)
            isolated("apply", "--cached", "-", data=patch)
            changed = isolated("diff", "--cached", "--no-renames", "--name-only", "-z", ref)
            actual = set(changed.decode().rstrip("\0").split("\0"))
            if actual != set(paths) or not actual or "" in actual:
                raise ValueError(f"Review R1 paths: {sorted(actual)}")
            trees[label] = isolated("write-tree").decode().strip()
        # A format-patch From line alone cannot prove authorship or the commit object.
        try:
            raw = subprocess.check_output(["git", "cat-file", "commit", revision], cwd=folder,
                                          env=env, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            raw = None
        if raw is not None:
            header = raw.partition(b"\n\n")[0].splitlines()
            if (header[0] != f"tree {trees['cloud']}".encode() or
                    [line for line in header if line.startswith(b"parent ")] != [f"parent {source}".encode()]):
                raise ValueError("Patch does not reconstruct the declared commit on Cloud")
        return dict(base=source, staging=head, declared_commit=revision, commit_checked=raw is not None,
                    patch_sha256=digest(patch), paths=sorted(actual), temporary_trees=trees)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patch", type=Path)
    parser.add_argument("--patch-sha256")
    parser.add_argument("--base")
    parser.add_argument("--file", action="append", help="One reviewed repository path per flag")
    parser.add_argument("--glb", type=Path)
    parser.add_argument("--glb-sha256")
    args = parser.parse_args()
    baseline = inspect_glb(read_verified(ROOT / MASTER, MASTER_SHA256))
    result = {"baseline": baseline, "applied": False}
    if any(vars(args).values()):
        if not all(vars(args).values()):
            parser.error("Supply patch, base, file list, candidate GLB and both independent SHA-256 values")
        patch = read_verified(args.patch, args.patch_sha256)
        candidate = inspect_glb(read_verified(args.glb, args.glb_sha256))
        if (candidate["missing"] or candidate["normal_mapped"] != baseline["normal_mapped"]
                or candidate["positions"] != baseline["positions"]):
            raise ValueError("R1 coverage or position set differs from the requested correction")
        result.update(candidate=candidate, comparison=check_patch(patch, args.base, args.file))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as failure:
        raise SystemExit(failure.stderr.decode(errors="replace"))
