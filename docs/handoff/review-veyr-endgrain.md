# R19 · Casa Veyr, legno della barra e tangenti dell'anta

Revisione indipendente → Integrazione 00, Ambiente 12, Pipeline 18, Animazione 14 e QA 20. Prova riservata al progetto, su derivati privati. Nessun aggiornamento di mappa, interazione o build. Valutare i due interventi separatamente.

## Rettifica della verifica R18

Il controllo R18 sul ferro calcolava la bitangente lungo V dell'immagine. Nel confronto con Blender occorre usare 1 − V del GLB. La vecchia verifica poteva quindi approvare una base incompatibile con quella ricalcolata. Conservare i risultati R18 su appoggi, cinematica e triangoli. **Sostituire il verdetto sulle tangenti dell'anta con la prova R19.** Mantenere il sorgente R18 come test negativo.

| Prova su M_IronForged | R18 | R19 con entrambi i percorsi |
|---|---:|---:|
| Segni discordi su 10.536 angoli | 3.576 | 0 |
| Distanze fra tangenti oltre 0,001 | 158 | 0 |
| Distanza vettoriale massima | 0,40290 | 0,00000012 |

Il disaccordo di segno riguarda tutti i 3.576 angoli dei 1.192 triangoli aggiunti in R18. Delle 158 differenze della direzione, 84 riguardano il ferro R18 e 74 il ferro precedente. Il confronto verifica corrispondenza di posizioni e UV di ogni angolo, poi legge da Blender 4.3.2 il risultato di Mesh.calc_tangents. La seconda prova indipendente usa le derivate UV e il prodotto vettoriale. Il ricalcolo riguarda la sola primitiva di ferro dell'anta. I vertici che richiedono tangenti distinte vengono separati nel buffer. Restano identici posizione, normale e UV per angolo sul ferro, numero dei triangoli, materiali del ferro, perno, contatti e volumi UCX. La discordanza di formato non prova un difetto visibile in Unreal. Un importatore può scartare gli attributi forniti e ricalcolarli.

## Cosa consegnare a 00

| Cartella | Destinazione proposta | Triangoli | Vertici GLB | Materiali | Byte GLB anta |
|---|---|---:|---:|---:|---:|
| input | A, controllo R18 | 4.496 | 7.836 | 3 | 803.120 |
| repair | Correzione tecnica con il legno preesistente | 4.496 | 9.731 | 3 | 894.084 |
| candidate | B, correzione tecnica e proposta artistica per i primi piani | 4.496 | 9.731 | 4 | 2.096.860 |

Prima scelta per la verifica di importazione **repair**. Valutare **candidate** se la barra si vede da vicino. La scena reale, la distanza d'uso e il costo in build determinano la scelta. Le due cartelle hanno file omonimi. Usare una coppia alla volta in un percorso separato. Gli FBX includono gli UCX. Le mappe sono in textures accanto a models. Il GLB combinato Veyr_open_review contiene la sola animazione di laboratorio.

- Input da Tools R18 ccffac7b39cdd029dfa5e91dfcb57d342608ddff, a sua volta basato sulle versioni R10 e R11 derivate dal [lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L983-L992). R19 sul ramo feature/review-veyr-endgrain, codice 8816fec043a4bd10fd9075fe6861b69663fe7df6. Solo scripts/review_visual/endgrain_{build,finish,camera,gate,read,tests}.py e questo documento. Dipendenze originali R7, R10, R11 e R18 in offline.
- SHA-256 dell'anta GLB A `480c854b3d8e2fbd1e3df12748b5148e149cc0dc3be83df10b00e01a53728785`. Correzione tecnica `145384e6419acd9ef7de0c95f01697093e4a2d5e57a913467da892fd474e4933`. B `2bd8fb94e6629bf35295418398857d05514b340ded3ad2e7c40a35c2ff5faaf8`. FBX di B `5fb4f4ac83be5f30a2b3c91f7b96b42c05cdfbaf7cd3f32e192e85ed2a5f7eaf`. Clip B `f99b88df9e0aef3e1e6ce7367d253f22537d781b70b86667987b1894d5fdfa03`. Gli altri hash sono in SHA256SUMS.
- Materiali preesistenti di Eidolon e nuova sintesi procedurale originale. Nessun riuso di risorse del riferimento Cinema o della Gola. Verificare i diritti alla distribuzione con il proprietario. Nessuna risorsa a pagamento, demo web o pubblicazione.

## Difetto e correzione visiva

In A le due sezioni trasversali del listello campionano lo stesso rettangolo all'interno di una faccia lunga. La fibra visibile sul fianco si ripete sulla testa. Anche aumentare la risoluzione mantenendo le UV di R10 lascerebbe la sovrapposizione. La proiezione nuova separa le sei facce con i loro smussi in un atlante da 1.024 × 512. Ogni texel viene ricondotto al punto sulla superficie triangolata per valutare la medesima struttura tridimensionale di anelli, fibre e pori. Le zone presso le due staffe ricevono variazioni di tinta e ruvidità. Nessun rilievo geometrico aggiunto.

