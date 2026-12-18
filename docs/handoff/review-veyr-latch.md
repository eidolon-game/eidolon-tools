# R18 · Appoggio della barra interna di casa Veyr

Revisione visiva → Integrazione 00, Ambiente 12, Animazione 14, Pipeline 18 e QA 20. Proposta privata su derivati di studio. **Trattenere per revisione artistica.** Valutare il fissaggio e la posizione insieme. La barra è un dettaglio solidale all'anta. Nessun movimento di chiavistello, serratura funzionante, nuova interazione o requisito narrativo.

## Provenienza e perimetro

- [Tools reparto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L983-L992) crea Inner latch bar di 300 × 30 × 35 mm centrata in (430, −15, 1060) mm. Il materiale appartiene al progetto. Verificare sempre i diritti prima della distribuzione. Nessuna risorsa esterna o spesa.
- R10 d8f1ff11dc2229faa0f2bbbab76442db9679adbe, versione meccanica B con mappe 512, e R11 c22c632a79493964ff26d97d9262f72a1e2dc1a1 con UCX. La variante di rovere C resta separata. Il telaio GLB e FBX è identico byte per byte. L'anta GLB A ha SHA-256 `342c166efc94ab3a8dbdc876faa649b3ed525ff13bb3c94fbd2750403d34816c`, l'FBX A `7ef03618a09a85bb19c549fbf1b44ca9514c172cd5389a0dbe4073ded503bd96`.
- Tools feature/review-veyr-latch da R11, codice 9ad325f426448600ff0fc68ac2f1cb8799d29b7d. Solo scripts/review_visual/latch_{build,verify,gate,tests,camera,read}.py e questo file. Il kit offline include i moduli originali R7 slice_gate, R10 threshold_assets e threshold_blender, R11 veyr_fbx. Nessun file del lotto 12, della mappa o dei rami condivisi modificato. La presenza di questa coppia nella facciata attuale non è verificata.
- Proposta B in candidate/models. SM_Veyr_HouseDoor_Leaf.glb `480c854b3d8e2fbd1e3df12748b5148e149cc0dc3be83df10b00e01a53728785`. SM_Veyr_HouseDoor_Leaf.fbx `b815d602860119071c0a5c1655d05e05c40e93d4982f4789af3537d88934d5ea`. Veyr_open_review.glb `c7682f544d48ca32688dc7dcb700a474ce55958498ee7fd28586eaafc4bb3a6f` comprende i due nodi e la clip di studio. Gli FBX sono statici con UCX.

## Correzione riprodotta

In Blender, rispetto al telaio, la barra si sposta di −27 mm lungo Y, fino alla faccia interna delle tavole. Due staffe a X 319 e 531 mm, larghe 24 mm e spesse 5 mm, seguono il profilo della barra. I quattro chiodi attraversano le ali delle staffe. Riutilizzato M_IronForged variando la zona della mappa per differenziare l'ossido. Nessuna immagine nuova, nessun materiale aggiunto. Posizioni del resto del legno, UV preesistenti, cardini, anello e finiture esterne invariati.

| Controllo offline | A | B |
|---|---:|---:|
| Distanza firmata fra retro barra e tavole lungo l'asse mediano | +26,073…+31,005 mm | −0,927…+4,005 mm |
| Sporgenza massima sul lato interno oltre UCX | 30 mm | 7,85 mm |
| Profondità complessiva anta | 136,50 mm | 114,35 mm |
| Triangoli anta | 3.304 | 4.496 |
| Triangoli UV oltre 8× | 8 | 8 |
| Coppie di triangoli anta e telaio intersecate nelle 145 pose | 0 | 0 |

Raggi lungo Y a Z 1060 mm, X da 290 a 570 mm ogni millimetro. Su 281 raggi, 277 toccano una tavola e quattro attraversano il giunto. I quattro sono esclusi in entrambe le versioni. Il massimo locale residuo riguarda lo smusso presso la fuga. Gli appoggi sono lontani dalla fuga. Per staffa 273 campioni barra e tavola, 273 ferro e barra, 84 ali e tavola e due chiodi. I valori negativi rappresentano il piccolo incasso intenzionale. Sotto le due staffe la barra entra nel legno per 0,61–0,91 mm, il ferro nel fronte della barra per 0,15 mm e le ali nelle tavole per 0,61–0,91 mm. I chiodi entrano nelle tavole per 6,62–6,90 mm. Nessun campione di appoggio staccato. Rilievo ripetuto sui due formati reimportati. Il test copre le superfici campionate e la rotazione rigida.

