# Veyr shot fitting → 12, 16, 08, 14 and QA 20

Local feature/review-veyr-fit @ code 74d48e1490c90b42b1a66750be3c5db1e5826d3c from b0b03fc. No PR or shared claim. Read-only. Inputs GAME at 863c0e14770bf5b4361c750bc9a2bda28c209f97. The pinned source files are identical on Game PR 30 at 72562e3. Uses the authored layout validator, existing capsule dimensions and interaction distance. Stops on source drift.

```sh
python3 -B scripts/review_visual/veyr_fit.py "$GAME" --original
python3 -B scripts/review_visual/veyr_fit.py "$GAME"
```

First command exits 1 for the old shot hypothesis from Docs 87af608 §5. Second exits 0 for the revised proposal. The proposed 120 × 220 cm opening, 30 cm of remaining wall, 651 standing positions at 1 cm increments (±10 cm depth and ±15 cm lateral), and three lines of sight are review assumptions. The house is still a solid box. No door, character, map or gameplay changes.

Proposed frame yaw −90°, origin (−1175,−630,0) on the facade. Foot mark (−1175,−530,0). Keep the reveal marker (−1120,−350,110). Worst center-to-marker distance 202.97 cm with 220 cm allowed. Nearest projected edge clearance 3 cm. H1, H2 and H5 central rays clear a standing radius 42 cm half-height 96 cm capsule by at least 5.18, 5.61 and 8.68 cm. See emitted JSON for world positions, aim and focal lengths. H0, H3 and H4 are outside this test.

Review with 08/16 before adopting. Test actual mesh, clothing, door swing, walls, line trace, event order, full frame and transitions in Unreal. Do not interpret this as a failed gameplay interaction in the current map or as a passing in-engine shot.
