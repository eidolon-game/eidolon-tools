# R16 · Fasce di ferro, confronto su un solo derivato

Revisione visiva → 00 Integrazione, 12 Ambiente, 18 Pipeline e 20 QA. Tools `feature/review-timber-iron` da `14cc2856d7c565d8ec18c364e6ff542b2df9ac44` (R15), codice `5281650f0415924bf77fc552bdf347234875e544`. File nuovi scripts/review_visual/iron_{fit,verify,contact,cameras,tests}.py. Nessuna modifica alla mappa, ai generatori condivisi, al ramo di unione o alla build congelata.

**Decisione proposta.** Conservare la soluzione geometrica per il confronto artistico. Il legno e le fasce superano separatamente R7. L'intero GLB resta da rivedere per le UV dei quattro perni. L'usura del ferro e la somiglianza ancora marcata della venatura tra le parti non raggiungono una validazione artistica Cinema. Richiedere la corrispondenza della Static Mesh di destinazione e le riprese in motore prima di adottare il modello.

## Evidenza e modifica circoscritta

In [Tools ca91bf3, kit di cava](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_quarry_threshold_kit.py#L108-L125) le sei fasce nascono come solidi passanti verticali. [closed_form, righe 108–155](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/scripts/creatures/make_mine_borer.py#L108-L155) costruisce la sezione con side × up opposto all'asse di percorrenza. Quando l'asse è verticale positivo, il ripiego su X e Y dà invece +Z. Con gli stessi indici delle facce il verso cambia. Il materiale a doppio lato può mascherare il problema.

La prova sulle superfici chiuse, dopo ricongiungimento dei soli vertici coincidenti, trova volume orientato negativo su 6 fasce su 6. Il criterio sulle normali medie dei vertici segnala anche 34 triangoli con orientamento locale discordante. L'inversione globale da sola lascerebbe i difetti locali e il legno davanti al ferro. I test su ciascuna fascia non hanno rilevato auto-intersezioni fra triangoli privi di vertici comuni.

B sostituisce le sei sole fasce con anelli cavi sul profilo misurato del palo, 72 campioni di circonferenza e smusso nominale da 3 mm. Il rilevamento iniziale usa 360 angoli e 25 altezze per fascia. Quota centrale invariata a 0,28, 2,78 e 4,08 m, altezza 12 cm. La parete interna è volutamente incassata nel legno per chiudere visivamente il giunto. Lo spessore varia con i nodi del palo. Studio visivo, nessuna simulazione meccanica.

I nove elementi restanti, i sei PNG, le trasformazioni, i materiali e gli altri dati sono confrontati sui payload GLB indipendentemente dagli offset. Conservati pivot e ingombro complessivo di 996,2966 × 63,0361 × 469,0578 cm. Il file A deriva dal kit sorgente del piano 21 usato come riferimento dei pezzi provvisori per 1–10 in [Gola 13d552c](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaGameMode.cpp#L1102-L1105). Restano ignoti import e trasformazioni effettivi. Le traslazioni del banco R14 sono esterne al modello.

| Misura | A, derivato R15 | B, prova R16 |
|---|---:|---:|
| Triangoli totali | 31.752 | 31.416 |
| Fasce chiuse con volume orientato positivo | 0 di 6 | 6 di 6 |
| Caratteristica di Eulero per componente | 2, piena | 0, cava |
| Triangoli con normali discordi | 34 | 0 |
| Raggi con legno davanti al ferro | 7.720 di 19.440 | 0 di 19.440 |
| Scarto angolare massimo delle tangenti sulle fasce alla rilettura | 21,364° | 0,0241° |
| Verdetto R7 sull'intero file | BLOCK | REVIEW |

Il controllo indipendente in Blender ripete la misura sul GLB reimportato a nove altezze da −56 a +56 mm dal centro di ogni fascia e 360 direzioni sfalsate di 0,38°. Dal punto esterno a 70 cm confronta le prime intersezioni del raggio con fascia e palo associato. La minima sporgenza del ferro è 3,48 mm. Sulla variante i raggi dal centro incontrano il lato interno prima della superficie del legno. Il campionamento non prova ogni punto continuo, le facce di testa, altri componenti o il contatto in gioco. R7 trova ancora 474 triangoli con rapporto UV oltre 8× distribuiti sui quattro perni invariati. Vedi proof/geometry.json e proof/contact.json.

## Confronto di qualità

Le otto immagini derivano da due GLB reimportati. Blender 4.3.2, Cycles CPU, 1.280 × 720, 48 campioni, seme 216, AgX EV 0, esposizione fissa. Dettaglio a 51 mm e inquadratura di insieme a 18 mm su sensore da 36. Il banco ha illuminazione diffusa neutra e luce radente con riempimento, senza fondale narrativo. Le coordinate e le lampade sono in renders/cameras.json.

[GolaCharacter.cpp 52 e 59–64](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaCharacter.cpp#L52-L64) fornisce semialtezza nominale 92 cm, braccio 420 e scostamento laterale e verticale 60 e 70 cm. Si assume un giocatore a 2 m dal telaio, asse orizzontale, 90° orizzontali, senza ritardo, collisione camera, ostacoli o duello. La vista orbit è una simulazione di scala. Le dimensioni del braccio cambiano in altri stati.

In dettaglio si legge la continuità del bordo e il cambio del riflesso. A distanza si elimina la sporgenza irregolare ai lati dei montanti. I piccoli segni superficiali non sono distinguibili da tale distanza. Il ferro rimane uniforme e richiede valutazione dell'usura localizzata. Nessun LOD aggiuntivo presente. Non eseguiti import, LOD effettivo, streaming, collisioni, navmesh, materiali ricostruiti, prestazioni o verifica dalla camera in Unreal. I GLB privati da 768 px non sostituiscono la consegna FBX e texture del canale di destinazione.
