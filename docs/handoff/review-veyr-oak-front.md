# R23 · Casa Veyr, venatura continua sui cinque fronti dell'anta

Revisione indipendente → 00 Integrazione, 12 ambienti, 18 pipeline, 14 e 20 verifiche. Variante privata sul derivato **light** R22 C. Tools feature/review-veyr-oak-front da 6039936d49b6e17529986b0e276224cceb92d607. Codice 7cefed6293d4b36467d9c3446a28e1fa55c5d060 in scripts/review_visual/oak_front.py e oak_front_{camera,gate,read,reimport,screen,tests}.py più questo handoff.

**Decisione proposta.** Conservare B come prova di qualità e controllare il costo prima dell'uso.

## Il difetto che si può misurare

Su A, seguendo una stessa ascissa lungo la tavola si ritrovano le medesime fibre ogni metro. La texture dei [listoni nel lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L954-L961) è una mappa ripetibile. La ripetizione riguarda l'uso sul derivato privato. Il criterio di verifica prende 71 ascisse a partire da 15 mm dai bordi di ciascun listone e 227 quote fra 80 e 1.190 mm. Per ciascun punto si trova il triangolo effettivo, si interpolano le UV e si confrontano i campioni bilineari della luma della base colore a quella quota e un metro più in alto. I campioni includono la superficie sotto eventuali parti metalliche. Non dipendono dalle luci.

| Misura sul legno esterno | A · R22 C | B · R23 |
|---|---:|---:|
| Coppie di campioni su cinque tavole | 80.585 | 80.585 |
| Correlazione media a un metro | 1,00000 | −0,01212 |
| Densità mediana in texel/m | 500,84 | 1.607,53 |
| Distorsione UV massima | 1,0668× | 1,2564× |
| Scarto mediano di luma sulle giunzioni, scala 0–255 | 15,00 | 0,20 |
| 95° percentile dello scarto | 36,25 | 1,26 |
| Massimo dello scarto | 49,92 | 15,90 |
| Triangoli totali dell'anta | 4.696 | 4.696 |
| Sezioni materiale / mappe dell'anta | 3 / 9 | 4 / 12 |
| Byte del GLB statico dell'anta | 889.908 | 30.182.280 |

Una correlazione vicina a zero a questa distanza elimina l'indizio di ripetizione a un metro. Non esclude altri motivi ricorrenti. Per una porta diversa, usare lo stesso confronto in coordinate locali sui fronti visibili, scegliendo lo scarto fisico dalla ripetizione mappata sull'asset e controllando più altezze. I selettori e gli hash del generatore restano vincolati all'anta di prova. Il limite locale di 0,30 in valore assoluto per singolo listone serve a individuare una ricomparsa forte del difetto. Non è una regola per tutti i materiali.

## Come è stata costruita B

Solo i 90 triangoli esterni su cinque listoni cambiano assegnazione e coordinate UV. I dati di posizione, normale e tangente per angolo sono identici. Il resto del legno, la barra, il ferro, la ceramica, i JPEG originali, il telaio, il perno e le chiavi restano invariati. La variante usa una sola nuova sezione M_VeyrOakFront e tre PNG da 4.096 × 2.048. Ogni fronte occupa una regione separata con distanza minima fra i rettangoli di 40,43 texel. Gli assi fisici sono 1,80 texel/mm lungo la fibra e 1,50 attraverso. La differenza fra gli assi spiega l'aumento della distorsione misurata. La sintesi della superficie avviene in millimetri.

La venatura segue le deviazioni presso i nodi. Si aggiungono pori, fessure localizzate, variazioni di usura all'altezza della presa e tracce sotto le bandelle. L'ossido e l'usura sono ipotesi artistiche da confrontare con l'età della porta stabilita dall'owner. Base colore sRGB, normal map OpenGL e ORM lineari, metallo zero per il legno. Per la porzione più vicina ai bordi si campionano i vecchi materiali delle facce adiacenti e si raccordano colore e ORM entro dieci texel. Le normali sono ricavate dall'altezza della superficie. I fianchi originali hanno assi tangenti diversi.

La prima prova senza raccordo portava il 95° percentile dello scarto di luma a 40,46. È stata esclusa. Sulla variante consegnata si controllano 129 punti interni su ciascuno dei 60 segmenti comuni fra fronti e fianchi. Il controllo dei livelli ridotti applica una media 2 × 2 in RGB codificato, con il fianco due livelli più fine rispetto all'indice dell'atlante, troncato a zero, per approssimare il diverso passo fisico. Il 95° percentile passa da 1,26 al livello zero a 5,30 al secondo e 14,68 al quinto. Non è una simulazione di campionamento anisotropo, compressione o filtraggio lineare in Unreal. Vedere proof/wood.json.

## Prove Cinema e condizioni di confronto

Blender 4.3.2, Cycles CPU, 1.152 × 648, 64 campioni, seme 2104, AgX Medium High Contrast, esposizione zero. Stessa luce diffusa da 94 W e 1,4 m oppure radente da 138 W e 0,46 m, con riempimento comune di 51 W e 1,25 m. Coordinate in offline/strap_camera.py, offline/oak_front_camera.py e renders/shots.json. Le camere esterne restano indipendenti dalla scena e dalla camera di produzione.

