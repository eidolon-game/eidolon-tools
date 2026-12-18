# R5 · Continuità dello Strisciante nella Prima Discesa

Revisione indipendente → 11/14, 17/18/20, integrazione 00. Tools locale feature/review-crawler-step da eed869740e6b91c38716fbb48ba83287de5699c5 (R4), codice 328bcaf259ad90875d5b28e8c4a713b2f9488aae. Solo scripts/review_visual/crawler_step.py e questo handoff. Proposta DCC, nessuna prenotazione remota né modifica di asset, animazioni, rig, input o combattimento. Verificare D012 e percorsi prima di prendere in carico.

## Riproduzione

Da Tools integration/studio b0b03fccc9dc76cc0334e08ba75d9e24e3578315 su copia separata applicare 05-sight.patch, poi 07-step.patch. Se già presente R4 verificare prima il suo script e saltare 05. Nessuna dipendenza da R2, R3 o dai branch privati di altri. Occorrono Blender 4.3.2, Game studio/cloud-foundation 863c0e14770bf5b4361c750bc9a2bda28c209f97 e due file dai pacchetti precedenti.

- MODEL = first/CatacombCrawler.glb di R1, SHA-256 677f7967fb815fdc9b70968380e167d124900d8b6985b0104f4028c8e21f208e.
- POSES = output/pose-deltas.json di R4, SHA-256 7f97386fbe50b2911481fc70f848e41b490380415b2e135593785dbd215e08a8.
- OUT è una cartella nuova fuori da Git. GAME è la radice di Game. Dal checkout Tools usare questo comando.

```sh
blender -b --factory-startup --python-exit-code 1 -t 4 -P scripts/review_visual/crawler_step.py -- "$GAME" "$MODEL" "$POSES" "$OUT"
```

Esigere uscita 0 e PASS R5. Per il filmato eseguire altre due volte con cartelle distinte aggiungendo rispettivamente `--render direct` e `--render step`. Il file film.py allegato monta le due serie. La vista in alto a destra rimuove il soffitto solo per la camera zenitale. Il calcolo delle maschere usa il guscio intero.

## Contratto della prova

Nel materiale disponibile mancano clip adiacenti di produzione. Il test costruisce un'entrata e un'uscita speculare sul GLB statico. F0 riposo, F24 R4 a 260 cm, F48 R4 a 140 cm, F72 R4 a 260 cm, F96 riposo. Lo spostamento del proxy e della camera serve a confrontare i due punti di misura. Il ritorno ripercorre la stessa curva. Nessun cambio di bersaglio o durata proposto al gioco. Centro fisso di abyss_001 (1500, 500, 0) cm, giocatore (1500 − distanza, 500, 96), camera (1150 − distanza, 545, 156), FOV orizzontale 90°, cubo 65 × 65 × 160 cm. Nessuna risposta dinamica della camera. Luce diagnostica R4.

A è una prova di interpolazione con piedi bassi, due segmenti rigidi per zampa e mandibole che seguono il progresso della rotazione. B alterna i due triangoli di appoggio, alza i piedi di 8,5 cm e li muove orizzontalmente dopo lo stacco. Il riferimento delle ginocchia anteriori avanza fino a 11 cm e l'apertura delle mandibole anticipa il massimo di occlusione. L'incremento temporaneo è 8° × sin²(πt) per lato in aggiunta a 8° × t nel tratto tra i recuperi, con t fra 0 e 1 dopo la curva quintica. Tutti gli estremi sono conservati.

- step-deltas.json, fotogrammi interi 0…48, 141 matrici per nome in convenzione R4. Per 49…96 usare 96 − F. Con il GLB appoggiato a −1 cm, M finale = T(centro) × delta × T(−centro) × M riposo. Metri, righe, vettori colonna. I mezzi fotogrammi sono risolti analiticamente dal codice. Nessun file è un clip importabile in UE.
- timeline.csv riporta 193 campioni per variante, ogni mezzo fotogramma a 30 fps, quindi 60 Hz. Gli indici 0…5 seguono step.json → legs. Quota minima della mesh caviglia e artigli rispetto al pavimento, appoggio entro ±1 mm, slittamento cumulativo della proiezione della caviglia tra campioni consecutivi in appoggio. Richiesti ≤1 mm per zampa, almeno tre appoggi, radice dentro il loro inviluppo convesso, penetrazione del pavimento ≤1 mm, errore ai giunti e agli estremi ≤0,01 cm.
- Nessuna nuova coppia di superfici con triangoli intersecati tra parti mobili distinte o col corpo, escluse le 109 coppie presenti a riposo elencate nel JSON. Separati omero, ulna, piede per zampa e le due mandibole. Controlli separati per cubo, ostacoli, distanza dalla capsula (≥3 cm) e braccio camera (sonda ipotetica da 12 cm con margine positivo). Nessuna misura di compenetrazione nelle giunture preesistenti, volume racchiuso, massa o dinamica. Tra campioni rimane possibile un contatto breve.
- Solo F24…72, 97 campioni di recupero. Primo triangolo del materiale Exposed throat a 960 × 540, almeno 500 pixel nella scena, 40% dei pixel della creatura isolata, componente connessa di quattro vicini ≥150 pixel. Gli estremi al riposo occultano la gola intenzionalmente nel test, con un solo pixel visibile. Soglie locali di revisione.

## Risultati e limiti

A. Slittamento cumulato da 190,80 a 257,45 cm per zampa sull'intero tragitto. Chipped dorsal lamella 2 e Humerus -1 0 si intersecano in 22 campioni (F34,5…39,5 e F56,5…61,5). Dieci campioni sotto soglia visiva, minimo 475 pixel a F37,5 e F58,5. Difetti del controllo sintetico, nessuna attribuzione al gioco.

B. Zero slittamento rilevato, almeno tre appoggi, margine minimo geometrico della radice 23,51 cm. Nessuna nuova coppia o urto con cubo o stanza. Margine stimato della capsula 6,101 cm, della sonda 30 cm. Errore massimo ai vertici sugli estremi 0,000323 cm. Gola minima 550 pixel, frazione minima 47,904%, regione connessa minima 209. R4 riprodotta con 602/745 e 792/1461 pixel.

11/14 devono valutare peso, torsione, velocità del passo e mandibole sul rig reale alla cadenza di combattimento fissata da 01/02. 17/18/20 devono riprovare in Unreal con asset importato, terreno, collisioni, camera con spring arm, Kael equipaggiato, luce di livello, secondo nemico e movimento laterale, in particolare la parete a +100 cm. Verificare indicazione visiva vs bersaglio di danno, catture temporali e frame time su hardware obiettivo. 00 decide l'integrazione. UE non eseguito. Nessun acquisto né licenza esterna aggiunta.
