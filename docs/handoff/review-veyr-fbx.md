# R11 · Casa Veyr | coppia FBX e passaggio a porta aperta

Revisione visiva → 00 Integrazione, 12 asset, 14 animazione, 17 ambienti, 18 motore, 20 QA. Prova privata del 18 dicembre 2026. Nessuna modifica a mappa, gameplay, collisioni nel progetto, sorgenti del reparto 12 o materiale canonico.

## Decisione proposta

Provare insieme i due FBX in una cartella di importazione isolata, alla scala originale. Conservare il cardine di R10 B e verificare la battuta a gradino R11. Non sovrascrivere il ripiego dell'unione o il cancello di abyss_001. Le sovrapposizioni riguardano i volumi geometrici dichiarati nel file. L'effetto in gioco dipende dal comportamento degli attori e dai canali di collisione.

## Base, dipendenze e file

- Tools `feature/review-veyr-fbx`, codice `4c4a65e59df64ca9218c86709473334a4232d015` da `integration/studio` `b0b03fccc9dc76cc0334e08ba75d9e24e3578315`. Nuovi `scripts/review_visual/veyr_fbx.py`, `veyr_fbx_passage.py`, `veyr_fbx_camera.py` e questo file.
- A proviene da Tools `ca91bf3157a60269257b1b6ff4427877197b3923`, `previews/first-descent/props/{models,textures}`. Vedere anche `environment/build_first_descent_props.py` righe 923–993. B usa i due GLB meccanici di R10 `d8f1ff11dc2229faa0f2bbbab76442db9679adbe`. Le 15 mappe JPEG del produttore coincidono byte per byte con quelle dei GLB. Nessun materiale C.
- Nel kit privato `Eidolon-R11-Veyr-FBX.zip` i file sorgente sono in `input`, i candidati in `candidate`, i controlli in `offline` e `proof`. I due helper di ripresa R10 vengono inclusi. Nessun asset binario nella patch. Prima dell'uso verificare `SHA256SUMS`. Stesse basi e stessi nomi interni fra A e B, usare cartelle separate.
- SHA-256 `candidate/models/SM_Veyr_HouseDoor_Frame.fbx` = `0949d892b727b53b0bf5621d40548c84a8cdd40672cb22694eed47d165929ffe`.
- SHA-256 `candidate/models/SM_Veyr_HouseDoor_Leaf.fbx` = `7ef03618a09a85bb19c549fbf1b44ca9514c172cd5389a0dbe4073ded503bd96`.
- SHA-256 `candidate/report.json` = `29b3b6b113caecf5bbb22e6d31436645f5b769e986f4edf8ace2240ee843f657`. Un nuovo export può cambiare i metadati binari. Confrontare i dati reimportati.

## Riscontro in Blender 4.3.2 Linux

Il produttore definisce due spalle a ±60 cm per tutta la profondità. L'anta chiusa occupa ±62,8 cm. In A la sovrapposizione laterale è di 28 mm per lato. In B ogni spalla è divisa in un volume frontale fino a ±63,5 cm e una battuta posteriore fino a ±60 cm. La parte frontale termina a Y −2,1 cm e la battuta parte a −2 cm. I lati terminano a Z 225,9 cm. Il traverso comincia a 226 cm. I distacchi di 1 mm fra volumi sono da verificare dopo la preparazione della collisione in Unreal. I volumi di traverso e anta restano quelli di 12. Il modello semplice tralascia soglia, battuta superiore e dettagli del chiavistello. La luce nominale sopra soglia è 220 cm.

| Misura sui volumi UCX | A | B |
|---|---:|---:|
| Convessi telaio + anta | 3 + 1 | 5 + 1 |
| Sovrapposizioni per assi separatori, 0°…−90°, passo 0,1° | 901/901 | 0/901 |
| Verifica indipendente delle superfici dei parallelepipedi, passo 1° | 91/91 | 0/91 |
| Distanza con segno sugli assi a −4,4° | −31,781 mm | +3,219 mm |
| A −90° | −12 mm | +5 mm |

Asse locale in metri (−0,640, −0,128, 0), rotazione Z verso −Y. I valori negativi esprimono la compenetrazione lungo un asse separatore. A porta chiusa il gioco laterale di B è 7 mm. Il minimo globale in quella posa è invece 5 mm sotto il traverso. Fra campioni si sottrae al minimo misurato lo spostamento massimo di ogni vertice a 0,05° di rotazione. Rimangono almeno 2,108 mm fra gli ingombri ideali durante l'apertura. A +5° in senso inverso la battuta continua a intercettare l'anta. La prova BVH ricostruisce superfici triangolate dagli stessi spigoli UCX letti nei file. Non simula Chaos.

