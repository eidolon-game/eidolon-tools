# R22 · Casa Veyr, appoggio dei chiodi sulle bandelle

Revisione indipendente → 00 Integrazione, 12 ambienti, 18 pipeline, 14 e 20 verifiche. Variante privata sul derivato R21. Ramo Tools feature/review-veyr-rivet-seat da 6fcbe956d229b0e9994178810c5b9284a7a1115a. Codice a4d24cfd870c66f265a3c3ba9f410019157b773b in scripts/review_visual/rivet_{model,gate,reimport,screen,camera,read,board,tests}.py più questo documento.

**Decisione proposta.** Se la porta corrisponde a quella di produzione, provare per prima C alla distanza di gioco. Riservare B alle riprese ravvicinate e ai casi in cui il giocatore può avvicinarsi abbastanza da vedere le facce del bordo. Il costo aggiuntivo di B richiede una misura sul dispositivo di destinazione. Le due versioni sono mesh autonome di prova. Il cambio di livello di dettaglio non è stato configurato in alcuna build.

## Difetto e correzione

Il [generatore del lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L965-L975) usa Y = −97 mm per tutte le basi, un raggio di 7,5 mm e teste tronco-coniche a otto lati. Le bandelle si assottigliano e hanno una superficie irregolare. R21 ha corretto le UV su quel ferro conservando la geometria. **Nell'anta R21 tutte le dieci teste sono separate dalla bandella.** Sull'impronta sovrapposta alle facce larghe il distacco varia da 0,0048 a 0,2153 mm. Le due basi più vicine alle punte eccedono la faccia piana per 8,81 e 8,86 mm² su circa 159,10 mm². L'intersezione fra triangoli è assente anche considerando gli smussi in Blender. La sezione della tavola passa per X = 219,99 mm sulla bandella superiore, con la stessa scala sui due assi.

B e C conservano le dieci posizioni X/Z. La profondità segue la superficie al centro. La base arretra di 0,16 mm nel ferro per evitare superfici coincidenti e discontinuità sugli smussi. Il raggio nominale delle ultime due teste scende a 5,65 mm per contenere l'intera impronta sulla parte piana. Le altre otto conservano 7,5 mm. Calotta di 4 mm, profilo arrotondato e piccole variazioni deterministiche del bordo. Le UV delle nuove teste seguono la curvatura e campionano lo stesso M_IronForged con passo di 18 cm. Nessuna nuova mappa. Le teste hanno solo una funzione visiva.

| Esportazione dell'anta | A · input | B · close | C · light |
|---|---:|---:|---:|
| Teste con appoggio, sia GLB sia FBX | 0 / 10 | 10 / 10 | 10 / 10 |
| Basi che oltrepassano la faccia piana | 2 | 0 | 0 |
| Lati al bordo | 8 | 20 | 8 |
| Triangoli per testa | 28 | 240 | 48 |
| Triangoli dell'anta | 4.496 | 6.616 | 4.696 |
| Vertici GLB | 9.731 | 10.793 | 9.619 |
| Dimensione GLB in byte | 894.084 | 957.780 | 889.908 |
| Materiali e mappe dell'anta | 3 e 9 | 3 e 9 | 3 e 9 |

**Appoggio.** Si interseca il contorno convesso della base con ciascuno dei due triangoli di supporto. La profondità su ogni porzione è affine. Si valutano quindi gli estremi ai vertici dei poligoni ritagliati, inclusa la diagonale interna. In B e C l'inserimento intenzionale varia da 0,105 a 0,305 mm sull'intera base. Il limite di verifica di 0,35 mm impedisce di sommergere la prima fascia della calotta. Il margine di 0,003 mm esclude la semplice coincidenza numerica. Il secondo controllo effettua intersezioni fra triangoli delle mesh reimportate in Blender. Si rilevano contatti solo tra ciascuna testa e la propria bandella. Le teste sono gusci chiusi. Vedere proof/fit.json e proof/reimport.json.

**File da rivedere.** Le 3.232 facce rimanenti del ferro conservano esattamente posizione, normale, UV e tangente per angolo. Altri materiali, mappe incorporate ed esterne, telaio e chiavi restano invariati. Medesimo ingombro di 127,5409 × 11,435 × 222,0674 cm. FBX in centimetri, perno e proxy confrontati con R21. Scarto UV massimo zero, posizione massima inferiore a 0,001 mm, scarto normale massimo 0,000489. MikkTSpace con Blender, zero segni discordi sul ferro ed errore vettoriale massimo 0,00000012. Verifica indipendente delle derivate UV. R7 segnala ancora UV_SPREAD per la densità disomogenea fra i materiali dell'anta. Nessuna UV collassata o deformata oltre 8×.

