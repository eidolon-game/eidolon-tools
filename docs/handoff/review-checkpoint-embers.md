# R12 · Checkpoint di abyss_001 | carbone, cenere e ferro

Revisione visiva → 00 Integrazione, 12 asset, 17 ambienti, 18 motore, 20 QA. 18 dicembre 2026. **Decisione proposta** — confrontare in un livello di prova il braciere in piedi del lotto 12 e questo derivato. Non è prevista alcuna modifica al marker di gioco, alla mappa, ai contratti, al reparto 12 o all'unione. Le note 91bf723 citano anche un possibile braciere da parete. R12 riguarda solo l'oggetto da terra del checkpoint.

## Provenienza e file

- Tools `feature/review-checkpoint-embers` da `integration/studio` `b0b03fccc9dc76cc0334e08ba75d9e24e3578315`. Codice `50c2f163d1321a6fefd94a62681683117ee4fa54`. Nuovi file `scripts/review_visual/checkpoint_embers.py`, `checkpoint_camera.py`, `checkpoint_contact.py`, `checkpoint_placement.py`, `checkpoint_fbx.py` e questo handoff.
- Sorgente di 12 `ca91bf3157a60269257b1b6ff4427877197b3923`, `previews/first-descent/props` e `environment/build_first_descent_props.py` righe 226–238 e 1050–1114. GLB originale SHA-256 `372059b69f2c516243a5ba00fe9767c3d408346ae792a2150e2eaaa15dd9e0c4`. FBX originale `e3638caa29ae0c7a81fae80a9f1a1ea28a896c2ca2cacd2af0da6a1d9b5395ee`.
- Game `863c0e14770bf5b4361c750bc9a2bda28c209f97` per il tracciato e le chiamate di costruzione della stanza di prova. Il comando `python3 input/game/scripts/create_first_descent_floor.py --validate` legge 52 celle, una porta di combattimento in (10, 2). Usata la posizione di checkpoint del generatore (500,500) cm con origine locale traslata lì. Sola geometria della stanza e materiale di studio R10, nessuna lettura della mappa salvata da Integrazione.
- Il kit privato `Eidolon-R12-Braci.zip` include sorgenti, patch, script offline, texture, report e immagini. Usa i controlli R7 `b5df1ae`, il laboratorio R10 `d8f1ff1` e le verifiche di reimportazione R11 `c22c632` inclusi in `proof`. Non occorrono le rispettive patch Git. Verificare `SHA256SUMS` prima dell'uso.
- **GLB** `candidate/SM_Abyss001_CheckpointBrazier.glb`, SHA-256 `fa6fd8a4e0508c4ce1ec05c008920914531348020b573453049229fc0e226bbe`.
- **FBX** `import/models/SM_Abyss001_CheckpointBrazier.fbx`, SHA-256 `f25e68265d80dafd0cf38a2d36cfa110ad5b729c2ff2907a6994026f21d0e23d`. Tenere accanto `import/textures` con i sette JPEG. A e B usano gli stessi nomi. Separare le cartelle di importazione e le istanze dei materiali.

## Perché intervenire

Nella vista ravvicinata il fondo liscio e luminoso occupava più della metà delle superfici di carbone visibili. Il generatore riunisce un disco e 26 solidi arrotondati distribuiti casualmente. Dodici coppie si attraversano. Il nuovo inserto usa frammenti con impronte convesse distinte, inclinazioni, spigoli smussati e irregolarità delle altezze. Mantiene una superficie continua sotto i pezzi per non lasciare fori. Le mappe procedurali concentrano il calore nelle spaccature e sui fianchi, con cenere e venature sulla faccia esposta. Il moltiplicatore emissivo GLB rimane 3, con luce di scena invariata. Le due modifiche di forma e materiale vengono giudicate insieme.

| Controllo | A | B |
|---|---:|---:|
| Frammenti intercettati dal fondo | 26/26 | 87/87 |
| Coppie con intersezione delle superfici | 12 | 0 |
| Fondo visibile in pianta | 71,888% | 9,216% |
| Fondo visibile nel dettaglio | 55,941% | 0,217% |
| Fondo visibile nel contesto | 31,818% | 0% |
| Triangoli totali | 6.120 | 7.184 |
| Byte del GLB | 929.192 | 1.652.116 |

