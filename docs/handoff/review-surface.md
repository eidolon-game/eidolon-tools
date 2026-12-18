# R6 · Veyr, scala del materiale ai due passaggi

Revisione indipendente → 12 ambiente, 16 mondo, 14 camera, 18 pipeline, 08 continuità e 20 QA. Integrazione 00. Tools locale feature/review-veyr-surface da R3 1518087cd2135c55745e514848a7c3a3691d786f, codice 9401c079ca72938a8c3090b8a44157835b05d339. Due nuovi file, scripts/review_visual/veyr_surface.py e questo handoff. Nessuna prenotazione pubblicata. Prima dell'adozione riallineare D012 con 00.

## Provenienza e contratto

Nella base Game visibile il generatore usa ancora una scatola piena di 570 × 500 × 300 cm. Nessuna facciata privata verificabile. Prova indipendente su due spaccati aperti di 8 × 8 m di [Tools #5](https://github.com/eidolon-game/eidolon-tools/pull/5), feature/environment-art a 31edb07e086fd7ca18e1d6ac344083bae986bdbb. Risorse originali del reparto 12, tutti i diritti riservati. La direzione provvisoria di [Docs #8](https://github.com/eidolon-game/eidolon-docs/pull/8) prevede calce, quercia e lino, con luce calda. La cornice generata è in pietra. Nessuna decisione di sostituzione della facciata.

| Stato del banco | SHA-256 GLB in ingresso | Elementi esistenti |
|---|---|---|
| home_before | c372ebae8aa27518ef02ca1eb0cc0e2bf75e43ebf6eb68640b818959d9514072 | tavola, due sedie, cassa |
| home_present | 6725e3a917b7fd1abacb3087eff8ade4fc60543f1c3f5e98eff3311170396832 | tavola, due sedie, letto e giocattolo |

Rigenerati con environment_art/assemble_cutaways.py e dipendenze del reparto. Il manifesto c72f7590fc58c67fbf021af649e9a9b6bb42d5af764f3c0d627eafd88eb6d13a coincide con cycle02-evidence.md. Gli stati servono al confronto. Selezione e tempistiche restano a Save e Quest. Nessun segnale aggiunto, nessuna modifica a Game, al generatore di 12, agli originali o alla storia.

## Riproduzione

Tools integration/studio b0b03fccc9dc76cc0334e08ba75d9e24e3578315 su copia separata, poi 03-veyr.patch e 09-veyr-surface.patch. GAME in sola lettura a 863c0e14770bf5b4361c750bc9a2bda28c209f97. INPUT è la cartella dei due GLB, AB e C sono due cartelle nuove esterne a Git. Dal checkout Tools con Blender 4.3.2 Linux x86_64 CPU, AMD EPYC 9V45 virtualizzato.

```sh
blender -b --factory-startup --python-exit-code 1 -t 4 -P scripts/review_visual/veyr_surface.py -- "$GAME" "$INPUT" "$AB" --render
blender -b --factory-startup --python-exit-code 1 -t 4 -P scripts/review_visual/veyr_surface.py -- "$GAME" "$INPUT" "$C" --limestone
```

Senza flag si eseguono generazione, reimportazione e misure geometriche. Per una replica rapida aggiungere --width 320 --samples 2. Esigere uscita 0 e PASS. Ogni report riporta gli hash, le coordinate Blender in metri, i dati di tutti i triangoli e i campioni di luminanza delle prese richieste. I GLB con suffisso -metric sono esclusivamente la variante B anche nella directory C.

## A, B e C

- A mantiene le mappe 128 × 128 incorporate, colore sRGB, G rugosità e B metallo lineari, normale tangente. Il generatore assegna a ogni faccia un'isola con identica estensione UV. Un montante da 15 × 220 cm mostra 256 × 26,18 texel/m sul fronte. L'architrave da 150 × 20 cm ne mostra 25,6 × 288. Le striature ruotano di 90° al giunto.
- B aggiunge tre flussi UV nelle copie GLB e cambia soltanto i riferimenti TEXCOORD_0 di door_frame_20_0, _1 e _2. Sostituire il flusso condiviso in posto altererebbe anche i mobili. Proiezione planare metrica su ogni faccia con orientamento coerente, un periodo di mappa per metro. Restano le stesse mappe e lo stesso campionamento ripetuto. Sui 36 triangoli per stato il massimo rapporto di densità passa da 11,25 a 1. In Blender, 128 × 128 texel/m e nessuna inversione nelle basi locali. Apertura invariata 120 × 220 cm, profondità 25 cm, esterno 150 × 240 cm. Il criterio corregge la scala. La risoluzione e la ripetizione rimangono visibili da vicino. Non è un requisito di densità finale.
- C è un confronto artistico opzionale sullo stesso telaio con uno shader procedurale Cycles in coordinate 3D, calcare con strati, porosità e arrotondamento ottico da 6 mm. Il materiale sostituisce in memoria quello di B solo sulle tre parti. Nessun bake o materiale UE. C cambia anche il valore tonale, quindi non isola gli effetti delle UV.

## Condizioni bloccate

Origine R3 nel mondo Game (−1175, −630, 0) cm. Centro del telaio nello spaccato Blender (0, −3,85, 0) m. Per H1 e H2 trasformazione (ΔX, −ΔY, ΔZ)/100 più il centro. Sensore orizzontale 36 mm, roll 0°, niente profondità di campo né movimento. H1 e H2 sono usate in entrambe le visite. D e W sono prese tecniche.

| Presa | Camera → mira in metri Blender | Focale |
|---|---|---|
| H1 | (2.65, −7.55, 1.53) → (0, −3.70, 1.23) | 35 mm |
| H2 | (−1.80, −6.29, 0.88) → (0, −3.70, 0.78) | 50 mm |
| D, giunto | (0.16, −4.73, 1.99) → (0.655, −3.94, 2.14) | 50 mm |
| W, contesto A | (2.5, −6.9, 4.65) → (−0.65, −0.7, 0.85) | 26 mm |

Cycles CPU, 960 × 540, 48 campioni, seed 617, 4 rimbalzi, nessuna riduzione rumore, AgX, EV 0 e gamma 1. Fondo lineare (0.086, 0.098, 0.12). Luci quadrate di prova fisse, nessun collegamento alle luci runtime.

| Fonte | Posizione → mira in metri | Potenza e lato | RGB lineare |
|---|---|---|---|
| Cielo | (−3.6, −5.2, 4.65) → (0, −3.85, 1.35) | 820 W, 3.6 m | (0.94, 0.94, 1) |
| Focolare simulato | (2.6, −1.8, 1.45) → (0, −3.8, 1.4) | 290 W, 1.3 m | (1, 0.47, 0.20) |
| Rimbalzo | (−1.2, −0.4, 3.8) → (0, 0, 0.85) | 215 W, 2.6 m | (1, 0.73, 0.5) |

Ogni quarto pixel in entrambe le direzioni, raggio al centro pixel, primo triangolo frontale del telaio. Percentili 10/50/90 di Y da RGB lineare prima di AgX, pesi 0.2126 / 0.7152 / 0.0722. Sono valori relativi. Sul montante destro a X positivo, 892 campioni H1 e 1404 H2 per fotogramma. Mediane identiche fra le due visite a sei decimali nel test.

| Presa | A | B | C |
|---|---:|---:|---:|
| H1 | 0,105810 | 0,106025 | 0,124495 |
| H2 | 0,087343 | 0,088240 | 0,099781 |
| D | 0,121508 | 0,124309 | 0,131903 |

## Verifica e decisioni

Reimportati A e B nei due stati. 14 render A/B e 6 C. Due repliche ridotte con JSON e righe PNG decodificate concordi. Controllo separato check.py su 216 lati dei triangoli e conservazione del payload originale e degli altri riferimenti. Rifiutati ingresso scambiato, output esistente e output dentro Git. Superati R3, validate_project.py, validate_source.py e create_valdris_prologue.py --validate.

Proposta a 12/18 di usare la verifica di scala sulla facciata effettiva, definire la densità alla distanza minima di gioco, controllare ripetizione, giunti, tangenti e UV di illuminazione separate. 12/14 valutino C sotto una luce chiusa. 08/16 confermino gli stati e il passaggio. 20 deve riprovare H1/H2 con tetto, pareti, anta, persone, occlusioni, esposizione e materiali importati, poi misurare temporalità e prestazioni in Unreal. Il guscio aperto lascia entrare luce e mostra lo sfondo oltre il telaio. Non consente di giudicare il contrasto della casa finita, la leggibilità della rivelazione o la giocabilità. Nessuna verifica UE eseguita.
