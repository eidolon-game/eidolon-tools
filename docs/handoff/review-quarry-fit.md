# R14 · Appoggi di miniera e continuità del binario

Revisione visiva → 00 Integrazione, 12 Ambiente, 18 Pipeline e QA. Proposta privata su Tools `feature/review-quarry-fit`, base `b0b03fccc9dc76cc0334e08ba75d9e24e3578315`, codice `dbfa26d3eeeadd7a2e95dddd0584ebd0ac837ff7`. Nessun intervento su asset, import, codice di gioco, mappa o demo. Nessuna adozione implicita.

## Decisione proposta

Se si desidera una coppia continua di binari, scegliere una sola origine e una sola direzione per il gruppo. Calibrare gli estremi sulla mesh importata. Escludere dai candidati gli accessi, i passaggi riservati e le zone basse. Per una coppia di binari abbandonati indipendenti non imporre il raccordo. Misurare comunque l'appoggio e l'ingombro dei montanti. Non modificare la capsula.

## Riscontro sulle fonti

- [Docs comunicazione, inventario al commit cf01bd8](https://github.com/eidolon-game/eidolon-docs/blob/cf01bd8013771e396864e21d952d2c4934396b0c/comunicazione/ASSET.md#L19) cita tre pezzi provvisori per i piani 1–10. Il produttore riferisce una puntellatura al primo piano su UE 5.9. La sua build e i suoi file locali restano da confrontare. Questa prova non convalida la scelta del ramo o della versione.
- [Gola, ramo feature/unione-eidolon, 13d552c](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaGameMode.cpp#L1102-L1105) richiede due QuarryTimberSet e due QuarryRailSection, salta i caricamenti mancanti e sorteggia cella e yaw separatamente. Nessun QuarryCutWall in quel ciclo. Righe 328–343 e 557 per scala 1, eventuale divisione per 100, NoCollision e RandomWalkable. GolaGameMode.h 155 e 350–352 per Tile 260 cm e centri. Assente uno snapshot di attori e trasformazioni effettivi. La contiguità è costruita sul banco per verificare il caso di riuso. Non è un errore osservato in partita.
- [Tools ca91bf3](https://github.com/eidolon-game/eidolon-tools/tree/ca91bf3157a60269257b1b6ff4427877197b3923/previews/lost-mines/quarry) conserva i GLB del kit di cava, ultimo commit del percorso `fbe3975cad233f2cd7542de212f8f8d72f51c528`. Il produttore documenta il piano 21 in `docs/handoff/18.md`. Il riuso ai piani iniziali proviene dalla fonte Gola. L'identità dei GLB con le Static Mesh UE resta da dimostrare. Riferimento separato da Game studio/cloud-foundation 863c0e1.
- SHA-256 QuarryRailSection.glb `296d948fe5a3d23b3f5aa6bf24331023e6d8decc48bee3b78adbd474688f3129`. QuarryTimberSet.glb `b5601651283d81c266b1ea4f31c24283105bc59117c6b7db5c4abd06b8367f77`. Solo revisione privata, diritti riservati. Nessun acquisto.

## Prima e dopo nello stesso banco

Metri in Blender, Z alto e avanzamento +Y. Piano orizzontale a Z 0. I due gruppi di rotaie hanno origine a un estremo, lunghezza 4,000 e larghezza totale 2,496. Il legno delle traverse è volutamente interrato. Il telaio è largo 9,963, profondo 0,630 e alto 4,691. Le sole traslazioni interessano i gruppi A e T nella scena. Le lettere A e B dei file immagine designano invece prima e dopo.

| Misura | Prima | Proposta |
|---|---:|---:|
| Origine Y tratto sud, secondo tratto fisso a 0 | −2,600 | −4,006 |
| Origine Z telaio, Y fisso a +2,600 | 0 | −0,027336 |
| Giunto lungo Y | sormonto di 1,400 m | distacco di 6 mm |
| Coppie di triangoli segnalate dal BVH fra i due tratti | 3.102 | 0 |
| Di cui fra i soli acciai | 1.409 | 0 |
| Quota dei fondelli dei due montanti | da +9,929 a +26,336 mm | da −17,407 a −1,000 mm |

Due passi assiali lascerebbero 1,20 m di vuoto. La diagonale di una cella è la distanza più prossima a 4 m fra centri della griglia, con errore di 32,30 cm. La prova assume pezzi paralleli nello stesso verso e alla scala sorgente. La misura del fondello comprende 28 campioni del bordo e il centro per ciascun piede. Il margine di interramento di 1 mm e il giunto di 6 mm sono scelte di prova. Rimane uno scarto massimo fra le sommità degli acciai di 0,584 mm trasversali e 1,823 mm verticali. Nessuna risagomatura o saldatura delle geometrie.

## Accessi e quote

La rilettura di R14-placement.blend verifica 79 mesh e 24 immagini incorporate. Non risultano nomi UCX, UBX, USP o UCP. La prova usa le superfici triangolate delle rotaie e le scatole conservative dei singoli elementi del telaio come proxy geometrici. Non accerta i corpi fisici importati.

- GolaCharacter.cpp 52, 1234–1235. Capsula nominale raggio 38 cm, semialtezza 92 cm a statura 180 cm. L'aspetto ridimensiona la semialtezza. Percorso rettilineo X 0 e Y da −4,10 a +4,10 m. Le rotaie sono sotto il centro della calotta inferiore e dentro l'intervallo Y. Proiettare i triangoli su XZ e misurare la distanza dai loro spigoli al centro della calotta dà il minimo continuo lungo il percorso. Le scatole del telaio lasciano almeno 2,255 m alla capsula nominale e 1,995 m alla prova alta 2,10 m.
- Con piedi a Z 0 l'acciaio ha almeno 35,79 cm di margine. Tutte le dodici traverse penetrano nella capsula, fino a 5,61 cm. Il controllo a Z +6 cm lascia appena 3,90 mm. Tale quota serve solo come controllo. Il codice disabilita la collisione di questi accessori. Evitare il percorso principale fino al controllo dei piedi animati e del suolo reale.
- GolaGameMode.cpp 122 e 1046–1055. Per l'uscita orientata verso +Y si usa l'ingombro dell'anta chiusa 260 × 18 × 320 cm, centro a +100 cm dal centro della cella e Z 160. La larghezza dell'anta non garantisce la luce netta dell'arco. Nella prova la cella (0,1) viene scartata anche per sovrapposizione delle scatole, quella esterna (3,0) resta libera. Riservare anche celle di avvicinamento e manovra.
- Righe 70, 572, 830–832, 851 e 2590–2611. Dove presente, la lastra cubica da 100 cm con centro Z 420 ha intradosso 370 cm. Il telaio corretto raggiunge 467,317 cm, 97,317 oltre quel piano. La lastra può essere invisibile o assente. Il pivot del soffitto irregolare a 465 cm non ne determina la superficie inferiore. Nessuna deduzione di un conflitto visibile al primo piano.
- Il filtro richiede un rilievo piatto già convertito nella base del banco. Con margine XY e Z di 5 cm servono 13 celle e almeno 4,723172 m liberi. Il filtro considera le scatole dei moduli, compresi i vuoti. Può scartare posizioni in realtà utili. I candidati ammessi richiedono ancora ispezione.

## Riproduzione e responsabilità

`scripts/review_visual/quarry_bench.py` importa i GLB originali, controlla SHA, misura, renderizza e salva il banco. `quarry_readback.py` riapre il file e misura giunto e percorso. `quarry_gate.py` esegue sette scenari ed eventualmente verifica gli estratti delle fonti o un rilievo esterno. `quarry_tests.py` contiene nove test, inclusi controlli negativi per pivot, appoggio, porta e dati non misurati. Comandi nel LEGGIMI del kit.

Tre camere fisse, sensore 36 mm. Insieme 30 mm, raccordo 39 mm, piede 56 mm. Cycles CPU, 96 campioni, seme 72, 900 × 600, AgX EV 0, niente denoising. Tre luci area da 1.200, 2.100 e 440 W. Posizioni, punti di mira, colori e dimensioni in renders/fit.json. Il banco illumina i difetti geometrici. Non riproduce i materiali ricostruiti, il terreno o l'illuminazione del gioco.

Integrazione deve confermare ramo, piano, seme, versione, caricamento e corrispondenza delle mesh. Calibrare con punti di riferimento reali. Con unità coerenti, origine attore = punto obiettivo − rotazione × (scala × punto locale). Se l'import ha centrato il binario, riferirsi all'estremo misurato e non copiare il valore Y del banco. Verificare anche la conversione degli assi e la correzione automatica di scala. Registrare trasformazioni, clearance effettiva, ostacoli e porta con entrambe le configurazioni, collisioni visibili, contatto suola e navmesh. Non sono stati eseguiti import, playtest, misure prestazionali o verifiche di collisione UE.