`proof/contact.json` riporta il conteggio dei primi punti colpiti sui triangoli dopo reimportazione Blender. Si dividono i raggi che incontrano il fondo per quelli che incontrano un punto qualsiasi del materiale carbone. Griglia 360 × 240, passo 2,5 mm in pianta sul disco di raggio 30 cm, sensore da 36 mm per le prospettive. Il valore zero nel contesto vale per i 1.659 campioni utili. La prova BVH misura l'intersezione delle superfici, senza calcolare equilibrio fisico o simulazione. La porzione interrata è voluta.

**Costo.** +1.064 triangoli, +17,4% e +722.924 byte su disco. Gli spigoli separati e le coordinate distinte aumentano anche i vertici. Due slot, sette texture a 512 px, nessuna nuova luce rispetto al laboratorio R10. I quattro JPEG nuovi sono originali e locali. Scartata la prima prova da circa 4 MB. I costi GPU e la memoria dopo import restano da misurare.

## Secondo difetto riscontrato durante il controllo di importazione

R7 respinge il GLB originale per 24 tangenti del ferro con prodotto scalare assoluto rispetto alla normale almeno 0,001. L'esame separato delle UV trova 24 triangoli collassati alle estremità delle gambe e altri 78 con rapporto di stiramento superiore a 8. Su B, proiezione planare per le estremità e correzione locale della scala UV per gli altri 78 triangoli. Tangenti ricalcolate solo sui triangoli interessati, con separazione dei vertici sulle discontinuità.

Controllati per ogni angolo dei 3.560 triangoli del ferro posizione, normale e ordine identici. Tutti i canali dei 3.458 triangoli restanti sono identici e i tre JPEG del ferro coincidono byte per byte. Anche il primo tentativo sul carbone stirava le UV. La versione consegnata limita la deformazione con una verifica delle scale principali. Massimo rapporto 2,815 sul carbone e 7,79 sull'intero oggetto. R7 passa con zero UV collassate, zero triangoli oltre 8, entrambe le primitive dotate di tangenti. Khronos 2.0.0-dev.3.10 segnala zero errori e avvisi sia su A sia su B. Il controllo locale è più restrittivo per questo materiale.

**Test negativi** in `proof/verify.py`. Rigettati il riferimento originale, la scala ridotta di 100 volte, il rinvio della mappa emissiva allo slot della normale, una tangente azzerata e un triangolo con UV nulle. L'originale e i candidati su disco rimangono intatti.

## Riprese e limiti

Blender 4.3.2 Linux, Cycles CPU, 4 thread, 1080 × 720, 112 campioni, seme 711, cinque rimbalzi, campionamento adattivo e riduzione rumore spenti. AgX Medium High Contrast, esposizione 0. A riusa le immagini originali R10 B con luce da 43 W già attiva. B usa lo stesso laboratorio riaperto dal codice con il nuovo GLB. Il comando completo nel kit genera entrambe le viste per entrambi i modelli.

| Camera | Posizione in metri | Mira in metri | Ottica |
|---|---|---|---:|
| Dettaglio | (−0,91, 0,37, 1,59) | (0, 0, 0,943) | 50 mm |
| Contesto | (−2,28, 0,63, 1,51) | (0, 0, 0,57) | 40 mm |

Area 58 W a (−1,6, 1,4, 2,4), lato 1,6 m. Area 21 W a (1,1, −0,53, 1,94), lato 0,78 m. Sorgente puntiforme da 43 W a Z 1,26 m, raggio 9,5 cm. Colori e orientamento nel codice. Misure fotometriche di Blender e parametri di materiale glTF non si trasferiscono direttamente a UE.

## Handoff per il collaudo UE

00 confermi ramo, versione UE e livello di destinazione. 12 e 18 importino il modello B in uno spazio isolato a scala 1, conservando il pivot a terra e il convesso originale `UCX_SM_Abyss001_CheckpointBrazier_00`. Ingombro 74,09 × 76,96 × 108,48 cm. Nella reimportazione Blender, 34 vertici e 64 triangoli del convesso, scarto massimo per componente inferiore a 0,001 mm. UV identiche al GLB B. Verificare nuovamente associazione e preparazione degli UCX in Unreal.