**Passaggio a −90°.** In pianta, per un tragitto parallelo a Y, i soli UCX lasciano X da −54,20 a +60 cm. A X −15 cm una capsula di raggio 42 cm penetra di 2,8 cm. A +15 cm restano 3 cm. La fascia X +3 ±10 cm lascia almeno 5 cm solo sugli UCX. Ispezionando i triangoli visibili, il chiavistello arriva a X −51,20 cm, la battuta opposta a +59,69 cm. Il passaggio rettilineo utile è quindi 110,89 cm e la fascia precedente lascia solo 2,2 cm sul lato dell'anta. Per il test con personaggio usare **X +4 ±8 cm** rispetto al centro del telaio locale. Restano almeno 5,2 cm per lato anche rispetto al legno. Il controllo esamina una sezione a Z 106 cm e l'inviluppo conservativo fra 4 e 196 cm, con raggio 42 cm costante. La soglia alta circa 3 cm è esclusa, il riferimento è la capsula alta 192 cm della campagna Game `863c0e1`. A e B hanno lo stesso passaggio visivo. Questa fascia riguarda il transito a porta già aperta, senza modificare il punto di attesa R10. Non è una prova di aderenza a terra, abiti, camera o navigazione.

## Immagine e materiali

- 5.292 e 3.304 triangoli visibili, asse e scala verificati alla riapertura. Errore massimo per componente delle posizioni inferiore a 0,001 mm rispetto ai GLB B, UV0 invariate, scarto fra vettori normali inferiore a 0,000582. Canali FBX per tangenti e bitangenti finiti. Nessuna deduzione sul loro trattamento da parte dell'importatore UE.
- `renders/A.png` mostra il lotto 12, `B.png` i nuovi FBX, `control.png` i GLB B di R10. UCX nascosti. La differenza visibile deriva dal ferro rifatto in R10. L'intervento R11 riguarda gli ingombri e il trasferimento in FBX.
- Anta −38°, camera in metri (−0,484, −0,407, 2,012), mira (−0,634, −0,135, 1,91), sensore orizzontale 36 mm, obiettivo 65 mm. Cycles CPU 1080 × 720, 32 campioni, seme 711, AgX Medium High Contrast, esposizione 0. Quattro luci area da 170, 110, 105 e 3 W con posizioni, orientamenti, colori e dimensioni fissati in `veyr_fbx_camera.py`. Mappe ricollegate esplicitamente nei tre casi, BC sRGB, N +Y lineare, ORM lineare G rugosità e B metallo. AO non usata nel confronto.
- Differenza assoluta media per canale in RGB 8 bit fra B e controllo di 0,0129 su 255. In 66 pixel su 777.600 almeno un canale differisce di oltre 8 livelli. Dati validi per questo dettaglio, questa macchina e questo cablaggio.

## Prove e adozione

Dalla radice del kit, con Blender 4.3.2 e una cartella esterna nuova per ogni generazione.

```sh
sha256sum --quiet -c SHA256SUMS
blender -b --factory-startup --python-exit-code 1 -t 4 -P offline/veyr_fbx.py -- input candidate --verify
blender -b --factory-startup --python-exit-code 1 -t 4 -P offline/veyr_fbx_passage.py -- .
python3 proof/test_rejection.py
work=$(mktemp -d)
blender -b --factory-startup --python-exit-code 1 -t 4 -P offline/veyr_fbx.py -- input "$work/rebuilt"
cmp candidate/report.json "$work/rebuilt/report.json"
blender -b --factory-startup --python-exit-code 1 -t 4 -P offline/veyr_fbx_camera.py -- . "$work/renders"
python3 proof/compare.py "$work/renders"
```

Le prove negative ripristinano il vecchio telaio o tolgono la mappa ORM della ceramica in copie temporanee. La verifica deve rifiutare entrambi i casi. La misura delle immagini richiede NumPy e Pillow. La verifica esatta del JSON è per la versione Blender usata. In caso di ambiente diverso confrontare le misure e segnalare lo scarto.

00 confermi la base effettiva e la versione del motore. 12 e 18 importino separatamente telaio e anta a scala 1, collisione automatica disattivata, un convesso per UCX. Controllare nomi, asse, verso, numero di convessi dopo import e confezionamento. Portare normali e tangenti, verificare il verde delle normali OpenGL dopo conversione ed evitare una doppia inversione. ORM senza sRGB, R occlusione, G rugosità, B metallo. Verificare UV luce e ombre. 14, 17 e 20 ripetano apertura e ritorno, arresto, scorrimento della capsula, soglia e navmesh, sia nel livello salvato sia nella build di destinazione. Annotare collisione effettiva fra componenti, margini dopo cottura, camera, giocatore e costo sul dispositivo. Nessun collaudo Unreal eseguito. Nessun riuso nella demo web.
