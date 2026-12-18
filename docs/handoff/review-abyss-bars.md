# R25 · Ferro del cancello di abyss_001

Revisione indipendente → Integrazione 00, Ambiente 12, Livelli 17, Pipeline 18 e QA 20. Prova circoscritta al derivato privato R20 B. Branch Tools feature/review-abyss-bars da 15f7719691276415d19b8462683d12399bd8f181, codice 5d1b7a440cf59be59c89006d3d3a9f50de9f07fb. File scripts/review_visual/gate_bars.py, gate_bars_audit.py e gate_bars_blender.py. Parametri aggiuntivi in gate_studs_camera.py e gate_studs_check.py per riutilizzare i controlli R20.

**Decisione proposta.** Conservare B per l'esame ravvicinato se 00 e 12 confermano l'uso del modello. L'effetto da gioco è limitato. Dare precedenza ai personaggi in movimento. Il [generatore Game di riferimento](https://github.com/eidolon-game/eidolon-game/blob/863c0e14770bf5b4361c750bc9a2bda28c209f97/scripts/create_first_descent_floor.py#L156-L168) usa un cubo ridimensionato. La presenza di questa mesh nella mappa effettiva non è confermata. Nessuna modifica alle scene in carico a responsabile ambienti, a canone, gameplay, build o mappa.

## Difetto e correzione

Sul [cancello del lotto 12](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L998-L1047), conservato in R20 con i borchioni corretti, ciascuna sbarra ha otto facce laterali che riusano due sole regioni UV. Due spigoli per sbarra interrompono la ruggine fra facce contigue. La prima prova che concentrava la cucitura sul retro è stata scartata. B mantiene le due facce centrali anteriori, raccorda le altre attorno alla sezione, ripiega le UV sui fianchi e trasla longitudinalmente di sei texel il retro. Ogni fianco assorbe la traslazione in due passi da tre texel. Le sezioni conservano spigoli netti e fra fronte e retro le UV si sovrappongono ancora in parte. Le otto regioni distinte indicano che i quattro vertici UV di ciascuna faccia non coincidono più esattamente con quelli di un'altra. Non sono otto regioni disgiunte. Evitare di usare questo canale come lightmap.

## Verifiche

Il confronto degli spigoli usa le coordinate fisiche dei triangoli. Si ordinano gli estremi per quota, si confrontano le coordinate UV dei due lati e si verifica l'interpolazione affine delle facce. Una differenza oltre 0,001 texel segnala una discontinuità. Per ciascuno dei 56 spigoli si campionano 649 quote in millimetri, da 1.340 a 1.569, da 1.631 a 1.849 e da 1.911 a 2.110, per evitare le traverse e le estremità. Per ogni quota si confrontano sia i due valori coincidenti sullo spigolo sia i due punti posti 0,25 mm all'interno delle facce adiacenti. Sono 36.344 coppie per distanza. La distanza ridotta rispetto al passo della texture isola i salti bruschi. Il controllo riguarda il fusto delle sbarre, escluse le basi e le sommità.

| Misura | A · R20 | B · R25 |
|---|---:|---:|
| Spigoli longitudinali con discontinuità UV su 56 | 14 | 0 |
| Quadrilateri UV distinti per sbarra su 8 | 2 | 8 |
| Scarto medio BC sullo spigolo | 2,098 | 0 |
| Scarto medio ORM sullo spigolo | 4,985 | 0 |
| Scarto medio BC a 0,25 mm | 2,460 | 0,690 |
| Scarto medio ORM a 0,25 mm | 5,702 | 1,398 |
| Scarto medio della normale codificata a 0,25 mm | 3,701 | 1,586 |
| Triangoli / materiali / immagini | 6.600 / 3 / 9 | 6.600 / 3 / 9 |
| Byte del GLB | 1.029.532 | 1.029.532 |

Gli scarti sono differenze assolute medie fra le tre componenti codificate su 255, con lettura bilineare delle texture 512 × 512 al livello pieno. La normale codificata misura la continuità dei campioni, prima della conversione nello spazio della scena. Le normali geometriche cambiano fra le facce dell'ottagono. Le variazioni di luminosità lungo gli spigoli dipendono anche da quella forma.