| Vista | Camera in metri | Mira in metri | Obiettivo e posa |
|---|---|---|---|
| Gioco simulato | (−0,26, −1,76, 1,56) | (0,05, −0,10, 1,24) | 18 mm, 90° orizzontali, fotogramma 49 a −19,824° |
| Presa | (0,577, −0,538, 1,154) | (0,460, −0,099, 1,034) | 50 mm, anta chiusa |
| Bandella | (0,320, −0,237, 1,936) | (0,248, −0,096, 1,900) | 44 mm, anta chiusa |

I quattro render di controllo già presenti in R22 C coincidono pixel per pixel con quelli rigenerati per A. La nuova coppia sulla presa porta il confronto a dodici immagini. Un raggio per centro pixel sulla geometria reimportata identifica i fronti escludendo il ferro e gli altri oggetti. La copertura A/B coincide nelle tre pose. Sono 291.621 pixel in gioco simulato, 661.087 sulla presa e 630.213 nel dettaglio della bandella. L'analisi calcola anche il contrasto di dettaglio come deviazione standard della differenza fra due sfocature della luma a 1,1 e 4,2 pixel all'interno della maschera erosa di tre pixel. La misura include rumore e non certifica realismo.

| Contrasto di dettaglio sui fronti | A diffusa | B diffusa | A radente | B radente |
|---|---:|---:|---:|---:|
| Gioco simulato | 7,29 | 6,02 | 7,29 | 6,02 |
| Presa | 2,67 | 5,53 | 2,21 | 4,36 |
| Bandella | 1,21 | 2,81 | 0,94 | 3,16 |

**Arte da rivedere.** Le fibre risultano distinte nelle due viste vicine, sotto entrambe le luci. Alla distanza simulata si legge il diverso taglio dei cinque listoni. La banda di dettaglio misurata ha però meno contrasto del vecchio motivo. Nella stessa vista la luma mediana varia da 156,53 a 159,81 in diffusa e da 94,48 a 93,97 in radente, scala 0–255. Vicino alla bandella B è più scura di 12,57 e 16,95 livelli rispettivamente. La geometria poligonale dell'anello resta evidente ed è fuori da questa verifica. Vedere proof/photos.json. Per il confronto finale sono stati mantenuti i sei render A del primo passaggio e usati i sei B rigenerati dopo il raccordo dei bordi. Il comando completo ripete entrambi insieme.

## File, movimento e costo

- **File da rivedere.** R7 eseguito sulle primitive con mappe quadrate, 4.606 triangoli in B. Rimane UV_SPREAD per il resto dell'anta. La verifica separata dei 90 triangoli con atlante rettangolare considera le due dimensioni reali. Nessuna UV collassata, segno Mikk coerente con Blender, massimo scarto vettoriale 0,000585 sul nuovo materiale. Verifica del segno anche tramite derivate UV. Riletti GLB e FBX. Scarto UV massimo zero, posizione massima 0,00037 mm, scarto normale massimo 0,000489. Ingombro 127,5409 × 11,435 × 222,0674 cm. Dieci teste a contatto su dieci in entrambi i formati, nessun altro incrocio delle teste con il resto dell'anta.
- **Movimento superato nel banco.** Apertura rigida 0…−90° in 2,4 secondi, 60 Hz. Zero coppie anta/telaio che si intersecano nelle 145 pose del GLB reimportato. Zero sovrapposizioni sui 901 angoli campionati fra i proxy, gioco minimo circa 3,218 mm. Vedere proof/reimport.json. Dieci test comprendono la consegna, il controllo positivo del difetto iniziale e otto casi negativi di mappa, collegamento, alterazioni agli altri materiali, orientamento, geometria e intervallo UV.
- **Memoria da misurare.** I tre PNG nuovi sommano 29.290.836 byte su disco. Come ordine di grandezza, tre mappe 4.096 × 2.048 a otto bit per texel dopo compressione a blocchi richiederebbero circa 24 MiB al livello principale, circa 32 MiB con tutta la catena di mip residente. Aggiungere una sezione materiale può aumentare le chiamate di disegno. La dimensione dello ZIP include più copie delle stesse mappe per GLB statico, clip autonoma e FBX con texture esterne. Non è memoria in gioco.
- **Unreal e prestazioni non eseguiti.** 00 e owner verifichino l'anta, la camera effettiva e la versione del motore. Per 18, provare import, scala, perno, normali e segno del canale verde, ORM, compressione, mip e raccordi dei fianchi. Per 14 e 20, apertura, chiusura, collisione, navmesh, passaggio di LOD, stabilità dei riflessi, streaming, tempi CPU/GPU e memoria. Il dettaglio delle mappe rende particolarmente utile provare un limite di risoluzione e la vista di gioco sul dispositivo prima di sceglierle.

## Identificazione del materiale

- GLB A SHA-256 `89b6f583d01f66f19a6879d004ec5e8f60628ea9e4ace21797aa52a1fe60ed6f`.
- GLB statico B `6a18ae9c78107f2483d6038d188501923b970c8fc1519ee776d2486b6a93dbec`.
- FBX B `edd83bf298da94c668f4bf52b50266423b2586a1c5703ff094623f82393af85f`.
- Clip B `7f678d88a42e3cc0d840b8f0a8bccc1d7b8d4f5d6348cd5f174f418295b8a40e`.

Sintesi procedurale di revisione e dati preesistenti di Eidolon. Nessuna risorsa Cinema riusata. Verificare i diritti con il proprietario prima di qualsiasi distribuzione. Nessuna spesa, pubblicazione o demo web.
