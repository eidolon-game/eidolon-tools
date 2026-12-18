# R20 · Cancello di combattimento di abyss_001

Revisione indipendente → Integrazione 00, Ambiente 12, Livelli 17, Pipeline 18 e QA 20. **Proposta da valutare se si usa il modello di 12.** Il generatore Game verificato usa un cubo ridimensionato. La presenza di questa mesh nella mappa salvata da Integrazione rimane da accertare. Nessuna modifica di gameplay, trigger, mappa, build o canone.

## Difetto osservato

Nel [generatore del lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L998-L1021) sei assi hanno larghezze e superfici diverse. I borchioni centrali sono distribuiti a intervalli regolari e a profondità fissa su entrambe le facce. A X 247,5 mm e Z 750 mm una coppia di teste attraversa visivamente la fuga. Altre tre teste non incontrano alcuna tavola, quella anteriore a X −495 e +495 mm e quella posteriore a X 0. Le tre basi mostrano aria su tutti i campioni interni.

**Correzione isolata.** Si spostano rigidamente le dieci teste di diametro 32 mm lungo X e lungo la normale al piano del cancello. Altezza, scala, materiali, orientamento, conteggio e intervalli regolari sono conservati. Tra 53.502 configurazioni su griglia di 0,5 mm si sceglie quella con minimo spostamento quadratico che rispetta la distanza di progetto dai bordi delle assi. Il limite di 25 mm somma raggio 16, smusso 6 e margine 3 per l'irregolarità delle tavole. La verifica sui triangoli reali decide se il risultato è utilizzabile.

| In millimetri, coordinate Blender | A | B |
|---|---|---|
| Centri X su ciascun lato | −495 / −247,5 / 0 / 247,5 / 495 | −540,5 / −286 / −31,5 / 223 / 477,5 |
| Passo | 247,5 | 254,5 |
| Centro della fila | 0 | −31,5 |
| Separazione firmata sui campioni che colpiscono il legno | −1,525…+9,185 | −0,517…−0,249 |

La quota di appoggio deriva dal profilo sotto gli otto vertici del bordo di ogni borchione. Il piccolo incasso evita il distacco visibile sulle superfici inclinate. La fila spostata non coincide più esattamente col centro dell'apertura. È una scelta da valutare con 12. Non si aggiungono teste, gambi, incastri o meccanismi.

## Prove ripetibili

| Misura sulla sola fila centrale | A | B |
|---|---:|---:|
| Teste senza intersezione col legno su 10 | 3 | 0 |
| Raggi interni senza tavola su 6.130 | 270 | 0 |
| Raggi interni con aria prima della tavola | 2.370 | 0 |
| Raggi di bordo senza tavola su 1.040 | 24 | 0 |
| Raggi di bordo con aria prima della tavola | 385 | 0 |
| Triangoli / materiali / immagini | 6.600 / 3 / 9 | 6.600 / 3 / 9 |

Raggi indipendenti in Blender 4.3.2 dopo reimportazione GLB e FBX. Stessi conteggi nei due formati. Per lato, dal piano esterno a 135 mm lungo la profondità fino al piano mediano. Ogni disco interno di raggio 14 mm comprende 613 campioni a passo 1 mm, interamente entro l'ottagono. Altri 104 campioni su ciascun perimetro. Aria indica un distacco oltre 0,001 mm in presenza di una tavola. I raggi senza tavola sono conteggiati a parte. Test aggiuntivo di intersezione fra le superfici triangolate delle teste e delle tavole. Il metodo misura la sede visiva a riposo. Non stabilisce la tenuta di un giunto reale.

Il controllo R7 passa sia su A sia su B. Il formato da solo non rivela il problema di appoggio. Nel GLB cambiano solo 480 registrazioni di posizione del ferro. Gli altri dati binari, le UV, le normali, le tangenti e le immagini restano identici. Nuovo controllo R19 contro MikkTSpace, zero segni discordi su 19.800 angoli per versione e scarto massimo della tangente 0,000586. L'FBX B riletto conserva un solo UCX di 8 vertici e 12 facce con stesso ordine e scarto massimo inferiore a 0,0004 mm per componente. Scarto fra visuale B in GLB e FBX inferiore a 0,0004 mm per componente, UV identiche. 9 test inclusi 8 negativi. I file proof riportano i risultati.

## Lettura secondo Cinema

