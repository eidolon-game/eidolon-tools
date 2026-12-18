# R28 · La fascia del filamento di MortarLeech

**Revisione indipendente → integrazione 00, creature 11, animazione 14, pipeline 18 e QA 20.** Ramo locale Tools feature/review-leech-band sopra R27, base 6f863d2613b34f0454f35e0fce405c7333d61bdd, codice d804e176e5027228b2d8a9b881112d06ab8dd1bc. File scripts/review_visual/leech_band.py, leech_band_arc.py, leech_band_camera.py, leech_band_contact.py e leech_band_tests.py. Il kit riusa le misure e i riferimenti di R27. Nessuna modifica al generatore di produzione, al rig o alla mappa comune.

**Proposta.** Esaminare D se la fascia deve restare leggibile nell'avanzamento della creatura. Il [prototipo del progetto](https://github.com/eidolon-game/eidolon-tools/blob/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/catacombs/README.md#L38) suggerisce la sala dei pilastri. L'ipotesi ambientale per le Cripte di Sale è un animale fissato a una commessura, che protende il collare e allarga l'uncino per scoprire il filamento, poi lo protegge ritraendosi. L'ancoraggio limita l'escursione. 00 e 11 confermino punto di appoggio, scala del rifugio, comportamento e collocazione. ASSET §0 e ROADMAP F1-3 a b867c0e assegnano la fauna minore delle Cripte 1–10 al gruppo della direzione. Nessuna assegnazione implicita alla prima stanza, regola di danno, modifica agli attributi o prova giocabile.

## Riscontro sulla stessa animazione

Nel controllo B, al frame 60 e al 70 il primo oggetto incontrato dal raggio verso il centro della fascia è la curva dell'uncino 3. La sola rotazione laterale C di −13° risolve quei due campioni ma lascia 14 occlusioni in 231 viste campionate. C è scartata. L'apertura D di 37° attorno all'asse X locale dell'uncino anteriore è più contenuta di una seconda apertura esplorata a 48° e libera il segnale nelle 231 prove. Nessun aumento dell'emissione, nessun cambio di camera o modifica della fascia per ottenere il risultato.

Il GLB D cambia solo 44 chiavi di rotazione di Hook_03, fotogrammi 44–87. La funzione di raccordo è quintica con la massima apertura aggiunta dal 60 al 70 inclusi. Salto angolare massimo campionato dell'osso 3,10° per frame. Stessi 12 giunti e pesi, 122.180 triangoli, 6 materiali, 9 immagini, durata e curve restanti. Restano fermi i 6.461 vertici di ancoraggio. Lo spostamento del filamento dal riposo raggiunge 891,039 mm in entrambi gli export.

| Misura sul modello reimportato | B, R27 | D, R28 |
|---|---:|---:|
| Pixel visibili frontalmente al 60, 65 e 70 | 0 / 361 / 2 | 439 / 628 / 344 |
| Minimo sulle due oblique nella finestra, per lato | 474 / 429 | 474 / 429 |
| Occlusioni complete su 21 angoli × 11 pose | 15 / 231 | 0 / 231 |
| Minimo sull'arco | 0 px | 189 px |
| Occlusioni frontali sul ciclo intero, con chiave di chiusura | 45 / 145 | 41 / 145 |
| Occlusioni totali su ciascuna obliqua, ciclo intero | 0 / 145 | 0 / 145 |
| Estremo in avanti lungo −Y in Blender | 1,040437 m | 1,083914 m |

**Lettura.** Fotogrammi 60–70 scelti per la prova dal lotto R27. Raggi per centro pixel a 1.920 × 1.080 senza antialiasing. Occhio a 1,56 m, raggio orizzontale 2,97 m, azimut da −30° a +30° ogni 3°, obiettivo 18 mm su sensore orizzontale 36 mm. Mira (0, −0,055, 1,18) m. La copertura è la superficie visibile divisa per quella della fascia isolata alla stessa posa. Richiamo locale a 100 pixel, area equivalente a circa 10 × 10 pixel a 1080p, e al 25% per evitare di promuovere un lembo esposto. Minimo relativo di D pari al 32,47%. La proiezione può comunque diventare sottile e confondersi col collare. Restano da verificare contrasto, riconoscibilità in movimento e altre direzioni. I risultati riguardano i campioni indicati, senza garanzia tra un campione e il successivo.

**Immagini.** Il filmato a 24 fps affianca B a sinistra e D a destra, ritaglio temporale 36–95, due secondi e mezzo a velocità reale. Stessa posizione frontale e obiettivo di dettaglio a 42 mm, luce da diffusa a radente. Un secondo gruppo di immagini statiche mantiene la camera di controllo a 18 mm e le due oblique di R27. I file setup.json riportano fari, pose e campioni. I fotogrammi grandi della tavola sono dettagli, i conteggi sono sulla vista a 18 mm. I materiali restano leggibili alla luce, gli uncini sono ancora molto regolari. Rivedere i riflessi e la connessione del fusto.

**Contatto e limiti.** Su 145 pose per ogni file la base dell'uncino rimane inserita nella cerniera, nel collare e nel mantello. È un'intersezione prossimale già presente nel controllo, da valutare artisticamente. Nessun contatto fra curva o punta e i quattro gruppi di collare, mantello e alloggiamento controllati. Nessun incrocio fra i gruppi mobili degli uncini e il filamento. Verifica BVH su triangoli valutati, senza prova continua o certificazione di assenza di autocollisioni. L'escursione in avanti cresce di 43,477 mm. 00 e 20 devono verificare il margine da parete, capsula e camera nella scena autorizzata. Gli otto appoggi restano a +1 mm sul piano del test, con parte della base infissa. Provare traslazione −1 mm se il piano effettivo è Z zero.

## Tracciabilità

| Dato | SHA-256 |
|---|---|
| Originale statico [del progetto](https://github.com/eidolon-game/eidolon-tools/tree/fbe3975cad233f2cd7542de212f8f8d72f51c528/previews/art-fidelity/catacombs/MortarLeech) | 796479daf1aa1851e56342843f786e3694f48df3945066c6a07068d003382880 |
| inputs/MortarLeech_R27.glb B | a2224d2a236a670d53dd4da72f54414396353c42f35289f3f46d8feb4c0ae149 |
| MortarLeech_R28D.glb | 8af56d47a8f41a92d46ea12cca4cf5e9a2339179c546656a65e63b0ed11e0610 |
| transfer/MortarLeech.fbx D | 8d7ac0bc050265b2185b18378c887b166f98f4b3e74aef1eaa27b5d45458d438 |

**Stato.** File e controlli locali superati. Sono compresi nove casi negativi e i test R27 di geometria e materiali riusati sul derivato. Khronos 2.0.0-dev.3.10 senza errori, avvisi o note. Blender 4.3.2 Linux Cycles su AMD EPYC 9V45. Scarto FBX dal GLB massimo 0,001853 mm, UV invariate, materiali da ricostruire usando transfer/PBR.json. Origine interna dichiarata dalla galleria di progetto. Confermare il registro diritti prima di distribuire. Zero spese. Arte e utilizzo in gioco da rivedere. Unreal, import, collisione, logica, ombre, LOD, luce di scena, memoria e tempi CPU/GPU non eseguiti. Nessun invio esterno o modifica a canone, scene del responsabile ambienti o build.