| Sulla sola barra | A | B |
|---|---:|---:|
| Estensione UV di ogni testa in texel | 14,21 × 16,77 | 83,24 × 98,24 |
| Coppie di rettangoli UV che si sovrappongono | 15 su 15 | 0 su 15 |
| Densità mediana in texel/m | 501,7 | 2.939,6 |
| Allungamento UV massimo | 1,0621× | 1,0621× |
| Differenza di luma mediana sulle giunzioni | 11,80 | 3,20 |
| 95° percentile della differenza | 38,98 | 14,10 |

Per la prova delle giunzioni si campionano in modo bilineare 17 punti per ciascuno dei 36 segmenti sul confine di due regioni, a parità di punto 3D e senza i vertici estremi. Valori sulla base colore codificata, scala 0–255. Rimane uno scarto massimo di 37,90 e le mappe non garantiscono continuità perfetta a ogni mip. Distanza minima fra rettangoli 17,76 texel al livello originale. Il filtro R7 di riferimento verifica le primitive da 512². Per i tre PNG del nuovo materiale M_VeyrOakBar la verifica dedicata usa entrambi gli assi dell'atlante rettangolare. Base colore sRGB, normal map OpenGL e ORM lineari, metallo zero. Restano gli otto triangoli stirati oltre 8× sulle punte esterne delle vecchie bandelle e la dispersione di densità fra materiali. **Stato file REVIEW**.

## Prove Cinema e limiti

Prova con il criterio Cinema (Criteri-Cinema.md nel kit) indicato dalla direzione. Le due viste sono identiche a R18 dal lato interno. Camera a 49 mm, posizione (−0,005, 0,24, 1,161) m e mira (0,43, −0,033, 1,056), anta chiusa. Camera interna simulata a 18 mm con campo orizzontale 90°, posizione (0,38, 1,63, 1,46) m e mira (0,07, −0,04, 1,20), fotogramma 49 a −19,824°. Diffusa 86 W, 1,4 m oppure radente 138 W, 0,46 m con riempimento fisso da 51 W, 1,25 m. Cycles CPU, 1.152 × 648, 96 campioni, seme 1804, AgX Medium High Contrast, esposizione zero. Vedere renders/shots.json e offline/latch_camera.py. L'inquadratura è indipendente dalla camera di produzione.

Gli FBX di entrambe le proposte sono stati esportati e riletti in Blender. Verificati angoli, materiali, UV, normali, unità e proxy rispetto ai GLB e all'ingresso R18. I due GLB animati reimportati conservano le chiavi e la curva di apertura rigida da 0 a −90° in 2,4 secondi, a 60 Hz. Zero coppie di triangoli anta e telaio intersecate nelle 145 pose di ciascun percorso. Nessuna sovrapposizione fra proxy sulle 901 pose del controllo R11. Test su dieci casi con un positivo e nove negativi. I negativi comprendono segno originale, singolo segno invertito, UV delle teste sovrapposte, distorsione e modifiche di geometria o mappe.

Per 00 e 12 confermare la corrispondenza della facciata, la distanza minima e la resa del legno sull'anta intera. Per 18, su una copia autorizzata, controllare import delle tangenti rispetto al ricalcolo, segno del canale verde dopo eventuale conversione, asse, scala 1, collegamenti delle tre mappe del nuovo materiale, mip e fasce in controluce. Per 14 e 20 verificare apertura e ritorno effettivi, controllo, collisioni, navmesh, ombre, LOD, costo della sezione aggiuntiva e memoria nelle inquadrature reali. Nessun collaudo UE, cook, build o profiling. Nessuna conferma di ricezione o integrazione implicita.

## Lettura del confronto fotografico

In luce diffusa la sezione trasversale mostra anelli obliqui distinti dalla fibra lunga. In radente il taglio resta leggibile. Sul fianco centrale la presa appare più chiara delle tavole. La media del campione passa da 154,5 a 190,3 in diffusa e da 127,6 a 169,1 in radente. Da rivedere la tonalità con 12, soprattutto se la finitura deve apparire coeva al resto della porta.

Su 3.833 pixel interni al taglio di testa, la deviazione standard della differenza di due sfocature gaussiane a 1,1 e 4,2 px cresce da 1,31 a 4,25 in diffusa e da 3,01 a 4,76 in radente. Misura il contrasto di dettaglio in quella banda, senza certificare realismo. Sull'intero fotogramma, la differenza RGB media assoluta A/B è di 3,079 e 3,383 livelli su 255 nei due dettagli. Nelle due viste interne scende a 0,048 e 0,036. A questa distanza si distingue soprattutto la sagoma fra i due fissaggi. Lo scarso peso della barra nel fotogramma rende la media globale poco indicativa della sua leggibilità. Il costo di un materiale aggiuntivo richiede verifica sul dispositivo.

Controllo aggiuntivo a parità di legno B. A fronte delle differenze nei dati di tangente, i quattro render finali coincidono pixel per pixel con quelli del passaggio intermedio con le tangenti precedenti. Il risultato è compatibile con il ricalcolo della base in Blender. Il confronto visivo fra R18 e B documenta quindi la finitura. Non è evidenza di un miglioramento visivo causato dalla sola correzione tecnica. Le misure sono in proof/photos.json e proof/comparison.json.
