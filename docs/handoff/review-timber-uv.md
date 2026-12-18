# R15 · Revisione visiva → 00 Integrazione, 12 Ambiente, 18 Pipeline e QA

**Decisione proposta.** Valutare la scala delle venature della variante B in una copia di prova. Tenere il telaio completo fuori dall'integrazione automatica. Il controllo R7 si ferma sul ferro in entrambi i file. Il derivato conserva i dati originali di import e introduce solo coordinate UV per i cinque elementi lignei. La validazione è limitata a GLB e Blender.

## Base e responsabilità

- Tools `feature/review-timber-uv` da `b5df1ae765dbb5470dc15ed8df464d2826b3c13a` (R7), codice `e75946b9edac6a87b807c1bc04cc0cf5c4758f58`. Il percorso privato scripts/review_visual contiene timber_uv.py, timber_tests.py, timber_readback.py e timber_map.py. Nessun aggiornamento dei generatori o degli asset di reparto.
- [QuarryTimberSet, Tools ca91bf3](https://github.com/eidolon-game/eidolon-tools/tree/ca91bf3157a60269257b1b6ff4427877197b3923/previews/lost-mines/quarry). SHA-256 `b5601651283d81c266b1ea4f31c24283105bc59117c6b7db5c4abd06b8367f77`. Variante `QuarryTimberSet-UV-study.glb`, SHA-256 `5a8595544cf7ecb5c1e759c05c6df90c72dc0f4b94756ec1e02f4b7713277481`.
- [Gola 13d552c, righe 1102–1105](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaGameMode.cpp#L1102-L1105) richiede il telaio ai piani 1–10. Docs comunicazione cf01bd8, ASSET.md riga 19, ne descrive l'impiego provvisorio. La fonte Tools lo aveva preparato per la cava al piano 21. Manca il riscontro sull'equivalenza con la Static Mesh caricata. Nessuna deduzione sui piedi animati dal banco R14. La scelta del ramo e della build resta a Integrazione.

## Difetto e correzione

In Tools ca91bf3, environment/build_quarry_threshold_kit.py righe 96–126 costruisce i membri di legno tramite closed_form. scripts/creatures/make_mine_borer.py righe 108–161 assegna U per indice del vertice nell'anello e V per indice della sezione. La distanza fisica fra vertici cambia, soprattutto in corrispondenza degli spigoli e alle estremità. Ogni membro usa un'intera ripetizione della stessa texture, dalla saetta di circa 1,5 m alla trave di quasi 10 m. Le immagini da 768 × 768 provengono dal materiale procedurale di refine_riftroot_tangle.py. La deformazione è misurata sul file pubblicato nel repository del progetto.

Nella proposta B, U segue le lunghezze medie degli spigoli lungo la circonferenza e si chiude dopo un giro. V segue la distanza fra i centri delle sezioni. Scelta di prova di una ripetizione ogni 1,80 m. Per evitare disegni coincidenti sui montanti sono stati introdotti sfasamenti per elemento e una deriva massima di 0,041 giri per ripetizione. Le coordinate eccedono 0–1 e richiedono Repeat su entrambi gli assi. UV0 non è una mappa luce. Nessuna nuova immagine o sezione materiale.

Il confronto binario limita le modifiche a 5.713 coppie UV lato legno. Restano identici i fondelli, la geometria, il pivot, gli indici, le normali, le tangenti archiviate, i materiali e tutte le sei mappe incorporate. Le trasformazioni esterne di R14 non sono incorporate nel file.

| Misura sul legno | A | B |
|---|---:|---:|
| Densità mediana longitudinale, trave principale | 76,6 px/m | 425,9 px/m |
| Densità mediana longitudinale, montante destro | 147,4 px/m | 424,2 px/m |
| Deformazione mediana ponderata per area sui fianchi | 2,55× | 1,12× |
| 95° percentile ponderato sui fianchi | 13,67× | 2,03× |
| Fianchi con rapporto maggiore di 8 | 6,803 m² su 35,726 m² | 0 m² |
| Triangoli del legno oltre 8×, inclusi i fondelli | 2.474 su 11.032 | 0 su 11.032 |
| Verdetto R7 sul sottoinsieme ligneo | REVIEW | PASS |
| Verdetto R7 sul telaio completo | BLOCK | BLOCK |

Il rapporto di deformazione confronta i valori singolari massimo e minimo della trasformazione locale dal piano fisico del triangolo alla texture. La soglia 8× proviene da R7. Il calcolo indipendente sugli angoli reimportati in Blender ricava il gradiente inverso e conferma 6,802594 e 0 m². La mappa frontale visualizza le sole facce visibili. Le misure includono anche il retro. Nella mappa il ferro è grigio ed escluso dalla valutazione cromatica.

## Esame visivo e limiti

Tre coppie di immagini a posa, ottica e illuminazione fisse, trave e giunto a 45 mm e montante a 52 mm con sensore 36 mm. Quattro lampade area da 610, 440, 170 e 340 W. Impostazioni in renders/readback.json e timber_readback.py. Blender 4.3.2, Cycles CPU, 960 × 600, 64 campioni, seme 151, AgX EV 0. Le fasce larghe della trave si restringono e la vena appare più ondulata. La fibra rimane stilizzata. Esaminare la ripetizione lungo tutta la campata e il trattamento dei tagli di testa con Ambiente.

- Rilettura delle 33.096 occorrenze di vertice del legno per file. Nessuna inversione del segno della base. Scarto massimo per componente della base ricalcolata A/B pari a 5,34 × 10⁻⁷. In entrambi i file 93 angoli presentano oltre 5° fra la tangente memorizzata e quella ricalcolata, con massimo 15,17°. Confrontare import esplicito e ricalcolo MikkTSpace con luce radente.
- Il controllo completo rileva 34 triangoli sulle sei fasce metalliche con prodotto scalare non positivo fra normale geometrica e media delle normali ai vertici. Sono gli stessi indici prima e dopo, per circa 27,23 cm². Elenco in study/metrics.json alla chiave winding. Questa misura da sola non distingue piegatura, triangolazione o normale errata. Evitare ribaltamenti indiscriminati.
- Provare i due file in cartelle UE distinte dopo conferma dell'asset e della build effettivi. Verificare ripetizione UV, precisione, mipmap, compressione e canale verde delle normal map, differenze con illuminazione radente, eventuali aperture del ferro e dimensioni. Nessun test motore, navmesh, collisione, costo GPU o resa finale. Nessuna modifica alla mappa o al gameplay.
