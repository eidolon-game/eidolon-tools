# R4 · Revisione → 11 creature, 14 animazione, 17 livelli, 18 pipeline, 20 QA e 00

Studio offline sul recupero dello Strisciante dopo un affondo. Ramo locale Tools feature/review-crawler-sight. Codice adc2610c6133d63b8bee10d95abe912ba5222e92 da integration/studio b0b03fccc9dc76cc0334e08ba75d9e24e3578315. Solo nuovo scripts/review_visual/crawler_sight.py e questo handoff. Nessuna PR o prenotazione remota. Coordinare D012 prima di adottare.

## Ingressi e riproduzione

Usare un checkout Game studio/cloud-foundation a 863c0e14770bf5b4361c750bc9a2bda28c209f97. MODEL è il GLB statico di R1 a SHA-256 677f7967fb815fdc9b70968380e167d124900d8b6985b0104f4028c8e21f208e, disponibile in first/CatacombCrawler.glb del pacchetto R1–R3. R2 non è richiesta. OUT deve essere una directory nuova esterna a Git e agli ingressi. Dal checkout Tools con la patch applicata, Blender 4.3.2 Linux x86_64.

```sh
blender -b --factory-startup --python-exit-code 1 -t 4 -P scripts/review_visual/crawler_sight.py -- "$GAME" "$MODEL" "$OUT" --render
```

Omettere --render per le sole misure. Accettare solo uscita 0 con sight.json e pose-deltas.json. La prova richiama build_shell dal generatore Game sul JSON di abyss_001 e reimporta il GLB in memoria. Mantiene l'ancora mondo (1500,500,0), appoggio corretto di −1 cm, camera relativa (−350,45,60) sul cubo 65 × 65 × 160 centrato a Z 96. FOV orizzontale di prova 90°, 960 × 540. Cycles AgX 32 campioni e luci diagnostiche identiche. Le maschere contano i primi triangoli visibili del materiale Exposed throat a centro pixel. La luce non determina i conteggi.

## Contratto di posa

- Fotogrammi statici distinti del recupero. Nessun inseguimento dopo la presa del bersaglio. Per le prove recovery, il riferimento iniziale è la direzione del giocatore al momento della presa. Per drift la direzione è bloccata sull'asse e si sposta solo il giocatore. La baseline ripete l'asse originale del rapporto.
- 220, 240 e 260 cm. Ruotare il corpo attorno all'origine di +23° su Z Blender. A 140 cm provare invece +46°. Per la zampa anteriore lato −1 usare la spalla originale, rotazioni Z −4° e Y −9°, azimut aggiuntivo dell'ulna −40°, lunghezze rigide e quota della caviglia costante. Mandibole aperte di 8° ciascuna con i denti inferiori solidali. Perni da scripts/creatures/make_catacomb_crawler.py, righe 108–132, Tools fbe3975. Questa configurazione è un obiettivo per il rig.
- pose-deltas.json contiene matrici 4×4 in metri per nome mesh al centro, convenzione Blender, righe e vettori colonna. Per il GLB in appoggio, M finale = T(centro) × delta × T(−centro) × M riposo. 260 rappresenta anche 220 e 240. Convertire esplicitamente assi e unità per UE. Evitare di interpolare gli estremi come animazione. Il cambio d'appoggio richiede una fase di passo.

## Verificato

71 casi. 26 controlli di riferimento inclusi gli otto del rapporto, 20 recuperi, tre prove di una posa scartata, 21 spostamenti da −10 a +10 cm dopo la presa a 140 cm e una controprova senza apertura. Criteri locali esplorativi nelle pose candidate e drift: almeno 500 pixel, 40% dell'area visibile a creatura isolata nella stessa posa, regione connessa di almeno 150 pixel, zero intersezioni tra triangoli con cubo e muri, margine prudenziale della capsula di almeno 3 cm. Il margine campiona l'asse a passi ≤1 cm, sottrae raggio 42 e mezzo passo. La sonda camera da 12 cm è un'ipotesi di verifica.

Casi frontali a 140 e 260 cm, prima un pixel ciascuno. Dopo 792/1461 e 602/745. A 220 e 240 cm 696/867 e 639/790. La prima soluzione vicina a 45° urtava il cubo a −10 cm. Con la correzione, zero intersezioni nei 21 campioni. Al margine +10 cm la gola passa da 546/1407 con mandibole chiuse a 586/1447 con apertura. Il minimo 40,5% è vicino alla soglia. L'altezza degli appoggi è conservata agli estremi, nessuna nuova coppia di superfici intersecanti nei gruppi controllati.

## Non provato e passaggio di competenza

La sfera del prototipo, le portate, i trigger e le hitbox restano invariati. La gola è un materiale del modello, nessun nuovo bersaglio di danno è stato introdotto. La prova non convalida la fase di affondo, il movimento fra gli estremi, l'assenza di scivolamento, l'illuminazione finale, la lettura percettiva o Unreal. I casi fuori asse a ±100 cm restano controlli, compresa la visuale bloccata dalla parete a 260/+100. Richiedere a 11/14 posa e passo con i sei appoggi, a 17/20 acquisizioni con spring arm, Kael equipaggiato e due nemici, a 18 la base tangente importata, a 00 la valutazione prima di qualsiasi integrazione.
