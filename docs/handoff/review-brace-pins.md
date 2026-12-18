# R17 · Appoggio dei perni e dettaglio a distanza

Revisione → 00 Integrazione, 12 Ambiente, 18 Pipeline e 20 QA. Tools `feature/review-brace-pins` da `9eab3b3b23ffcb7d5cae2652459fff3e9b19bb22`, codice `ab7ca7db36a3a8368829770441085ae1a9b61f5d`. File nuovi scripts/review_visual/pin_{form,contact,verify,tests,cameras}.py. Le dipendenze R7, R15 e R16 restano invariate.

**Proposta.** Usare B per la valutazione del telaio di miniera. Mantenere D come prova di dettaglio a distanza. Non aggiungere un livello solo per risparmiare 672 triangoli sul telaio senza riscontro del costo effettivo. Il nuovo file supera il controllo tecnico R7. Restano aperti usura, confronto artistico e prove in motore.

## Difetto osservato

Nel generatore [Tools ca91bf3](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_quarry_threshold_kit.py#L113-L122) i perni hanno quota comune 3,83 m. Le saette sono oblique e irregolari. Sul GLB R16 gli assi dei due perni esterni mancano il legno. Il destro non interseca alcuna delle altre 14 parti e il sinistro interseca solo il bordo della saetta. L'assenza di supporto è visibile nel primo piano. Ogni perno usa 2.072 triangoli. Sono sui quattro perni tutti i 474 triangoli con deformazione UV superiore a 8×.

B mantiene la quota media ed esamina le sezioni a 3,77 e 3,89 m. Centra ogni testa fra le estremità del legno a quella quota e orienta la faccia in base alla pendenza locale. Le teste hanno profilo quadrangolare smussato leggermente irregolare. Le UV seguono la distanza sul fianco e una proiezione piana sulle estremità. I controlli preservano i payload degli altri 11 elementi, le 6 mappe, le trasformazioni, i materiali e il pivot. Le modifiche sono limitate alle quattro mesh dei perni. Nessuna modifica delle pose di gruppo R14 o dei generatori comuni.

## Misure alla reimportazione

| Misura | A, R16 | B, R17 | D, prova distanza |
|---|---:|---:|---:|
| Assi interni al legno | 2/4 | 4/4 | 4/4 |
| Raggi con testa e legno allineati | 865/1.732 | 1.732/1.732 | 1.732/1.732 |
| Campioni centrali con penetrazione nel legno | 434/868 | 868/868 | 868/868 |
| Triangoli per perno | 2.072 | 336 | 168 |
| Triangoli totali | 31.416 | 24.472 | 23.800 |
| Triangoli oltre 8× | 474 | 0 | 0 |
| R7 sul file completo | REVIEW | PASS | PASS |

Le misure sono indipendenti dai dati di costruzione. Per ogni perno il centro si ricava dalla scatola geometrica della mesh reimportata. Una retta lungo Y centrale e 72 direzioni su ciascuno di sei cerchi da 8 a 38 mm verificano che i raggi colpiscano sia il perno sia il legno. Fino a 22 mm si richiede che la parte posteriore entri nella saetta. La profondità minima campionata in B è 22,03 mm. Il controllo BVH sul resto dell'asset conferma intersezioni esclusivamente con la saetta assegnata. I raggi non certificano la continuità fra i campioni. In B lo scarto massimo fra le tangenti archiviate sui perni e quelle ricalcolate è inferiore a 0,003°, senza inversioni del segno. Restano distinti i rilievi R15 sulle tangenti del legno.

## Verifica Cinema

Dodici render Blender 4.3.2 ottenuti da A, B e D reimportati. Camera di dettaglio a 47 mm sul lato destro, vista d'insieme a 18 mm su sensore 36 mm. Luce neutra diffusa e radente specchiate rispetto a R16 per illuminare il lato esaminato. Camera, luci e gestione colore identiche per ogni confronto. Cycles CPU, 1.280 × 720, 48 campioni, seme 216, AgX EV 0. Parametri in renders/cameras.json e low-renders/cameras.json.

La vista orbit usa [GolaCharacter.cpp 52, 59–64](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaCharacter.cpp#L52-L64), braccio da 4,20 m e spalla da 0,60 e 0,70 m. Posizione nominale del giocatore a 2 m dal telaio e campo orizzontale 90° scelti per la prova. Il codice richiama il telaio sui piani 1–10. Rimane da verificare che la Static Mesh effettiva derivi da questo GLB. Nessuna acquisizione UE.

In B il giunto si legge sotto entrambe le luci. Da lontano i perni restano un piccolo accento metallico e il segnale principale è il profilo del varco. Nel primo piano si notano ancora la fibra stilizzata e l'assenza di usura differenziata intorno alla ferramenta. La fonte tecnica da 768 px resta distinta dalla consegna del ramo di destinazione.

**Prova di dettaglio.** D dimezza i campioni del perimetro dei soli perni da 24 a 12. Proiettando i vertici a 1.920 × 1.080 si misura la massima distanza simmetrica fra gli inviluppi convessi pieni delle coppie B e D. La vista orbit dà 0,59–0,77 px per le quattro teste. Nel primo piano sul lato destro lo scarto sale a 10,65–14,27 px. Un avvicinamento obliquo di controllo supera la soglia d'ispezione di 2 px. Questo dato esclude D come sostituto universale. È una misura geometrica proiettata, senza occlusione, illuminazione, antialiasing o transizione temporale. Non definisce la distanza di commutazione.

**Esiti separati.** File statico superato nei controlli elencati. Arte da rivedere. Rig non applicabile. Unreal e prestazioni non eseguiti. Verificare assi, UV e precisione, tangenti ricalcolate o importate, PBR, mip, collisione, camera effettiva e distanza di dettaglio sulle traiettorie in avvicinamento e ritorno. Misurare costo di memoria, GPU e transizione prima di adottare D. Nessun aggiornamento della build congelata o del canone.