Otto render dal GLB riaperto in Blender 4.3.2, Cycles CPU, 960 × 540, 48 campioni, seme 2001, AgX Medium High Contrast, esposizione zero. Camera di dettaglio a 72 mm da (0,47, −0,397, 0,825) m verso (0,233, −0,048, 0,75). Vista di gioco simulata a 18 mm, campo orizzontale 90°, da (0,23, −2,58, 1,56) verso (0, 0, 1,2). Pannello diffuso 210 W e 1,45 m oppure radente 153 W e 0,39 m. Riempimento comune 70 W e 1,35 m. Posizioni e colori in offline/gate_studs_camera.py. Il fondo neutro isola l'oggetto.

Nel dettaglio la testa a X 223 mm lascia visibile la fuga al suo fianco. La direzione dell'ombra resta coerente con la radente. Da lontano si conservano la griglia, le bandelle e la sagoma del passaggio chiuso. L'effetto sul fotogramma complessivo è piccolo. Su 518.400 pixel della vista ampia, rispettivamente 341 e 474 cambiano oltre 8 livelli su 255 su almeno un canale, contro 32.843 e 59.253 nel dettaglio. Persistono la sfaccettatura delle teste e il legno poco definito da vicino. File e appoggio superati nei controlli elencati. Qualità artistica da rivedere. Nessuna clip richiesta dalla logica attuale.

## Contratto con la mappa

Il [generatore Game](https://github.com/eidolon-game/eidolon-game/blob/863c0e14770bf5b4361c750bc9a2bda28c209f97/scripts/create_first_descent_floor.py#L156-L168) con --validate restituisce 52 celle e un cancello a (10, 2). La prova riusa la cattura R13 delle chiamate del generatore in memoria. Per sovrapporre i limiti in coordinate locali, impostare la base del modello a **(2000, 500, 0) cm** dopo la conversione degli assi. Verificare che in Game la profondità di 25 cm sia lungo X, la larghezza di 150 lungo Y e l'altezza di 240 lungo Z. Il lato frontale Blender −Y deve guardare verso l'arrivo da X minore. L'orientamento importato va misurato prima di assegnare una rotazione.

Riutilizzare il centro del cubo come base porterebbe il bordo inferiore a 120 cm e quello superiore a 360. Riapplicare al modello allineato i fattori del cubo sugli assi del livello produrrebbe 6,25 × 225 × 576 cm. Sono due controprove di collocazione, senza evidenza che l'errore esista nella build. In stato aperto, la sola luce geometrica fra gli stipiti del generatore è 150 × 240 cm. [UpdateGate](https://github.com/eidolon-game/eidolon-game/blob/863c0e14770bf5b4361c750bc9a2bda28c209f97/Source/Eidolon/EidolonAbyssFloorGameMode.cpp#L187-L197) nasconde l'attore e disattiva la collisione. Non introdurre una seconda mesh statica indipendente dal suo stato.

00 confermi l'attore e la base effettivi. 12 e 18 verifichino scala unitaria, importazione del solo UCX previsto, fronte, normali e ORM lineare cablato a mano. 17 e 20 verifichino in copia autorizzata chiusura, apertura dopo il combattimento, ricarica, navmesh, passaggio, camera, luci, mip, LOD e prestazioni. Nessun test Unreal, build o profiling effettuato.

## Provenienza e hash

- Tools feature/review-abyss-studs da b0b03fccc9dc76cc0334e08ba75d9e24e3578315, codice 10e8072be80990aa208b138af8911f824e520381. Aggiunti soltanto scripts/review_visual/gate_studs*.py e questo documento. Moduli di revisione preesistenti inclusi in offline.
- Modello di progetto da ca91bf3157a60269257b1b6ff4427877197b3923. GLB A `9c5f50f41ef3eb02532c39f54e2c6104cbb3c1763ded51e499930d8f052a2bb7`. FBX A `034c9b0d6950f56615e20f6abe3391aa21749a5bdd8a8626b344bcccb8b6aef6`.
- Candidato SM_Abyss001_CombatGate. GLB B `6b52991fef78301b0e6abeca652bd20c3a2d27f328fd45a56cd6d0fbebc25631`. FBX B `92d9b6201510ba9005f6d989488418bf3f2b9db6a22c36872d28abb7f440bb28`. Originali procedurali di Eidolon secondo il README del lotto 12. Solo revisione privata, verificare i diritti prima di distribuire. Nessun acquisto, demo web o pubblicazione.
