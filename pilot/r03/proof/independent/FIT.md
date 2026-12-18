# R03 · Riscontro indipendente sulla variante Fit

**La vestibilità migliora in primo piano.** Nelle coppie di immagini Gambe a 138 e 168 il modello del video mostra piccole punte scure del panno fra i due bordi di cuoio, soprattutto sul gambale a destra nell’immagine. In Fit il panno entra nello stivale e il risvolto rimane continuo. Confrontando i fotogrammi del video con Gioco-Fit a 768 × 432, il cambiamento si distingue appena. Preferisco Fit per le riprese ravvicinate. Il video resta riferito al modello originale.

| File | SHA-256 |
| --- | --- |
| `export/Kael_Guild15.glb` del video | `a1864c9eab12b86b7e7527bb5c2640a2c3d2b55a87d7dd822955a8c965b231d2` |
| `export/Kael_Guild15_Fit.glb` | `2225dd9454c879133f364a24a4d8cc270a4782c055d372a63872a720b4f876c7` |
| `scene/Fit.blend` | `90e9943012c1493a07f77945a0f1f7a3db2095830b35460919645cc21edf2fc1` |

Ho confrontato i due GLB byte per byte. Cambiano solo posizioni, normali e tangenti di `Kael | Panno`. La correzione sposta 1 358 vertici fra 32,2 e 42,6 cm di altezza a riposo, fino a 14,85 mm in orizzontale. Restano invariati pesi, rig, materiali e otto animazioni.

In Blender 4.3.2 ho reimportato i due GLB separatamente a 24 fps. Le pose delle 17 ossa coincidono nei 48 campioni di Guild15, ogni 12 fotogrammi fra 0 e 360 e in tutti i fotogrammi 134–142 e 164–172. Nella fascia a riposo fra 28 e 45 cm ho contato le coppie di triangoli che si intersecano fra panno e pareti laterali dello stivale, escludendo le superfici quasi orizzontali del bordo. Per ogni campione il modello originale restituisce 244 coppie con Cuoio e 308 con Pelle ingrassata. Fit ne restituisce zero. Nei fotogrammi 138 e 168 della scena riaperta, i vertici deformati del panno coincidono con il reimport Fit.

La verifica riguarda l’orlo nelle pose campionate. **Unreal non verificato**.
