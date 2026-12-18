# R03 · Riesame indipendente del movimento

Revisione del Campionario condotta in una sessione separata dal thread storico. Ho verificato la ripresa continua e il raccordo degli estratti. **Unreal non verificato**.

| File | SHA-256 |
| --- | --- |
| `export/Kael_Guild15.glb` | `a1864c9eab12b86b7e7527bb5c2640a2c3d2b55a87d7dd822955a8c965b231d2` |
| `scene/Gilda_Guild15.blend` | `d69738e46e6985c23abcbf69918c1369688e94f3dfc385877debd183da420525` |
| `../export/Kael.glb` di riferimento R02 | `0e4b21da427bc4f4137c58048199395abbfe6886e5ba7f7bec4befee2c72730f` |

## Giudizio alla distanza di gioco

Nei fotogrammi aggiornati 79, 138 e 168, a 768 × 432, il corpo resta intero e il banco rimane leggibile durante la svolta. Le due chiazze nere al bordo inferiore del vecchio fotogramma 79 sono sparite. A 138 e 168 la prospettiva sovrappone i gambali e rende meno evidente quale piede sia sollevato. La verifica geometrica sulla curva distingue questa sovrapposizione dall’incrocio delle mesh. L’inquadratura non permette di giudicare i dettagli del viso. Ho esaminato fotogrammi selezionati e campionato il movimento in Blender, senza visionare il filmato finale completo.

## Riscontri

- In Blender 4.3.2 ho importato il GLB a scena vuota a 24 fps. Risultano 17 ossa, 17 mesh associate e 8 azioni. Ho riaperto il file di scena con `Guild15_Kael` attiva, tracce NLA silenziate e 63 immagini incorporate. La ripresa copre i fotogrammi 0–359, con posa di chiusura verificata a 360.
- Il GLB conserva l’intero blocco binario R02, la gerarchia, le mesh, i materiali e le azioni Idle e Walk. Sui 838 740 vertici delle primitive glTF, inclusi i duplicati di esportazione, ho trovato soltanto pesi finiti, indici validi e somme unitarie entro 0,000000075. Fino a tre influenze per vertice, 73 226 vertici con più influenze. Gli spallacci mantengono la ripartizione tra torace e braccia.
- Su 361 pose intere, la radice percorre 5,400 m. Ho individuato 18 intervalli d’appoggio totali considerando a terra una suola con tutti i 97 vertici inferiori entro 0,1 mm dal piano. Scorrimento massimo durante un appoggio inferiore a 0,002 mm. Nella scena, su 51 410 raggi verticali dal bordo delle suole, almeno 77 su 97 per ciascun piede in appoggio incontrano il pavimento entro 1 mm dal piano. Il margine minimo tra gli ingombri di Kael e banco lungo Y supera 33 cm.
- Le cinque clip Start → Stride → TurnLeft90 → Approach → Brake ricostruiscono i fotogrammi 48–312 di Guild15. Ho allineato la radice iniziale di ciascuna clip alla radice finale della precedente, condividendo il campione di confine. Al confronto diretto di tutte le 17 ossa dai dati GLB a 48 Hz, la distanza massima dalla posa continua è inferiore a 0,00023 mm. Il vecchio taglio diretto dalla svolta alla frenata saltava 75 fotogrammi e invertiva la fase dei piedi. Usare Approach per conservare i passi. Per l’intera ripresa di 15 s, con riposo iniziale e assestamento finale, usare Guild15.
- In Blender, dopo lo stesso riallineamento dei cinque estratti, lo scarto massimo fra le posizioni delle ossa ai quattro raccordi è inferiore a 0,00018 mm. Le coordinate dei vertici inferiori delle suole coincidono fra scena e reimport ai 361 campioni.
- Con test d’intersezione triangolo contro triangolo sulle mesh deformate non ho rilevato incroci tra le porzioni inferiori delle due gambe, selezionate sotto 55 cm nella posa di riposo, sui 361 campioni e sui 90 mezzi fotogrammi aggiuntivi della curva da 102 a 192. Nessuna intersezione ai fotogrammi interi fra la parte bassa delle mani e le zone esaminate delle brache e del cuoio in vita. La prova riguarda le regioni indicate e lascia aperte le altre possibili collisioni.

Il riscontro vale per questo movimento in Blender e per questi file. Restano da provare in Unreal il trasferimento della radice, le transizioni controllate dal giocatore, la camera effettiva e le prestazioni.
