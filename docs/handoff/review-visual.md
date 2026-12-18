# Independent review → 18 Pipeline, 11 Creatures, 20 QA and 00

Local-only feature/review-crawler-pbr. Implementation 0b6dbda84bec58f210b8b346207ea7601eefa9ea from b0b03fccc9dc76cc0334e08ba75d9e24e3578315. No issue, PR or remote claim submitted. Coordinate D012 before adoption. The input tree is separately pinned at fbe3975cad233f2cd7542de212f8f8d72f51c528. The baseline alone lacks the catalog. No alteration to Game, presets, art or shared scripts.

## Reproduce

From the patched Tools checkout, set CLOUD to a separate Tools fbe3975 checkout, OUT to a new directory outside Git. Use Python 3.12.14, NumPy 2.3.5, Pillow 13.0.0 and Blender 4.3.2 on PATH (Linux x86_64 run). Other encoders and Blender versions may differ. The map test requires byte parity.

```sh
python3 -B scripts/review_visual/crawler.py "$CLOUD" --out "$OUT" --render
python3 -B scripts/review_visual/crawler.py "$CLOUD" --check "$OUT/CatacombCrawler.glb"
python3 -B scripts/review_visual/test_crawler.py "$CLOUD"
```

## Done

- Pinned internal catalog art and surface scripts by SHA-256. Regenerated all 15 embedded 1024 maps byte for byte. No third-party art or additional license. EIDOLON copyright remains in force.
- Filled missing tangent frames only, on the final triangles. Blender calculated split tangents with the glTF import UV convention. Checked sign and direction against all 85 existing primitives, preserved existing frames. Preserved binary prefix and JSON structure apart from the appended frames and references.
- 93 → 0 of 174 normal-mapped primitives missing tangents. Two fresh outputs identical, SHA-256 677f7967fb815fdc9b70968380e167d124900d8b6985b0104f4028c8e21f208e. Reimport retained 141 meshes, 30032 triangles and 12 materials. Both 960×540 RGB pairs matched exactly. This verifies data integrity, with no visible improvement shown. The default PNG metadata may differ.
- CLI negatives detected the published omission, invalid w, changed texture, changed transform and attempted overwrite. External outputs include review.json, reimport.json, the GLB and optional whole/close pairs. Require a passing exit and review.json. Ignore partial files after failure.

## Not done and next

The source is the static GLB in previews/art-fidelity/crawler. It does not reproduce the upstream author's entire Blender session. A separate original → geometry → maps route changes triangulation. Do not replace the catalog or ship automatically. 18 should verify importer basis and normal orientation in Unreal, 11 and 14 rig and review the readable wind-up, 20 test import, scale, contacts, camera, collision and timings at abyss_001. 00 and 19 reconcile UE 5.6 checks with D011 before running a packaged campaign.
