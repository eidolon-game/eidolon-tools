# R13 · Luce e giunzioni della prima arena di abyss_001

Revisione visiva → 00 Integrazione, 12 asset, 17 ambienti, 18 motore e 20 QA. Prova locale del 18 dicembre 2026. **Decisione proposta** — confrontare in una copia del livello la sola traslazione di `light_secret` da (1300,1300,260) a (1460,1120,260) cm locali. Mantenerne il raggio di 700 cm e l'intensità configurata. Non spostare `secret_alcove` da (1300,1300,0) e non toccare `light_encounter`, i nemici o le regole del passaggio. La posa laterale del braciere R12 rimane a (480,635,0).

## Stato, riferimenti e responsabilità

- Tools `feature/review-approach-light` da `integration/studio` `b0b03fccc9dc76cc0334e08ba75d9e24e3578315`. Codice `4cdfe95a566caf048817ca00b0c0783c00315915`. Nuovi `scripts/review_visual/approach_lights.py`, `approach_camera.py`, `approach_readback.py`, `approach_ue_snapshot.py` e questo file. La patch riguarda solo gli strumenti di revisione. A e B sono nel pacchetto privato `Eidolon-R13-Arena.zip`.
- Game `studio/cloud-foundation` `863c0e14770bf5b4361c750bc9a2bda28c209f97` come riferimento. Il generatore `scripts/create_first_descent_floor.py` verifica il tracciato, costruisce il guscio e aggiunge le luci alle righe 189–195. Richiama il livello già salvato se esiste, senza riapplicare queste impostazioni. Non è stato osservato il contenuto della mappa salvata da Integrazione.
- Docs `studio/cloud-foundation` `bfd1fdcd97c18706aa3b871cad7301357aaf8f9a`, `world/dungeons/abyss-001-production.md` righe 10–14. Il corridoio porta alla prima arena, l'alcova è facoltativa e visibile. Nessuna decisione narrativa o di gameplay.
- La scena privata di partenza è `R12-placement.blend`, SHA-256 `545fac10e84b9fb29c3e90c015f9303f5824fbfb6ad2a79ff41083974062a519`. I due pannelli di luce dello studio R12 vengono disattivati. La luce di prossimità del braciere rimane. Il generatore usa sei luci puntiformi mobili a Z 260 cm. R12 ne ometteva le posizioni. Con le sorgenti del generatore tutti i 400 campioni a terra della fascia di approccio hanno una sorgente a portata con linea diretta. Il corridoio scuro della foto R12 da solo non giustifica una modifica al livello.

## Due difetti distinti

**Copertura laterale.** L'arena ha due angoli in cui la luce dello scontro dista 766,55 cm dai centri di cella (5,5) e (9,5), oltre i 700 cm disponibili. La luce dell'alcova è nel raggio, ma il bordo dell'imbocco la scherma. Con B le distanze dalla stessa sorgente diventano 444,52 e 511,47 cm, con entrambi i segmenti liberi. Nella prova preliminare allargare a 850 cm il raggio dello scontro e spostarlo di 50 cm verso +Y eliminava pure i vuoti geometrici, ma dava poco rilievo agli angoli. B conserva i raggi e le posizioni dello scontro e dell'ingresso.

**Strisce nere.** Le pareti di questo generatore sono 52 scatole da 225 × 25 × 300 cm. La somma dei volumi eccede di 9,75 m³ l'unione geometrica di 78 m³. Le superfici coincidenti su una giunta dell'alcova producono una fascia nera in Cycles. Il controllo `raw-court.png` usa le scatole originali. `A-court.png` usa il contorno esterno della loro unione, con luce invariata. Il verde mediano nel rettangolo [397,405) × [211,304) px passa da 0 a 125 su 255. La luminanza relativa mediana passa da 0 a 0,20635. Nel laboratorio una partizione esatta sui bordi delle scatole genera 416 quadrilateri chiusi. Volume e orientamento controllati. I moduli originali sono nascosti. Il confronto luce A/B usa in entrambi i casi questa superficie. In UE verificare le giunte dei singoli moduli, evitando di introdurre superfici coplanari. Il contorno completo usato per la prova non è una proposta di mesh unica per il livello.

## Verifiche geometriche