**Movimento.** Perno (−640, −128, 0) mm. Curva R10 identica nell'esportato. Reimport a 60 Hz da 0 a −90° in 2,4 s, zero incroci tra le due mesh ai campioni, errore massimo delle matrici 2,09 × 10⁻⁷. Sui cinque UCX fissi e uno mobile, 901 pose ogni 0,1°, nessuna sovrapposizione, limite inferiore continuo conservativo 2,10 mm. A porta aperta il passaggio fra proxy è 114,2 cm. La capsula di raggio 42 cm sull'asse decentrato R11 di +3 ±10 cm ha almeno 5 cm di margine rispetto ai proxy. Tenere conto della sporgenza residua visibile. Nessuna misura di navmesh o di collisione UE.

**File.** R7 segnala REVIEW per entrambe le ante. Nove mappe decodificate, tre primitive con tangenti, nessuna UV collassata. Otto triangoli sulle punte esterne delle vecchie bandelle a X circa 304 mm e Z 400 e 1900 mm raggiungono 9,539×. Persiste la dispersione di densità fra materiali. Sui 1.192 triangoli aggiunti, sei solidi chiusi a volume positivo, orientamento della base tangente coerente con le UV e nessun nuovo superamento di 8×. FBX B riletto a confronto col GLB B, differenza massima 0,00037 mm sulle componenti delle posizioni e zero sulle UV. Un caso positivo e sette negativi, con ripristino del distacco, modifiche del cardine, scala, UV, segno tangente, normale e occlusione. Dettagli in proof.

## Lettura secondo Cinema

Otto render Cycles CPU, Blender 4.3.2, 1152 × 648, 96 campioni, seme 1804, AgX Medium High Contrast, esposizione zero. Confronti dal GLB animato reimportato. Coordinate in metri rispetto al telaio. Nel dettaglio a 49 mm camera (−0,005, 0,24, 1,161), mira (0,43, −0,033, 1,056), posa chiusa. Nella vista interna di prova a 18 mm, campo orizzontale 90°, camera (0,38, 1,63, 1,46), mira (0,07, −0,04, 1,20), fotogramma 49 a −19,824°. È una simulazione senza personaggio, facciata completa o camera del gioco. Diffusa 86 W, 1,4 m oppure radente 138 W, 0,46 m, con riempimento fisso da 51 W, 1,25 m. Posizioni e colori in latch_camera.py e renders/shots.json.

Sono distinguibili le teste ribattute e la piega della staffa. Da lontano si leggono le estremità scure che separano la barra dalle tavole. Fronti proiettati larghi 5,90 e 6,10 px. Nella vista interna, differenza assoluta della mediana su 3 × 3 pixel fra ferro e legno adiacente di 47–80 livelli su 255 in diffusa e 19–23 in radente. Si tratta di luma calcolata sui PNG, senza inferire comprensione del giocatore o luminanza fisica. Il legno è ancora poco definito, soprattutto sul taglio di testa. L'ossido viene dalla mappa esistente. Rivedere l'usura lungo i bordi, le sfaccettature delle teste, le fughe delle assi in controluce e il costo del dettaglio a distanza.

**Decisione per 00.** Valutare con 12 la soluzione visiva e confermare la coppia effettiva nella mappa. Per 18, valutare gli FBX separati solo in copia autorizzata, scala 1, collisione automatica disattivata, un convesso per UCX. Verificare assi, UV luce, normale OpenGL con eventuale singola inversione del verde, ORM lineare e canali R occlusione, G rugosità, B metallo. Per 14 e 20 verificare apertura e ritorno effettivi, controllo e visibilità dalla camera, collisione, percorso e navmesh, luci di scena, mip, passaggi LOD e prestazioni su build confermata. Unreal, build e profiling non eseguiti. Nessuna adozione automatica, demo web o pubblicazione.