Il confronto binario verifica che soltanto il flusso UV e il segno delle tangenti del ferro possano variare, limitatamente ai 224 vertici laterali. Cambiano 154 coppie UV e 56 segni. Invariati posizione, indici, normali, direzione delle tangenti, metadati, immagini, legno, pietra e borchioni. R7 superato su entrambi i GLB. Otto controprove respinte, incluse una cucitura sul retro, la versione senza correzioni, un segno alterato e modifiche ai dati protetti. Vedere proof/audit.json.

Dopo reimportazione Blender, MikkTSpace concorda su tutti i 19.800 segni in entrambe le versioni. Scarto massimo della direzione 0,000586 per eccesso. Tra GLB e FBX di B, UV coincidenti e scarto massimo per componente della posizione inferiore a 0,0004 mm. Il solo UCX conserva le 12 facce e gli 8 vertici entro 0,0004 mm. Le dieci teste di R20 restano in sede nei 7.170 campioni di ciascuna lettura. Vedere proof/tbn.json e proof/contact.json.

## Confronti Cinema

Sedici render da GLB reimportati in Blender 4.3.2, Cycles CPU, 960 × 540, 48 campioni, seme 2001, AgX Medium High Contrast ed esposizione zero. Sensore 36 mm orizzontale. A e B usano le stesse impostazioni per ogni coppia. Pannello diffuso a (−0,38, −1,62, 2,70) da 210 W e 1,45 m oppure radente a (−1,38, −0,31, 1,28) da 153 W e 0,39 m. Mira (0,23, −0,04, 0,75). Riempimento comune a (1,02, −1,05, 2) da 70 W e 1,35 m verso (0,20, 0, 0,75). Nella sola vista posteriore si inverte il segno di Y per le luci e le loro mire. Coordinate in metri.

| Vista | Camera → mira | Ottica |
|---|---|---:|
| Fronte obliquo | (0,195, −0,271, 1,714) → (0, 0, 1,668) | 48 mm |
| Fianco tecnico fra le sbarre | (0,131, −0,029, 1,689) → (0, 0, 1,689) | 32 mm |
| Retro | (−0,195, 0,271, 1,714) → (0, 0, 1,668) | 48 mm |
| Gioco simulato | (0,23, −2,58, 1,56) → (0, 0, 1,20) | 18 mm, 90° |

La tavola mostra sei coppie. I sedici PNG sono in renders. Nella vista obliqua la variazione della ruggine segue lo spigolo destro senza il salto della vecchia proiezione. Ingrandendo il fianco si vedono la bassa definizione della trama e le facce dell'ottagono. Le due viste di gioco A coincidono pixel per pixel con le viste B di R20. Fra A e B, 875 pixel in diffusa e 846 in radente su 518.400 variano oltre otto livelli su 255 in almeno un canale. Questa misura descrive l'estensione dell'effetto. La qualità artistica generale resta da valutare. Oggetto statico, nessun rig o clip aggiunti.

**Da verificare in UE.** Confermare prima modello, proprietà e diritti, scala e orientamento nel vano. Provare la normal map e il canale verde, ORM collegato esplicitamente, filtraggio, luci di scena, mip, LOD, stabilità in movimento, ombre, collisione, stato del cancello, percorso, navmesh e costo. Nessuna verifica Unreal eseguita. Nessun uso nella demo web, acquisto, invio a terzi o pubblicazione.

## Provenienza e hash

Originale procedurale di Eidolon del lotto 12 secondo il README, revisione R20 B come controllo. File SM_Abyss001_CombatGate nelle sottocartelle models di input e candidate.

| File | SHA-256 |
|---|---|
| A · GLB | 6b52991fef78301b0e6abeca652bd20c3a2d27f328fd45a56cd6d0fbebc25631 |
| A · FBX | 92d9b6201510ba9005f6d989488418bf3f2b9db6a22c36872d28abb7f440bb28 |
| B · GLB | b9423c4a3e81683408c172396a37a74ce415f67c656a326de9880ea0f57ec588 |
| B · FBX | fd4e87afca9c4ac49b9a94b623246d374ae3aafd6aa669a3180a26f931e64baa |
