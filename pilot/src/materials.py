"""Audit encoded glTF slots and estimate contrast in the contact patches of the actual counter."""

import numpy as np, json, hashlib, struct, io
from pathlib import Path
from PIL import Image

out = {}
for path in sorted(Path("export").glob("*.glb")):
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20 : 20 + n])
    data = memoryview(b)[28 + n :]

    def im(info):
        i = g["images"][g["textures"][info["index"]]["source"]]
        v = g["bufferViews"][i["bufferView"]]
        p = v.get("byteOffset", 0)
        return i["name"], np.asarray(
            Image.open(io.BytesIO(data[p : p + v["byteLength"]])).convert("RGB")
        )

    rows = {}
    for m in g["materials"]:
        r = m["pbrMetallicRoughness"]
        name = m["name"]
        row = {}
        if "baseColorTexture" in r:
            for label, info in [
                ("BC", r["baseColorTexture"]),
                ("N", m["normalTexture"]),
                ("ORM", r["metallicRoughnessTexture"]),
            ]:
                filename, emb = im(info)
                assert filename == name + "_" + label
                ref = np.asarray(Image.open("maps/" + filename + ".png").convert("RGB"))
                delta = np.abs(emb.astype("i2") - ref)
                # glTF uses only G/B in metallicRoughnessTexture. R is not sampled here.
                if label == "ORM":
                    delta = delta[:, :, 1:]
                row[label] = dict(
                    dimension=list(emb.shape[:2]), max_delta=int(np.max(delta))
                )
                assert np.max(delta) <= 1, (filename, np.max(delta))
                if name == "Piano" and label == "ORM":
                    rough = emb[:, :, 1].astype(float) / 255

                    def spot(x, y):
                        h, w = rough.shape
                        u = int((0.5 + x / 2.4) * w)
                        v = int((0.5 - y / 0.8) * h)
                        return float(rough[v - 28 : v + 28, u - 40 : u + 40].mean())

                    row["roughness"] = dict(
                        left=spot(-0.59, -0.34),
                        right=spot(0.025, -0.35),
                        control=spot(0.755, 0.31),
                    )
                    assert (
                        max(row["roughness"]["left"], row["roughness"]["right"]) + 0.12
                        < row["roughness"]["control"]
                    )
                if name == "Piano" and label == "BC":
                    row["board_hashes"] = [
                        hashlib.sha256(a.tobytes()).hexdigest()
                        for a in np.split(emb, 4)
                    ]
                    assert len(set(row["board_hashes"])) == 4
            rows[name] = row
    out[path.stem] = rows
Path("proof/materials.json").write_text(json.dumps(out, indent=2))
print(out["Banco"]["Piano"])
