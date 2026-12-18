# R8 · Pilastro delle catacombe · Revisione → 12, 18, QA 20 e integrazione 00

Candidato privato da provare in una cartella isolata. Tools feature/review-pier-tangents, codice c8975a21668dcc725916ebb987b9af11852fadee su R7 b5df1ae765dbb5470dc15ed8df464d2826b3c13a. Tre aggiunte in scripts/review_visual (pier_tangents.py, pier_blender.py e pier_tests.py) e questo documento. Nessun intervento nel kit, nei suoi generatori, nel gioco o nella demo web.

## Perché

Sul solo env_asset_catacomb_pier di Tools #5 a 31edb07e086fd7ca18e1d6ac344083bae986bdbb, le tre primitive hanno NORMAL, TEXCOORD_0 e materiale pietra con normalTexture su UV0, ma nessun TANGENT. L'attributo è opzionale in glTF 2.0. A lascia ricostruire la base al consumatore. B fornisce un riferimento esplicito per confrontare i percorsi di importazione. La prova non dimostra difetti visibili in gioco.

| SHA-256 | File |
| --- | --- |
| ff0a866560bdc8ec97e1293a837f722f06f30327e11c6e02f04c11a2873cf82c | A · input/catacomb_pier.glb |
| 8a26a869008b6a8e6a9b2667bfea35ab837f94fc7dd11ee6899c3c5f5197c11e | B · output/catacomb_pier_tangent.glb |
| 2bf84fceb56231084dddde892f594f490351d18376eed5db989a8aedfeaae5d5 | input/manifest.json di 12, integrale, viene letto solo il record del pilastro |
| ebedd0cf0a1a8bfe9a8ed40606f10e7cf3e835fd1f8b8ce9a35cc4a783d04508 | input/catacomb_pier_collision.glb separato, solo riferimento per l'import |

## Replica

Linux, CPU AMD EPYC 9V45, Python 3.12 senza -O, NumPy 2.3.5, Pillow 13.0.0 e Blender 4.3.2 in PATH. Da Tools con le patch 11 e 13 o dalla copia offline del pacchetto. CLOUD indica Tools fbe3975cad233f2cd7542de212f8f8d72f51c528 in sola lettura con i tre helper in scripts/assets verificati per hash. KIT indica input del pacchetto. OUT deve essere un percorso assoluto nuovo esterno ai checkout e agli ingressi.

```sh
python3 -B scripts/review_visual/pier_tangents.py "$CLOUD" "$KIT" "$OUT" --blender
python3 -B scripts/review_visual/pier_tests.py "$CLOUD" "$KIT" --blender
```

Attesi due codici 0 e sei test riusciti. Senza --blender il primo comando rigenera il file e il gate, il secondo salta il controllo negativo Blender. Richiedere gate.json e blender/check.json per la prova completa. R7 inspect viene chiamato su A e B. Il gate dell'intero lotto vincola gli originali per SHA e rimane invariato. Non sostituire file nel kit.

## Risultato e limiti

- R7 REVIEW (TANGENTS_PENDING, 0/3) → PASS offline (3/3). Stessi 36 triangoli, 80 × 80 × 300 cm, pivot e trasformazioni, indici, normali, UV, materiale e tre immagini 128². Densità P05/50/95 pari a 37,65 / 78,38 / 117,58 texel/m e stiramento massimo 6 invariati. Nessuna UV collassata.
- Restano identici i primi 74 876 byte BIN e l'intero JSON esclusi la lunghezza del buffer e i riferimenti aggiunti con vista e accessor. Le tre parti hanno basi identiche nello stesso ordine. Condividono quindi un unico VEC4 FLOAT da 36 elementi, 576 byte BIN aggiunti, 736 byte GLB complessivi in più.
- Solo per questi triangoli piani con UV rettangolari e vertici separati. U determina la tangente proiettata sul piano della normale. Per il segno si usa la derivata lungo V di Blender (1 − V del GLB). B = w (N × T). Su ciascuna parte 18 segni positivi e 18 negativi. Nessuna modifica all'immagine della normal map. Vietare l'estensione automatica a normali smussate, isole oblique o indici condivisi. Per altri modelli usare una pipeline MikkTSpace verificata.
- Controlli negativi su UV collassate, quasi singolari e non finite, faccia degenere, normali discordi, indici ripetuti, dati alterati e tangenti preesistenti. Prove con UV specchiate su entrambi gli assi separatamente. Un segno w o una direzione invertiti superano R7 da soli e vengono respinti da R8. Anche il controllo Blender indipendente respinge w invertito.
- Il lettore indipendente del GLB confronta T, B e w con calc_tangents dopo importazione di A e B, associando i 108 angoli per nome, posizione, normale e UV con arrotondamento a cinque decimali. Errore vettoriale massimo 1,80 × 10⁻⁷, limite 10⁻⁵. Nessun segno discordante. Rispetto alla riesportazione temporanea di A con tangenti native, errore zero.
- Inquadrature d'insieme e capitello in pier_blender.py, sensore 36 mm, obiettivi 35 e 48 mm, due luci area 240 e 120 W, Cycles CPU 24 campioni, seed 808, AgX EV 0. Differenza A/B di 0 pixel RGB in entrambe le immagini. Blender può ricalcolare la base. Il confronto misura la parità in questo banco. Densità, stiramento e qualità artistica rimangono quelli del prototipo.

## Da decidere con 00

12 confermi la versione del pilastro. 18 e 20 importino A e B in cartelle distinte sulla versione UE scelta da 00, annotando versione, importatore e opzioni effettivamente disponibili. Confrontare A con ricalcolo MikkTSpace, B con import di normali e tangenti e B con ricalcolo. Se l'importatore ignora TANGENT, registrarlo esplicitamente. Controllare base delle facce specchiate, canale verde e compressione della normal map, UV0, sezioni e scale, pivot, collisione separata da associare anche con il nome derivato. Cercare discontinuità muovendo una luce radente. Verificare i vettori importati oltre ai fotogrammi. Scegliere con 00 la convenzione da adottare solo dopo questa prova. Nessun collaudo Unreal, approvazione artistica, licenza web o autorizzazione a pubblicare.