Collegare BC ed E in sRGB. N in spazio tangente +Y, verificare l'inversione del verde una volta per il percorso scelto. ORM lineare senza sRGB con R occlusione, G rugosità, B metallo. Gli ORM richiedono collegamento manuale. Valutare mipmap, cuciture e UV luce dedicate. 17 e 20 ripetano le due camere, quindi l'avvicinamento del giocatore con esposizione effettiva. Accettare se i pezzi si distinguono, le crepe rimangono leggibili senza sfarfallio o saturazione estesa e il checkpoint lascia visibile il percorso. Verificare in particolare i riflessi sul ferro, Lumen, ombre, occlusione, collisione, navmesh e costo in una build profilata. Nessuna prova UE eseguita, nessuna cessione dei contenuti alla demo web.

## Controllo dell'emissione

Alla camera da 50 mm, finestra ellittica centrata a (540,332) px con semiassi (305,155) px, 148.536 campioni. In `proof/compare.py` si decodifica l'sRGB del PNG dopo AgX e si misura l'intervallo fra percentili 5 e 95 della luminanza relativa. Sull'originale è 0,37953 e su R12 è 0,45207. La mediana scende da 0,12737 a 0,11095. La differenza aiuta a distinguere fratture e crosta in questa vista. Non misura fedeltà fisica o preferenza artistica.

La prova intermedia a intensità 5 tocca il limite 255 sul canale rosso nel 6,1231% della finestra. Scartata. Nel derivato a 3 il valore scende a 0,7547%. Nel riferimento iniziale vale 0%. Nessun campione con luminanza almeno 0,95 nelle tre prove. Controllare i rossi con l'esposizione effettiva e il movimento della camera. `heat5-*.png` è il controllo intermedio. I tre provini a 20 campioni nella cartella `proof/emission` servono solo per la scelta preliminare.

## Evitare il centro del checkpoint durante l'integrazione

Le riprese dei materiali sono centrate sul marker per continuità con R10. **Non copiare questa posizione nel livello.** In Game `863c0e1`, `scripts/create_first_descent_floor.py` righe 170–192 genera il TargetPoint `checkpoint_abyss_001` a (500,500,0) cm. `Source/Eidolon/EidolonAbyssFloorGameMode.cpp` righe 81–84 e 99 usa questo marker con Z +110 cm per il rientro fra EncounterStep e SurfaceStep. `EidolonCharacter.cpp` riga 34 imposta raggio 42 e semialtezza 96 cm. Il punto (500,500,100) cm è dentro la capsula e 12 cm all'interno del piano più vicino del convesso FBX se il braciere viene centrato sul marker. Questo dimostra un conflitto della posa di studio se trasferita così. Non dimostra che la mappa salvata da altri usi quella posa, né il risultato della chiamata TeleportTo in UE.

**Proposta a 00 e 17.** Mantenere marker e logica a (500,500,0). Provare il solo braciere a (480,635,0) cm, scala 1. Verificare che il lato corrisponda alle celle (2,2) e (2,3) aperte. Nel laboratorio la luce calda segue solo il braciere. La luce di livello prevista dal generatore a Z 260 cm resta da calibrare nel motore. `proof/placement.json` misura un raggio orizzontale conservativo di 41,976 cm includendo tutti i vertici reimportati di modello e UCX. Il margine di rientro è di 52,49 cm o più. La distanza dalle pareti supera 65,52 cm. Per i centri della capsula nella banda di prova X 100–1500, Y 480–520 cm restano almeno 31,02 cm rispetto al braciere e 25,5 cm rispetto alle pareti. Il calcolo usa le dimensioni emesse dal generatore, senza nemici, mobili, camera, navigazione o risposta fisica.

Confronto di posa separato `center.png` e `side.png` con lo stesso modello B, vista locale (−3,12, −0,15, 1,58) m, mira (0, 0,70, 0,90) m, 32 mm, 810 × 540, 24 campioni. Spostati solo oggetto e luce calda di (−0,20, +1,35, 0) m. La vista serve a verificare la composizione. Per riprodurre le verifiche leggere `LEGGIMI.md` del kit. In gioco testare il rientro da salvataggio e a seguito di sconfitta. Nessuna modifica ai file Game.
