# R27 · MortarLeech in movimento

**Revisione indipendente → Integrazione 00, creature 11, animazione 14, pipeline 18 e QA 20.** Candidato privato per la fauna delle Cripte 1–10. La scheda [ASSET §0](https://github.com/eidolon-game/eidolon-docs/blob/db6fe6aee60f47bf1b4868487a12e2d01ed96152/comunicazione/ASSET.md) elenca la creatura fra gli originali statici. ROADMAP F1-3 del medesimo ramo assegna la riggatura al gruppo della direzione. Handoff Tools 11 a fc0f7db e 14 ad a5dd119, messaggi di coordinamento a db6fe6a. Nessuna altra presa in carico nominale di questo animale emerge dalle fonti viste. La posizione nel primo capitolo, il piano effettivo e l'uso in gioco richiedono conferma di 00. Nessuna modifica alle scene del responsabile ambienti, al gioco, al canone o alla build.

**Decisione proposta.** Conservare B per verificare la deformazione di una creatura ancorata. La fascia rossa è coperta da un uncino in alcune pose frontali. Prima di assegnarle un segnale di gioco, verificare la vista reale con 11 e 14. L'asset resta in revisione. Il criterio Cinema indicato dalla direzione vale per la leggibilità del materiale e del movimento. Nessun contenuto di riferimento artistico è stato importato.

## Origine e file

- Sorgente A [MortarLeech del progetto](https://github.com/eidolon-game/eidolon-tools/tree/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/art-fidelity/catacombs/MortarLeech), revisione b7cce29eb4233cbeaf07d89411a4560cc8e7fd74. La galleria dichiara geometria e materiali realizzati nel progetto. Conservare i diritti del progetto, verificare il registro delle licenze prima della distribuzione. Nessuna risorsa aggiuntiva acquistata o scaricata.
- Nuovo ramo locale Tools feature/review-leech-motion da b0b03fccc9dc76cc0334e08ba75d9e24e3578315. Codice 3a5a2b5d4b2d4cfa5000fe5a383ff65e2f3c9b7a in scripts/review_visual/leech_rig.py, leech_tests.py, leech_readback.py, leech_visibility.py, leech_camera.py, leech_fbx.py e leech_board.py. Handoff docs/handoff/review-leech-motion.md. Kit autonomo con input, esportati, script e prove.
- Controlli locali con Blender 4.3.2 Linux, Cycles CPU su AMD EPYC 9V45, due thread di rendering. Python 3.12.14, NumPy 2.3.5, FFmpeg 7.1.5. Vedere LEGGIMI.md per ripetere i controlli dal pacchetto estratto. Ricezione e adozione da terzi da confermare.

| File | SHA-256 |
|---|---|
| A · input/MortarLeech.glb | 796479daf1aa1851e56342843f786e3694f48df3945066c6a07068d003382880 |
| B · MortarLeech_R27.glb | a2224d2a236a670d53dd4da72f54414396353c42f35289f3f46d8feb4c0ae149 |
| B · transfer/MortarLeech.fbx | 95545b0638bf6e20e0be874b38f43fc4ddfd07ecac8cd3438172b6e59a05051d |

## Rig e contratto del materiale

A conteneva sessanta elementi statici. B conserva i 67.964 vertici, 122.180 triangoli, normali, tangenti, UV, sei materiali e nove immagini. Le trasformazioni locali di A sono applicate ai dati prima del raggruppamento in una mesh con sei sezioni. La corrispondenza originale per parte è negli extras di ciascuna primitiva del GLB. La nuova skin impiega 12 ossa e fino a due influenze per vertice. Root è immobile. Spine_01–06 e Mantle incurvano la colonna e le cinque coste con angoli progressivi. Hook_01–03 ruotano indipendentemente alla base degli uncini e Filament porta insieme punta, fusto e fascia. Niente passi, piedi, abiti o simulazioni tessili in questa anatomia. Il controllo del peso riguarda l'ancoraggio, la flessione e il ritorno. Il moto è animato, senza simulazione meccanica o interventi sul gameplay.

A_MortarLeech_AnchoredStudy dura 6 secondi a 24 fotogrammi/s. A riposo segue l'apertura degli uncini, arretramento intorno a 47, inclinazione rapida e chiusura sfalsata tra 60 e 70, ritorno e seconda oscillazione laterale a 108. I 145 campioni da 0 a 144 includono la posa finale di chiusura. Il film mostra 0–143 per evitare una pausa al riavvio. È uno studio unico di attesa e reazione. Restano da definire i ruoli di animazione effettivi per questa specie con 11 e 14.

Il GLB mantiene il materiale PBR completo. Per FBX collegare manualmente i sei slot con transfer/PBR.json, comprese le tinte lineari e le intensità delle normali. Le nove mappe esterne sono identiche ai byte del GLB. BC è sRGB in JPEG, N è una normal map tangente OpenGL in PNG, MR è lineare in PNG con ruvidità nel verde e metallicità nel blu. Il rosso di MR non è dichiarato come AO. Il test di FBX controlla movimento, slot, mappe esterne e UV. La ricostruzione dello shader in Unreal resta aperta.

## Confronto di scala e contatto

Tutte le misure spaziali della tabella usano assi Blender in metri, +Z verticale. Il file GLB usa +Y verticale. Pivot di B all'origine locale come nel riferimento. La quota minima dell'antico rapporto era −65,569 mm. Ho riprodotto il valore trasformando gli angoli dei volumi d'ingombro dei singoli elementi, in particolare Mineral holdfast 5. I vertici reali arrivano a −17 mm. Nessuna correzione di scala o di posizione è stata applicata all'asset.

| Misura | Risultato |
|---|---|
| A a riposo, estremi effettivi | (−0,571, −0,527, −0,017) → (0,554, 0,527, 2,36021) |
| B, unione degli ingombri sulle 145 pose | (−0,97057, −1,04044, −0,017) → (0,60804, 0,84209, 2,36913) |
| Piano del banco | Z +1 mm, otto noduli tangenti e cuscinetto centrale infisso di 18 mm |
| Vertici di base e deriva massima | 6.461, 0 mm |
| Centro della punta, massimo scostamento dal riposo | 891,039 mm |
| Centro della punta, massima velocità fra fotogrammi | 4,264 m/s |
| Scarto massimo B a riposo rispetto ad A riletto | 0,000172 mm |
| Scarto massimo fra skin calcolata dai dati GLB e reimport GLB | 0,001035 mm |
| Scarto massimo fra skin calcolata dai dati GLB e reimport FBX | 0,001853 mm, fotogramma 71 |
| Scarto al ritorno 0 → 144 | 0 mm |

L'ingombro è un limite geometrico sui campioni. Va misurata la distanza dalle pareti, dalla camera e dalla capsula sul piano realmente assegnato. Per appoggiare gli otto noduli sul piano Z zero bisogna provare il pivot a −1 mm, preservando l'infissione del cuscinetto. Una traslazione verso l'alto dedotta dal vecchio volume d'ingombro solleverebbe gli appoggi.

## Deformazione, illuminazione e limiti

Su 148.047 spigoli della colonna i rapporti di lunghezza fra pose e riposo rimangono fra 0,8605 e 1,1389. Il 99° percentile dello scarto assoluto dal rapporto unitario raggiunge 10,89%. Il test locale segnala escursioni oltre il 20% per isolare stiramenti più forti di quelli osservati in questo studio. Nessuna inversione fra normali geometriche consecutive della colonna. Zero coppie di triangoli in intersezione fra i tre gruppi di uncini mobili e il filamento, controllati fra gruppi su ogni fotogramma. Il test esclude i raccordi interni e non copre ogni possibile autocollisione o gli intervalli fra campioni. Vedere proof/readback.json e proof/fbx.json.

A e B vengono riaperti in scene vuote. Camera di gioco simulata a (1,57, −2,52, 1,56) verso (0, −0,055, 1,18), 18 mm con sensore 36 mm e campo orizzontale 90°. Dettaglio a (1,41, −2,30, 2,52) verso (0, −0,22, 1,85), 35 mm. AgX Medium High Contrast ed esposizione zero. Pannello diffuso 295 W e 2,6 m che scende a 22 W mentre la radente da 0,7 m sale a 260 W. Ritorno e controluce separati. Piano opaco con lieve emissione per il solo banco. Coordinate, tinte e curve in offline/leech_camera.py e proof/movie.json. I quattro confronti a coppie ripetono esattamente vista e illuminazione al fotogramma 65. Il film usa il GLB B e una camera ferma. La transizione fra le luci rende leggibile il profilo dei solchi. Lo studio richiede ancora una valutazione ravvicinata della continuità fra collare e uncini, dei riflessi e del rumore Cycles.

## Visibilità del filamento

Un raggio per centro pixel nel rettangolo proiettato della fascia rossa a 1.920 × 1.080. Il confronto isola prima la sola fascia, poi misura i pixel in cui essa resta la prima superficie incontrata sulla creatura completa. La finestra 60–70 è una scelta dell'autore per la posa in avanti, senza contratto di danno. Si confrontano la camera simulata, la sua obliqua opposta con X invertito e il controllo frontale a (0, −2,97, 1,56) con identica mira. Queste cifre descrivono copertura geometrica, senza antialiasing o giudizio percettivo. Il film ha risoluzione diversa.

| Direzione | Pixel al 60 / 65 / 70 | Minimo nel ciclo | Campioni di occlusione totale |
|---|---:|---:|---:|
| Camera simulata | 492 / 651 / 474 | 262 | 0 |
| Obliqua opposta | 447 / 490 / 429 | 110 | 0 |
| Frontale | 0 / 361 / 2 | 0 | 45 |

**Da decidere con 00 e 11.** Se la fascia deve segnalare un punto utile anche frontalmente, provare l'apertura laterale dell'uncino anteriore e misurare nuovamente entrambe le oblique, frontale, intersezioni e silhouette. L'esposizione del segnale non può essere data per acquisita. Vedere proof/visibility.json.

**Esiti separati.** Controlli file e movimento descritti superati nel banco DCC. Tredici test riproducibili, inclusi casi negativi di ancoraggio, pesi, timing, rotazione, tangenti e materiali. Validatore Khronos locale 2.0.0-dev.3.10, zero errori e avvisi sul GLB B. Arte e visibilità da rivedere. In Unreal non eseguiti import, montaggio, collisione, camera reale, luci di scena, comportamento, LOD, memoria o prestazioni. Nessuna pubblicazione, nessun invio esterno e nessuna spesa.