Eseguite le chiamate di costruzione di `build_map` con raccolta in memoria di dimensioni, marker e parametri. Nessun attore UE creato. Per 40 celle prima del cancello, tracciare segmenti finiti verso le sei sorgenti con raggio stretto inferiore a 700 cm. Si includono le scatole delle pareti, degli stipiti, del traverso e del cancello. Si escludono occupanti, arredi, braciere e luci di laboratorio. Griglia 10 cm a mezzo passo, scartando i centri a meno di 42 cm da un ostacolo statico in pianta. È un campionamento geometrico, senza verifica della raggiungibilità o del movimento del personaggio.

| Quota | Campioni | Senza linea diretta A | Senza linea diretta B |
|---|---:|---:|---:|
| Pavimento | 12.505 | 289 | 0 |
| 42 cm | 12.505 | 272 | 0 |
| 90 cm | 12.505 | 242 | 0 |
| 150 cm | 12.505 | 205 | 0 |

Con griglia spostata da 5 a 2 cm, 257 → 0 su 12.180 punti di pavimento. A cancello aperto sugli stessi punti iniziali, 289 → 0. La luce dell'alcova raggiunge 6.196 campioni a terra invece di 3.936, senza perderne nessuno nel campione. Valutare il costo delle ombre anche se il numero di luci, il raggio e l'intensità restano invariati. Il conteggio indica possibilità di luce diretta. Un punto può comunque risultare scuro o ricevere luce indiretta.

Riapertura e controprova indipendente sulle facce triangolate degli oggetti Blender. Identico insieme di punti al suolo coperti da almeno una sorgente. In ciascuna scena due singoli raggi verso `light_checkpoint`, da (1115,395,0) e (1115,605,0), sfiorano uno spigolo. Il test analitico li considera bloccati, quello triangolato li considera liberi. Un'altra luce raggiunge entrambi i punti. Differenza registrata in `proof/readback.txt`.

## Riprese e limiti

Blender 4.3.2 Linux su CPU, quattro thread, Cycles 40 campioni, seme 711, cinque rimbalzi, limite indiretto 2,5, AgX Medium High Contrast EV 0, 900 × 600, sensore orizzontale 36 mm. Le coordinate sono del riferimento Game in cm con origine Blender traslata a (500,500,0). Nella prova si conserva il segno degli assi numerici. Verificare il verso dopo eventuale import.

| Vista | Camera | Mira | Obiettivo |
|---|---|---|---:|
| court | (1500,410,154) | (1500,1100,100) | 19 mm |
| east | (1500,655,153) | (1895,1100,74) | 39 mm |
| approach | (188,485,158) | (500,570,90) | 32 mm |

Le unità fotometriche del generatore non sono dichiarate nel codice. Il laboratorio imposta arbitrariamente ogni punto a 260 W Blender, colore lineare (0,78, 0,86, 1), raggio fisico 3,5 cm. Al decadimento di Cycles si applica il peso max(0, 1 − (d/7 m)⁴)². Il test su una superficie diffusa indipendente a 2, 4, 6, 7,2 e 8 m verifica questa funzione. L'emissione locale del braciere usa la stessa luce aggiuntiva R12 da 43 W. Non trasferire i watt a Unreal. I valori UE letti dal generatore sono 1600 per l'intensità e 700 cm per l'attenuazione.

Su PNG decodificati da sRGB dopo AgX, la mediana della luminanza relativa del pavimento nella vista est passa da 0,00150 a 0,01391. Il fondo dell'alcova perde luce, da 0,12630 a 0,07690. L'approccio cambia poco, da 0,01682 a 0,01717. Le regioni fisse e i percentili sono in `proof/metrics.json`. Le pareti laterali rimangono scure. Il materiale è la pietra neutra del laboratorio, senza arredi di produzione o nemici. Risultato da approvare in movimento, con un monitor e una curva di esposizione di destinazione.

## Consegna a Integrazione

00 confermi quale mappa e versione del motore sono effettive. 18 acquisisca lo stato delle luci della mappa aperta con l'inventario opzionale in sola lettura, confrontando unità, ombre, attenuazione, attori aggiuntivi, trasformazione del piano e posizione dell'alcova. Il controllo Editor è stato provato solo con un simulatore dell'interfaccia. 12 e 17 verifichino le giunte a distanza ravvicinata. 20 confronti le viste A/B nel livello e nella build, con Lumen, ombre e adattamento di esposizione effettivi. Accettare B soltanto se si leggono le due pareti e la sagoma del nemico in schivata, il passaggio resta riconoscibile e l'alcova rimane distinguibile e facoltativa. Rilevare tempi GPU, costo delle ombre e interferenze dei materiali prima dell'adozione. Nessuna verifica UE, modifica a Game o pubblicazione.
