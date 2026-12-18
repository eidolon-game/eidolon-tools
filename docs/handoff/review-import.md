# R7 · Revisione → 12, 13, 18 e QA 20 · Integrazione 00

Tools locale feature/review-slice-import, codice 4e8d33dd36a39cd13aa75aa922094c2a3ed4120c da integration/studio b0b03fccc9dc76cc0334e08ba75d9e24e3578315. Solo scripts/review_visual/slice_gate.py, scripts/review_visual/slice_tests.py e questo passaggio. Nessuna PR o presa in carico pubblicata. Ricontrollare D012 prima di adottare.

## Replica

Usare Python 3.12, NumPy 2.3.5 e Pillow 13.0.0 come nella prova. Dal checkout Tools con patch 11. CLOUD è un secondo checkout in sola lettura di Tools fbe3975cad233f2cd7542de212f8f8d72f51c528. KIT contiene manifest.json e dieci moduli con altrettanti proxy da Tools #5 a 31edb07e086fd7ca18e1d6ac344083bae986bdbb. A e B devono essere directory nuove esterne a Git e agli ingressi.

```sh
python3 -B scripts/review_visual/slice_gate.py "$CLOUD" "$KIT" "$A"
python3 -B scripts/review_visual/slice_gate.py "$CLOUD" "$KIT" "$B" --pbr "$A/pbr" --repair
python3 -B scripts/review_visual/slice_tests.py "$CLOUD" "$KIT" "$A/pbr"
```

Esaminare gate.json. Codice 2 BLOCK per problemi oggettivi sul lotto, 1 REVIEW se restano eccezioni tecniche, 0 PASS per i soli controlli offline. Senza rapporto completo fermarsi. A restituisce 2, B restituisce 1, i test restituiscono 0. A rigenera soltanto la spada con upgrade e richiama inspect_model di check_catalog_surfaces. In alternativa passare --pbr con la cartella del pacchetto contenente first-descent/valdris_recruit_sword.glb. SHA obbligatori, nessuna riscrittura degli originali.

## Decisione proposta

Bloccare il derivato PBR e3a4141d5f70cb70e7b30ffd334486f4f41e289347b12658a4e4a54a9ed3eafa. La proiezione planare riduce a una linea sei triangoli sul fondo della lama. Nella copia sword-cap-uv.glb ee5d1b699edd70134c4c481fda08fe84af559626ae5f4209d422ba1dc5af0f7d cambiano solo otto coordinate U disgiunte dalle facce laterali. Area UV 0 → 0,000553683 su 358,8 mm² dopo reimportazione Blender 4.3.2. Guardia nascosta solo per la presa di servizio. La versione rifinita 30bb84e7 ha una geometria diversa e resta invariata. Valutare con 13 la versione da portare in prova.

Sul lotto con sostituzione restano 11 PASS tecnici (10 file di collisione e modello sorgente scalare) e 12 REVIEW. I 37 gruppi del kit e le 18 primitive della spada corretta hanno normal map senza tangenti esplicite. La spada rifinita ha tangenti su 24 primitive e densità UV da rivedere. Gli avvisi di stiramento oltre 8 e rapporto P95/P05 oltre 4 sono soglie esplorative. I 37 proxy UCX sono scatole separate corrispondenti ai dati di 12. Nessun proxy dichiarato per la spada.

Otto prove superate, inclusi canali corrotti, scala ×100, mappa mancante e collisione spostata di 1 cm. Verificati a parte proxy assente, GLB sostituito e rifiuto di sovrascrittura. Controlli di progetto superati. Nessun test Unreal.

12 riveda le parti lunghe e sottili. 13 valuti il metallo con guardia montata e la presa reale. 18/20 verifichino unità, assi e pivot, generazione o importazione MikkTSpace, verso del verde, compressione e spazi colore, associazione collisioni, socket e resa in movimento. 00 mantiene la decisione di integrazione.
