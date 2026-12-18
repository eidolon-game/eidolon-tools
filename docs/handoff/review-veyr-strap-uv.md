# R21 · Casa Veyr, ferro esterno dell'anta

Revisione indipendente → 00 Integrazione, 12 ambienti, 18 pipeline, 14 e 20 verifiche. Variante privata sul derivato tecnico **repair** di R19, ramo Tools feature/review-veyr-strap-uv da 471fd3c9d678e744611c6fb36629f3493a08ba44. Codice a3ab6d73bf83af19c11d70b51b9c9cb259bb49a7 in scripts/review_visual/strap_{uv,gate,tests,camera,screen,read}.py più questo handoff. Kit eseguibile con le istruzioni di LEGGIMI.md. I file precedenti non vengono aggiornati. R19 candidate con l'atlante del legno della barra resta una proposta indipendente. L'ingresso di questo script accetta esclusivamente repair.

**Decisione proposta.** Conservare B per i primi piani se 00 e l'owner confermano che la porta in uso discende da questo asset. Alla camera simulata il beneficio è locale. Nessuna sostituzione automatica delle stanze e nessuna conferma di utilizzo nella facciata, nella build o nella Gola.

## Dove si vede

Osservare il tratto fra l'ultimo chiodo e la punta della bandella superiore. In A la ruggine forma righe orizzontali e cambia bruscamente lungo una diagonale. In B compaiono chiazze irregolari e la luce radente distingue la superficie martellata dall'ossido. La griglia diagnostica sulla stessa UV del ferro mostra sia il cambio di proporzioni sia la maggiore frequenza. Resta evidente la testa ottagonale del chiodo, con un riflesso uniforme. Le tavole sono morbide a questa distanza. Il bordo all'estremità del ferro richiede una verifica dei riflessi. **Qualità Cinema ancora da rivedere.**

Il [generatore del lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L965-L971) rastrema le estremità dopo la costruzione del parallelepipedo. Il GLB conserva le vecchie proporzioni UV. Il controllo R7 localizza otto triangoli oltre 8× sulle punte. Un secondo riscontro mostra che il difetto riguarda anche le facce larghe, sotto la soglia d'allerta. La distorsione per triangolo è il rapporto fra il massimo e il minimo ingrandimento locale della mappa, calcolati sulla superficie fisica. Uno indica proporzioni conservate.

| Misura sul file reimportabile | A, R19 repair | B, R21 |
|---|---:|---:|
| Massimo sulle bandelle | 9,53949× | 2,15460× |
| Massimo sulle otto facce larghe | 6,04599× | 1,00037× |
| Triangoli delle bandelle sopra 2× | 22 / 88 | 1 / 88 |
| Superficie delle bandelle sopra 2× | 11,3324% | 0,0009% |
| Densità mediana delle bandelle, texel/m | 499,20 | 2.842,20 |
| Massimo sull'anta intera | 9,539× | 2,471× |
| Triangoli dell'anta sopra 8× | 8 | 0 |
| Triangoli, vertici GLB, materiali | 4.496 / 9.731 / 3 | 4.496 / 9.731 / 3 |
| GLB dell'anta, byte | 894.084 | 894.084 |

**Modifica.** Sul solo M_IronForged si identificano i due componenti con 44 triangoli ciascuno a 0,40 e 1,90 m. Si conservano i tagli UV, si minimizza l'errore angolare per isola con due punti vincolati e si allineano gli assi alle vecchie UV. Passo del ferro forgiato R10 di 18 cm. Rotazione di −7° attorno al centro e traslazione UV di (+0,75, +0,25) per disallineare le ripetizioni dell'ossido e contenere gli scarti sui bordi. Rotazione e fase sono scelte artistiche locali, non valori generali per altri asset. Ricalcolo MikkTSpace con Blender, conservando i dati delle altre 3.424 facce del ferro. Invariati posizione e normale di ogni angolo, orientamento UV, altri materiali, texture, perno, chiavi, telaio e proxy.

## Test dei file e limiti

