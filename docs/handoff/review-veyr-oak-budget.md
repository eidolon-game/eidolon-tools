# R24 · Casa Veyr, costo e dettaglio delle cinque tavole

Revisione indipendente → 00 Integrazione e owner effettivo, 12 ambienti, 18 pipeline, 14 e 20 verifiche. Variante privata sul derivato **R23** della versione light R22 C. Tools feature/review-veyr-oak-budget da 6ca73fe51b85b0918c3a9eb09c04bb9331bf9888, codice 587b31601b35c5de9af0b98a1695e62d24b0127f. File in scripts/review_visual, cinque moduli oak_budget*.py, parametri opzionali in oak_front.py, oak_front_camera.py, oak_front_gate.py e oak_front_reimport.py. I parametri predefiniti restano quelli di R23.

## Un solo cambiamento nel modello

Le tre mappe del fronte esterno di R23 sono il 97% circa del peso della sua anta. La trama ha più variazioni attraverso la venatura. Ho confrontato tre forme di texel di pari costo prima di generare la sola variante B. I punti di controllo sono 97 ascisse per 421 quote per listone, in totale 204.185. Coordinate in metri fra 8 mm dai bordi e fra le quote 48 e 2.240 mm. Si ricavano le UV con le coordinate baricentriche dei triangoli, poi si confrontano i campioni bilineari con il riferimento pieno A. Si misura l'errore nel segnale, senza effetti di illuminazione né occlusione del ferro.

| Prova a 2.097.152 texel per mappa | Errore medio luma su 255 | Angolo medio normali | Errore medio ruvidità su 1 | Errore medio AO su 1 |
|---|---:|---:|---:|---:|
| 4.096 × 512 | 3,893 | 2,675° | 0,0251 | 0,0175 |
| 2.048 × 1.024 | 2,143 | 1,507° | 0,0183 | 0,0099 |
| **1.024 × 2.048** | **0,856** | **0,704°** | **0,0159** | **0,0014** |

La soluzione con lo scarto minore su tutti e quattro i canali conserva l'asse V attraverso la fibra. Il generatore integra quattro campioni procedurali consecutivi lungo U. Colore mediato in luce lineare e ricodificato sRGB, normali OpenGL mediate e rinormalizzate, AO medio, radice della media dei quadrati per la ruvidità e metallo zero. La media del quadrato approssima la media del parametro alfa GGX. Non incorpora la varianza subpixel delle normali. I dati dei 90 triangoli esterni e i materiali restano invariati. Solo i contenuti dei bufferView 29, 30 e 31 cambiano fra i GLB, insieme a lunghezze e offset di impacchettamento.

| Verifica | A · R23 | B · R24 |
|---|---:|---:|
| PNG per i fronti, tre mappe | 4.096 × 2.048 | 1.024 × 2.048 |
| GLB statico dell'anta, byte | 30.182.280 | 8.179.376 |
| Solo tre mappe con tutti i mip, stima in byte | 33.554.544 | 8.388.720 |
| Densità mediana, media geometrica in texel/m | 1.607,53 | 803,77 |
| Rapporto massimo fra le densità principali | 1,256 | 3,487 |
| Distanza minima fra regioni delle tavole, texel | 40,43 | 40,43 |
| Correlazione a un metro, 80.585 coppie | −0,0121 | −0,0125 |
| Discontinuità di luma ai bordi, mediana / p95 / max su 255 | 0,20 / 1,26 / 15,90 | 0,41 / 4,34 / 11,13 |

Il GLB perde 22.002.904 byte, circa il 72,9%. La stima del solo costo delle tre mappe assume 16 byte per blocco 4 × 4 su tutti i livelli fino a 1 × 1, inclusi i blocchi parziali. Esclude allineamento della piattaforma, allocazioni, streaming e tutte le altre risorse. Rimangono quattro sezioni materiale, dodici immagini e 4.696 triangoli. La segnalazione UV_SPREAD sulle altre tre primitive resta aperta.

Il rapporto fra le densità aumenta per il nuovo formato della griglia, a UV identiche. Il test esige ancora un rapporto inferiore a 2 su A. Per B si segnala il superamento e si accetta localmente un rapporto sotto 4, per confrontarlo con un filtro 4×. Il controllo negativo respinge un ulteriore dimezzamento di U. Su 7.740 campioni lungo 60 segmenti lo scarto ai bordi cresce. Uso come confronto il p95 di R23 al secondo mip diagnostico con lo stesso passo lungo U, pari a 5,30. Quel mip riduce anche V, quindi la soglia è solo un controllo locale. Vedere proof/wood.json, proof/budget.json e proof/directions.json.

## Confronto Cinema con GLB reimportati

Le sei immagini A ricalcolate coincidono pixel per pixel con le sei B della consegna R23. Dodici render Cycles CPU in Blender 4.3.2, 1.152 × 648, 64 campioni, seme 2104, AgX Medium High Contrast, esposizione zero. Sensore 36 mm orizzontale. Luce diffusa a (−0,18, −1,31, 2,38) da 94 W e 1,40 m, oppure radente a (1,62, −0,35, 2,12) da 138 W e 0,46 m. Riempimento comune a (−1,15, −1,35, 1,28) da 51 W e 1,25 m. Coordinate in metri, ricette complete in renders/shots.json e offline/oak_front_camera.py.

| Vista | Camera → mira | Ottica e posa |
|---|---|---|
| Gioco simulato | (−0,26, −1,76, 1,56) → (0,05, −0,10, 1,24) | 18 mm, 90° orizzontali, fotogramma 49 a −19,824° |
| Presa | (0,577, −0,538, 1,154) → (0,460, −0,099, 1,034) | 50 mm, anta chiusa |
| Bandella | (0,320, −0,237, 1,936) → (0,248, −0,096, 1,900) | 44 mm, anta chiusa |

