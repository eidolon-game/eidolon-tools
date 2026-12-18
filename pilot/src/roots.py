"""Promote skinned children of an untransformed armature container, per glTF 2."""

import json, struct
from pathlib import Path

p = Path("export/Kael.glb")
b = p.read_bytes()
l = struct.unpack_from("<I", b, 12)[0]
g = json.loads(b[20 : 20 + l])
s = g["scenes"][0]["nodes"]
for i in list(s):
    n = g["nodes"][i]
    for j in n.get("children", [])[:]:
        if "skin" in g["nodes"][j]:
            assert set(n) == {"children", "name"}
            n["children"].remove(j)
            s.append(j)
a = json.dumps(g, separators=(",", ":")).encode()
a += b" " * (-len(a) % 4)
p.write_bytes(
    b[:8] + struct.pack("<II", len(b) + len(a) - l, len(a)) + b[16:20] + a + b[20 + l :]
)
