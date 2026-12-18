# Optional material study → 11, 18 and 20

Local feature/review-crawler-bone. Code 4a4330850eb6809079a0de0ff57d158c0e4d6d72 on top of R1 ec1afea. No PR. No claim published. Accept R1 independently. Use the same environment and CLOUD path as [R1](review-visual.md). R1 is the generated file, B a fresh sibling directory.

```sh
python3 -B scripts/review_visual/bone_ab.py "$CLOUD" "$R1" "$B"
```

The close-up showed a dark cellular grid across the forehead and horn. The shared stone/bone recipe uses a 23-cell boundary mask for bone. Replace only the three internal bone maps in an external GLB. Compare average encoded RGB away from the original boundaries (mask < .05) against the lines (mask > .7). Absolute contrast 0.21389 → 0.00056. Mean color 0.8503 → 0.8330 and roughness 0.7548 → 0.7609. The contrast metric only tests that particular grid. Three changed payloads out of 797, topology, assignments, tangent frames and dimensions retained. Blender reimport and matching whole/close renders completed. Output SHA-256 22cb7b61d4c86863cd7c3feda0b398e89beccbdd14b918dafaa8e076fe30c3ba.

All five materials using this triplet change, including enamel and chalk edges. The new bone reads softer. The chitin grid and rigid joints remain. Check wear at the edge, tooth gloss, highlights and legibility during motion in Unreal before accepting. No rig, animation or gameplay change. No third-party inputs. This script leaves the production surface generator untouched.