- GLB A SHA-256 `145384e6419acd9ef7de0c95f01697093e4a2d5e57a913467da892fd474e4933`. GLB B `bf26e1cc652078e2321f9eb388c04250dd1ee9306cc18fc45da072678bd6dffb`. FBX B `d23c09dd000f9b67fe2398edbb50678f8abd1f341a570eb33dea6606ac016eae`. Clip B `5e3fae9daaf6ba74f9ba41af9ffaabed34f8b0fefde3e76060eb4cf7dbfc1913`.
- **File da rivedere.** R7, nove JPEG incorporati da 512², tre primitive con tangenti, nessuna UV collassata. Rimane UV_SPREAD per l'anta intera. Il 95° percentile di 3.403,48 texel/m supera quattro volte il 5° di 496,81. Uniformare l'intero modello richiederebbe una decisione sulla distanza minima. La soglia locale di 1,01× sulle facce larghe limita la deformazione all'1%. La tolleranza 2,2× vale per i minuscoli smussi del campione. Queste sono soglie di regressione del solo derivato.
- Giunzioni campionate sulle mappe ripetute con filtro bilineare. 97 punti interni su ciascuno dei 49 segmenti, 4.753 in totale. Su scala 0–255 il 95° percentile dello scarto assoluto di luma nella base colore scende da 16,91 a 16,40 e quello della ruvidità da 88,84 a 74,26. **Il massimo di ruvidità aumenta da 126,24 a 130,89**. Il campionamento valuta la fase scelta. Non dimostra assenza di giunte in tutti i mip. Misure in proof/uv.json.
- Verifica indipendente delle 88 facce per posizione. Confronto delle tangenti con Blender, zero segni discordi su 10.536 angoli del ferro e distanza vettoriale massima 0,00000012. Secondo controllo del segno da derivate UV. FBX reimportato in Blender contro GLB, scarto UV zero, posizione massima 0,00037 mm, scarto normale massimo 0,000489. Unità FBX 1 cm, scala e assi secondo R11. Ingombro 127,5409 × 11,435 × 222,0674 cm.
- **Movimento superato nel banco.** Clip di apertura rigida da 0 a −90° in 2,4 secondi, 60 Hz. Zero coppie di triangoli anta/telaio intersecate nelle 145 pose. Nessuna sovrapposizione fra proxy su 901 angoli campionati. Gioco minimo campionato 3,219 mm, limite continuo conservativo 2,109 mm. Vedere proof/reimport.json. Nessuna nuova animazione di gameplay.
- Undici test, uno positivo e dieci negativi. I negativi coprono originale, densità, allungamento, segno tangente, riflessione e collasso UV, altre facce del ferro, spostamento, mappa esterna e materiale.

## Lettura a parità di camera

GLB animati A e B reimportati in Blender 4.3.2. Cycles CPU, 1.152 × 648, 64 campioni, seme 2104, AgX Medium High Contrast, esposizione zero. Camera di dettaglio a 44 mm da (0,320, −0,237, 1,936) m verso (0,248, −0,096, 1,900), anta chiusa. Camera simulata di gioco da (−0,26, −1,76, 1,56) verso (0,05, −0,10, 1,24), 18 mm, campo orizzontale 90°, fotogramma 49 a −19,824°. Diffusa 94 W e 1,4 m oppure radente 138 W e 0,46 m. Riempimento comune di 51 W e 1,25 m. Coordinate, tinte e parametri in offline/strap_camera.py e renders/shots.json.

Un raggio per centro pixel sulla geometria reimportata esclude chiodi, telaio e legno. Le maschere sono identiche tra A e B, 107.966 pixel in dettaglio e 7.941 alla camera simulata, rispettivamente 14,46% e 1,06% del fotogramma. In diffusa e radente la differenza RGB media assoluta sull'intera immagine è 2,325 e 2,598 livelli su 255 in dettaglio, 0,202 e 0,150 alla distanza simulata.

Sui pixel almeno tre passi interni alla maschera il contrasto di dettaglio è la deviazione standard della differenza fra due sfocature della luma a 1,1 e 4,2 px. In primo piano sale da 6,95 a 7,79 in diffusa e da 4,85 a 6,04 in radente. Da gioco passa da 8,05 a 8,37 e da 5,66 a 5,48. La misura include rumore e influenze dei bordi. Nessun vantaggio uniforme da gioco. Le immagini confrontano insieme proiezione, scala e fase. Nessuna attribuzione separata ai singoli interventi. Vedere proof/photos.json.

**Unreal e prestazioni non eseguiti.** 00 e owner verifichino prima la corrispondenza con l'anta reale e la distanza di avvicinamento. Per 18, provare nella versione e sul dispositivo concordati il tiling UV fuori da 0–1, la precisione delle UV, normale e canale verde, tangenti importate e ricalcolate, ORM, mip e sfarfallio. Per 14 e 20, controllare contatto, asse e collisione durante apertura e chiusura, navmesh, ombre, LOD, tempi CPU/GPU e memoria. Materiali preesistenti di Eidolon, nessun acquisto e nessuna risorsa del riferimento Cinema trasferita. Verificare i diritti con il proprietario prima di qualsiasi distribuzione. Nessuna pubblicazione o aggiornamento della build.