**Movimento superato nel banco.** Per ciascuna delle tre clip, 145 pose dell'apertura rigida 0…−90° in 2,4 secondi, 60 Hz. Zero coppie di triangoli anta/telaio che si intersecano. Sui 901 campioni per variante fra i proxy, zero sovrapposizioni e gioco minimo osservato di circa 3,218 mm. Undici test comprendono la consegna valida e dieci negativi su distacco, inserimento eccessivo, sbordo, guscio aperto, base deformata, segno errato, modifiche del ferro estraneo, mappa, materiale e scambio B/C.

## Camera e livello di dettaglio

Stesse camere e luci di R21. I quattro render PBR di A coincidono pixel per pixel con quelli di R21 B. Blender 4.3.2, Cycles CPU, 1.152 × 648, 64 campioni, seme 2104, AgX Medium High Contrast, esposizione zero. Camera a 44 mm da (0,320, −0,237, 1,936) m verso (0,248, −0,096, 1,900), anta chiusa. Camera simulata di gioco da (−0,26, −1,76, 1,56) verso (0,05, −0,10, 1,24) a 18 mm, campo orizzontale 90°, fotogramma 49 a −19,824°. Diffusa 94 W e 1,4 m oppure radente 138 W e 0,46 m. Riempimento comune di 51 W e 1,25 m. Coordinate in offline/strap_camera.py, offline/rivet_camera.py e renders/shots.json.

**Arte da rivedere.** In A il riflesso si interrompe sul bordo piatto della testa. B arrotonda il profilo e il riflesso ruota sulla calotta. In C il contorno resta più angoloso nel dettaglio. Il guadagno ravvicinato include la riduzione del diametro e il cambio del profilo. Il piccolo distacco da solo sarebbe difficile da leggere nel render. Il legno rimane morbido nel dettaglio e la resa del ferro va confrontata con il contesto reale.

I raggi passanti per il centro di ogni pixel trovano 8.427, 5.725 e 5.205 pixel sulle teste nel dettaglio A/B/C. Nella vista di gioco ne trovano 223, 226 e 202, circa 0,03% del fotogramma. B e C differiscono nella copertura per soli 24 pixel in questa vista. Sull'unione delle due maschere di gioco, la differenza RGB media assoluta è 4,84 in diffusa e 2,54 in radente su 255. Vedere proof/photos.json e proof/*.npz.

Il test di distanza proietta separatamente le dieci teste, centrate nel quadro a 1.920 × 1.080 e campo orizzontale di 90°. Si misura la distanza di Hausdorff fra gli inviluppi convessi proiettati B/C, prendendo il caso peggiore fra cinque direzioni orizzontali da −60° a +60°. Le distanze sono dal centro dell'ingombro di B. Il massimo scende da 2,523 px a 30 cm a 1,890 px a 40 cm, 1,078 px a 70 cm e 0,754 px a 1 m. **Prova iniziale proposta a 70 cm**, con margine rispetto alla soglia di revisione Cinema di 2 px. È una misura geometrica statica, senza occlusione, inclinazione verticale, variazioni del riflesso o effetti temporali. Il passaggio reale richiede prove in entrambe le direzioni e va calibrato sullo spazio a schermo nel motore. Per riprese a 44 mm mantenere B.

## Consegna a 00

| Cartella | GLB dell'anta, SHA-256 | FBX dell'anta, SHA-256 |
|---|---|---|
| input | bf26e1cc652078e2321f9eb388c04250dd1ee9306cc18fc45da072678bd6dffb | d23c09dd000f9b67fe2398edbb50678f8abd1f341a570eb33dea6606ac016eae |
| close | 3266be1888bae9444602803d690bc1b99375d0cd1a88a5434bd04b600dc636de | 1fd29abc27f1be851f92147abc67f6a80e7008e974f34ad4e4d8198cc5ec51fa |
| light | 89b6f583d01f66f19a6879d004ec5e8f60628ea9e4ace21797aa52a1fe60ed6f | ee9ce3daaacafa5289a95375f237699be41c4c233aa467e807e3a24aa732bba5 |

**Unreal e prestazioni non eseguiti.** 00 e owner confermino prima l'anta, la camera effettiva e la versione del motore. Per 18, verificare scala, perno, Mikk importato e ricalcolato, canale verde, ORM, mip, riflessi e normali a ogni distanza. Per 14 e 20, apertura, chiusura, assenza di sfarfallio, transizione, collisione, navmesh, ombre, tempo CPU/GPU e memoria. Materiali preesistenti di Eidolon e geometria procedurale di revisione. Nessuna risorsa Cinema riusata. Verificare i diritti con il proprietario prima di qualsiasi distribuzione. Nessuna spesa, pubblicazione o demo web.