Un raggio per centro pixel isola le cinque superfici visibili, escludendo il ferro. A e B coincidono per copertura e angolo. Il contrasto è la deviazione standard della differenza fra due sfocature della luma a 1,1 e 4,2 pixel all'interno della maschera erosa di tre pixel. L'errore RGB è la media assoluta sulle tre componenti codificate di tutti i pixel di legno, su scala 0–255.

| Vista | Pixel del legno | Errore RGB diffusa / radente | Contrasto diffusa A → B | Contrasto radente A → B |
|---|---:|---:|---:|---:|
| Gioco simulato | 291.621 | 0,370 / 0,296 | 6,021 → 6,015 | 6,020 → 6,020 |
| Presa | 661.087 | 1,075 / 0,913 | 5,535 → 5,426 | 4,362 → 4,276 |
| Bandella | 630.213 | 1,109 / 1,333 | 2,806 → 2,615 | 3,162 → 2,952 |

Alla distanza simulata si distinguono l'anello, la separazione fra le tavole e l'andamento della fibra nelle due luci. Il contrasto varia meno dello 0,1%. Presso la presa perde circa il 2%. Al massimo ingrandimento vicino alla bandella diminuisce del 6,8% in luce diffusa e del 6,6% in radente. Restano visibili il nodo e le fibre lunghe, ma si attenuano le piccole tracce trasversali. La media su tutta la superficie sottostima perdite locali. Conservare A se queste tracce servono nell'inquadratura. Le sfaccettature della presa e le superfici metalliche sono rimaste quelle del controllo. La qualità artistica complessiva resta da valutare. Vedere proof/photos.json e i PNG interi.

## Il rischio da controllare all'importazione

Su entrambe le clip reimportate ho anche campionato un raggio ogni otto pixel per asse, ricavando per ciascuna faccia visibile le derivate delle UV sullo schermo per intersezione raggio-piano. Verifica numerica a ±0,01 pixel. Valori singolari in texel per pixel tenendo conto delle dimensioni delle texture. Su 4.548 raggi del legno in vista simulata la mediana del rapporto fra asse maggiore e minore passa da 1,22 a 3,34. Il 95° percentile di B è 3,74. A questa distanza il filtro può cambiare molto ciò che si vede.

In proof/footprint.json i valori sono ordinati p05, mediana, p95. La stima del livello è log2 del maggiore fra 1, asse minore e asse maggiore diviso il limite di anisotropia. Per B in vista simulata la mediana passa da 1,97 a 0,23 passando da 1× a 4×. Per A passa da 2,23 a 1,97. Nei due dettagli le mediane sono zero. È una misura geometrica a risoluzione fissata. Restano fuori l'implementazione del campionatore, la compressione di piattaforma, il bias dei mip e la ricostruzione temporale.

**Prova per 00, 12, 18 e QA.** Verificare prima asset caricato, provenienza e diritti, ramo e versione del motore. Solo su copia autorizzata, controllare scala, pivot, UCX, materiale sRGB per BC, normali lineari con convenzione del verde verificata e canali lineari ORM. Confrontare a esposizione fissa preset reale e filtro debole, 4× e 8× se disponibili, avanti e indietro oltre la transizione dei mip e dei LOD, con luce di scena e apertura. Controllare scie, scintillio, bordi, leggibilità della presa e dei nodi. Conservare A come controllo se compaiono artefatti. Registrare risoluzione interna, hardware, memoria residente e tempi CPU/GPU prima di adottare B. Nessun import, passaggio giocabile, navmesh, collisione, prova temporale, costo o guadagno di prestazioni verificato in Unreal.

## Verifiche e identificatori

Tredici test automatici, compresi casi negativi di ruolo, dimensioni, segno tangente, geometria, UV, immagini estranee, normale degenere e densità. GLB e FBX reimportati in Blender. Nessun segno tangente discordante su 14.088 angoli del GLB, dieci fissaggi in sede in entrambi i formati, nessuna ulteriore intersezione nel controllo dei fissaggi. Sul FBX scarto massimo di posizione sotto 0,0004 mm, UV invariate. Chiavi preservate, zero coppie di triangoli in intersezione sui 145 campioni della clip, zero sovrapposizioni fra proxy nelle 901 pose. Limite inferiore continuo 2,109 mm sul controllo geometrico dei proxy. Vedere proof/reimport.json. Comandi per il kit estratto in LEGGIMI.md. Per verificare la generazione da checkout usare i moduli di supporto elencati nello stesso file.

| File | SHA-256 |
|---|---|
| A · SM_Veyr_HouseDoor_Leaf.glb | 6a18ae9c78107f2483d6038d188501923b970c8fc1519ee776d2486b6a93dbec |
| B · SM_Veyr_HouseDoor_Leaf.glb | 2fd15679ee7ce6b983dab7245589f56f10b681d9acbe17948a5b78fd037f5522 |
| B · SM_Veyr_HouseDoor_Leaf.fbx | 03c806f7b2837d80a778165881d0a17c05881f6cbb559dd9f1b7260c8bf0255e |
| B · Veyr_open_review.glb | afc041778a7d338b98afd1f838c7b929d10cb8303772739f522eaae81a200385 |

A e B ripartono dalla copia light privata di revisione del [lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L954-L961). Nessuna nuova risorsa esterna o spesa. Uso privato di revisione. Nessun trasferimento automatico alla produzione o alla demo web.
