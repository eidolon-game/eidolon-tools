# Eidolon · Modelli di revisione e prove visive

Ogni cartella R identifica una prova. Le varianti documentano scelte di grafica e movimento. Nessuna promozione automatica nella build. I nomi delle patch e gli SHA dei rami di lavoro nei rapporti sono riferimenti storici. Questo checkpoint raccoglie gli ultimi file di ogni filone, senza la cronologia operativa. Gli input di altri reparti restano nelle basi di origine.

## MortarLeech

- [GLB D con sei secondi di movimento](R28/MortarLeech_R28D.glb) e [controllo B](R28/inputs/MortarLeech_R27.glb)
- [FBX D](R28/transfer/MortarLeech.fbx), [mappatura dei materiali](R28/transfer/PBR.json) e [texture](R28/transfer/textures)
- [Confronto in movimento](R28/MortarLeech-B-D.mp4), [ciclo B](R27/MortarLeech-R27.mp4) e [misure](R28/proof)
- [Risultati e limiti](../../docs/handoff/review-leech-band.md) e [script](../../scripts/review_visual)

![Apertura dell'uncino e campionamento delle viste](R28/Confronto.png)

Il confronto affianca B a sinistra e D a destra, fotogrammi 36–95. Il GLB D include l'intero ciclo. Per ripetere i controlli in una copia di lavoro, copiare R28 fuori dal repository, aggiungere in inputs il [modello statico di origine](https://github.com/eidolon-game/eidolon-tools/blob/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/art-fidelity/catacombs/MortarLeech/MortarLeech.glb) e passare la cartella della copia a `python3 -B scripts/review_visual/leech_band_tests.py`. L'originale ha SHA-256 `796479daf1aa1851e56342843f786e3694f48df3945066c6a07068d003382880`.

## Origine dei modelli

- R01–R05, [Crawler del catalogo del progetto](https://github.com/eidolon-game/eidolon-tools/tree/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/art-fidelity). R01 include anche la variante ossea R02. R03 è una prova di inquadratura.
- R06 e R08, [moduli e superfici procedurali](https://github.com/eidolon-game/eidolon-tools/tree/31edb07e086fd7ca18e1d6ac344083bae986bdbb/environment_art). R07 riguarda la superficie della [spada da recluta](https://github.com/eidolon-game/eidolon-tools/blob/fbe3975cad233f2cd7542de212f8f8d72f51c528/equipment/build_valdris_sword.py). R09 è un controllo di passaggio.
- R10–R13 e R18–R25, [oggetti e materiali originali della Prima Discesa](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py).
- R14–R17, [moduli originali di cava](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_quarry_threshold_kit.py).
- R27 e R28, [fauna originale delle Cripte](https://github.com/eidolon-game/eidolon-tools/tree/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/art-fidelity/catacombs).

Per verificare le copie locali, eseguire `sha256sum -c SHA256SUMS` da questa cartella. I risultati riguardano il controllo offline. Importazione, licenza di distribuzione del gioco, valutazione artistica, collisione, LOD e prestazioni richiedono conferma separata.
