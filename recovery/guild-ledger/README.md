# S05 · Registro aperto della Gilda

Checkpoint dei sorgenti originali e delle misure aggregate. Modelli e tavole restano esclusi.

**Stato tecnico — pronto per verifica in Unreal**. Solo prova interna su copia UE 5.6, subordinata a revisione visiva. Nessuno stato di adozione. Prima di autorizzare un import, mostrare le tavole alla Revisione visiva e confrontarle con il riferimento Cinema originale. Nessun runtime, integrazione, pubblicazione o modifica del candidato Win64.

## Cosa si recupera

Il gesto di registrarsi deve rimanere leggibile sul banco lasciando separati oggetto e ancoraggio. La Gola riprendeva il materiale di Eidolon. Il banco A/B è quello vero di Tools e serve soltanto al confronto. Il modello **A** è il registro di Tools. Il **B** è una nuova costruzione originale. L indica la sua variante a distanza. Sono tre viste di verifica dello stesso soggetto, non un kit di altri oggetti.

Le pagine di A sono due blocchi a taglio piatto con righe uniformi. L’ispezione conta 24 spigoli non manifold dopo saldatura di controllo a 0,1 µm. B ha otto fascicoli per lato, curvatura diversa alla piega e agli angoli, inchiostro irregolare, colonne, bordatura, usura e aloni. Quaderno in cuoio, ferri d’angolo rivettati e nastro tessuto con fili liberi. Segni grafici privi di lettura canonica, nessun nome, evento, simbolo di quest o ID aggiunto. Il nastro è statico. Non ci sono pagine da animare in questo lotto.

### Criterio visivo

Sotto luce chiara si distinguono fogli, segni d’uso, trama e margini. La luce radente mette in rilievo i fascicoli e differenzia cuoio e metallo. In terza persona si leggono apertura, posto libero per la registrazione e segnalibro. Non ci si aspetta che i singoli segni siano decifrabili. Le viste ravvicinate mostrano anche i limiti del modello, fra cui l’andamento ancora regolare dei tagli e la ripetizione di alcuni tratti. La verifica della parità con Rattoppo Cinema resta aperta. Qui sono stati applicati i criteri trasmessi, senza accesso diretto ai pixel o al GLB Cinema.

## Verifiche e budget locali

| Prova | Esito offline |
|---|---|
| Formati | GLB con texture incorporate e FBX 7400 di geometria con un solo slot. Le tre PNG esterne vanno collegate per FBX. Un solo nodo mesh in ciascun GLB. |
| Ingombro B | 49,800 × 36,619 × 3,509 cm, compresa la frangia. Centro della coperta a quota zero, lettore a −Y, Z alto nel banco Blender. |
| LOD1 | 49,800 × 36,200 × 3,494 cm, pivot invariato. Due fascicoli per lato. Rimuove fili, borchie e piccoli rilievi. 1.960 triangoli, riduzione 87,5% rispetto ai 15.680 del primo piano. |
| Costo geometrico | TP propone 25.000 triangoli. Limiti locali di prova 16.000 e 2.400. La proposta di riferimento per piccoli oggetti sotto 5.000 è rispettata solo dal LOD1. Nessun budget di produzione o cambio LOD automatico imposto. |
| Geometria | Triangoli finiti, area positiva, nessuna faccia con gli stessi tre indici, zero bordi non manifold o incoerenti dopo saldatura diagnostica su entrambi i formati. Scarto massimo bidirezionale GLB/FBX sotto 0,000032 mm sui vertici. Le parti sovrapposte della legatura non sono un singolo solido booleano. |
| UV e normali | UV0 contenute in (0,1) e area UV positiva in valore assoluto. Riuso intenzionale delle fasce e degli strati interni. Base tangente ortogonale, segni coerenti con UV glTF. Verificati i vettori memorizzati nei due FBX, anche con normali indicizzate. Nessuna UV1 per illuminazione precalcolata. |
| PBR | BC sRGB, N tangente +Y, ORM lineare con R occlusione, G rugosità, B metallo. Tre PNG 2048² condivise fra i livelli. Byte incorporati confrontati con le mappe originali. Circa 36 MiB RGB8 senza mip o compressione per una copia delle tre mappe, non una misura GPU. |
| Collisione | Oggetto statico decorativo senza UCX, corpo fisico o trigger. Banco e attore di interazione separati. Nessuna collisione automatica prevista sul registro. Una richiesta di raccoglierlo o sfogliarlo richiede una nuova decisione. |
| Immagini | Cycles CPU 4 thread, 44 campioni, seme 1505, AgX Medium High Contrast, −0,68 EV, nessun denoising. 12 immagini A/B di insieme e dettagli, 6 di distanza A/B/L, 3 di appoggio, tutte sui GLB riletti. [Camere e luci](proof/cameras.json). |
| Distanza | Braccio 3,50 m e offset laterale/verticale 45/60 cm da GC EidolonCharacter.cpp 34–52. Scelti pitch 19° e campo orizzontale 90°. L’errore RGB medio assoluto B/LOD1 nell’area del registro è 1,27 e 1,34 su 255 nelle due luci. Misura di fotogrammi fissi, non un test di transizione. |
| Vincoli | Shader di scena, mips, ombre, UV luce, Lumen, costo, clipping animato, navigazione e collisioni UE richiedono ancora prove. Se il nastro scintilla o la lettura peggiora, sospendere l’adozione. |

## Perché misurare anche la posa

[La Gola, 13d552c](https://github.com/eidolon-game/gola/blob/13d552c811fa00f3ccdb71cb4e20681eb4da8d31/Source/LaGola/GolaGameMode.cpp#L1435-L1444) usa due banchi a ±121 cm, yaw 180°, scala (1, 1,1, 0,85). Il registro è a X 60 cm, 20 cm più vicino, altezza 134 × 0,85 cm, yaw 170°. Il [lotto TP](https://github.com/eidolon-game/eidolon-tools/blob/ca91bf3157a60269257b1b6ff4427877197b3923/environment/build_first_descent_props.py#L704-L792) distingue piano di scrittura a 105 cm e sommità della penna a circa 134 cm.

**Controprova nel sistema locale del banco destro**. Assunzione esplicita di assi e pivot preservati e unità convertite correttamente. X positivo lungo il banco, lettore a −Y. Centimetri dopo la scala del banco, senza scalare il registro. Le quote non sono trasformazioni da copiare in UE. La lettura diretta della scena originale resta necessaria.

| Configurazione con B | X, Y, Z in cm | Yaw | Risultato |
|---|---|---:|---|
| Valore ricostruito da L | 61 / 20 / 113,90 | −10° | Circa 24,65 cm sopra il legno mediano e 14,96 cm sopra il punto più alto sotto la coperta. |
| Abbassamento da solo | 61 / 20 / 89,25 | −10° | Il sigillo attraversa il volume. 445 coppie di triangoli segnalate contro elementi in rilievo. |
| Prova laterale su banco scalato | 76 / 4 / 89,39686 | −10° | Zero coppie contro rilievi. Quattro raggi entro 0,1 mm dal piano di posa. |
| **Proposta per il banco Eidolon in scala 1** | **−33 / −6 / 105,13320** | **+7°** | Zero coppie contro rilievi, tre raggi di contatto. Mantenere il retro libero e rilevare di nuovo dopo import. |

Le immagini d’insieme e dettaglio mantengono camera, luce e banco fra A e B. A segue la quota nominale TP a 105 cm. Su B e L la quota corregge i 1,332 mm rilevati sul legno irregolare. Per ogni posa 247 sonde verticali coprono la parte centrale. Alcuni raggi attraversano le fughe fra assi. La quota di appoggio usa il massimo dei triangoli ritagliati sulla coperta ruotata di 49,8 × 34,6 cm. Sono esclusi dalla coperta nastro e frangia. Il controllo BVH sui rilievi considera i triangoli con almeno un vertice oltre 3 mm sopra il piano nominale. [Rilettura](proof/readback.json) e [controllo binario](proof/binary.json).

## Percorso di prova futuro sul bersaglio

1. Dopo il vaglio visivo, su copia di prova UE 5.6 separata dal candidato congelato, usare una cartella nuova. Scegliere un formato. Scala di importazione 1, verificare 49,8 cm e origine, non moltiplicare di nuovo per 100. Associare LOD1 alla stessa mesh e allo stesso materiale. Controllare verde delle normali con luce radente evitando due inversioni. Nessuna collisione generata per il registro, nessuna modifica alle risposte del banco.
2. Il banco di controllo ipotizza centro a (−150, 432,5, 0) cm davanti alla facciata di Valdris. A (−183, 333, 96) cm, raggio capsula 42 cm, restano 16,7 cm dal banco e circa 67,34 cm dal marker, nel limite GC di 220 cm. Margini ridotti di 1,7 cm fra marker e bordo e 2,45 cm fra banco e facciata. Approssimazione con ingombri, non attori effettivi. Verificare tracciamento ECC_Visibility dagli occhi e arretramento della camera, senza spostare ancore.
3. Dalla build di prova completa avviare Launch-Campaign-Prototype.bat, verificare ValdrisPrologue e slot di campagna. Partire da Casa Veyr, salutare, raggiungere la Gilda a piedi e usare E oppure il pulsante frontale sinistro del pad. Verificare che registrazione persista una sola volta, riprovare fuori portata, ricaricare, proseguire verso l’Abisso e tornare al dormitorio. Nessuna modifica alle regole. Allegare SHA, versione, log, camera e tempi. Tutta questa sequenza resta **non eseguita**.
