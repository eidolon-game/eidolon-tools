# R10 · Anta Veyr e braciere del primo piano

Revisione indipendente → Integrazione 00, Ambiente 12, Animazione 14, Livelli 17, Pipeline 18 e QA 20. Solo prova privata. Stato candidato. Non sono asset finali.

## Decisioni proposte

1. **12 e 18** valutino insieme telaio e anta B. Trasferire le due cerniere nel generatore proprietario solo dopo verifica degli assi. Tenere i due oggetti separati. In caso di approvazione, rigenerare anche gli FBX con i rispettivi UCX. Evitare di sostituire automaticamente un singolo componente del set.
2. **14** usi la clip come prova dell'asse. L'apertura di 90° in 2,4 secondi è una scelta della revisione. Lasciare a interazione e regia la temporizzazione effettiva. Nessun intervento su stati, personaggi o gameplay.
3. **12 e 00** tengano il rovere C come opzione da primo piano. Il costo dei file completi è molto superiore a B. **17 e 20** provino separatamente la luce del braciere nella mappa effettiva. La collocazione del laboratorio non autorizza il blocco del percorso.
4. **00** confermi repository, mappa e versione del motore prima dell'import. Il risultato è ripetibile in Blender. Nessun collaudo di questa variante in Unreal.

## Provenienza e separazione

- Tools `feature/review-threshold-motion`, base `integration/studio` b0b03fccc9dc76cc0334e08ba75d9e24e3578315. Codice 9d4fe6b8079ba883b3a579473b1b835cffdc4609 e anteprima 280cfd6c43a1a78183b1054860e48b393c3ad465. Nuovi file in scripts/review_visual, prefisso threshold_ e questo documento. Nessuna dipendenza dalle patch di R1–R9.
- Ingressi originali EIDOLON di 12 da [Tools ca91bf3](https://github.com/eidolon-game/eidolon-tools/tree/ca91bf3157a60269257b1b6ff4427877197b3923/previews/first-descent/props), ramo separato nato da fbe3975. Usato l'export già disponibile, senza rigenerare i modelli da bpy 5.3.1. Materiali procedurali interni, diritti riservati. Nessun contenuto a pagamento o destinazione web.
- Il [generatore Game](https://github.com/eidolon-game/eidolon-game/blob/863c0e14770bf5b4361c750bc9a2bda28c209f97/scripts/create_first_descent_floor.py) e il layout di abyss_001 sono gli stessi della prova R9. La porta Veyr di 12 è un modello domestico distinto dal cancello di combattimento. Nessuna ricostruzione della facciata, scrittura di mappa o associazione al cancello.
- Riletti [appunti del collaboratore](https://github.com/eidolon-game/eidolon-docs/blob/91bf723cd14523a32d4e3ef3d1c97208ce972f64/production/ai-notes.md). Il riferimento 13d552c è verificabile nel [repository gola](https://github.com/eidolon-game/gola/commit/13d552c811fa00f3ccdb71cb4e20681eb4da8d31). La modifica riguarda l'anta come ripiego su edifici predisposti e la descrizione indica 140 × 240 cm. Non dimostra la presenza della casa o del gruppo articolato. Le prove UE 5.9 riferite dal collaboratore su un altro ramo non coprono R10. Nessun accesso presunto al suo PC. Nessun cambio di canone o di base deliberato qui.

## Veyr · Risultati

Misura sugli oggetti reimportati. Per ogni posa due BVH indipendenti confrontano triangoli del telaio con triangoli dell'anta. A −38°, stessa posa del catalogo, si passa da 240 coppie che si intersecano di cui 84 con lo stipite in legno a zero. Fra 0° e −90° inclusi, passo 0,5°, A ha 168–280 coppie totali e 42–120 con il legno. B e C hanno zero in 181 pose ciascuno. A +5° il controllo negativo rileva ancora 177 coppie su B. Sono conti di coppie di triangoli, sensibili alla tassellazione. Non misurano il volume di penetrazione, le superfici interne alla stessa mesh, gli intervalli fra campioni o una collisione nel motore.

Due giunti a 40 e 190 cm. In A un cilindro pieno rappresentava ciascun occhiello. B introduce un foro, un perno distinto, spallamento e testa, una staffa piegata e una bandella accorciata sul lato del cardine. Raggio del perno 4,65 mm, foro nominale 5,8 mm, margine radiale misurato sulle facce oltre 1,1 mm. Perno e anta mantengono l'asse originale a X −64 cm, Y −12,8 cm, Z 0 in Blender. L'anta ruota attorno a Z in Blender, Y nel glTF. Nessun cambio alle tavole, alle altre primitive, alle immagini di B o alle unità. L'ingombro dell'anta si riduce di circa 4,8 mm in larghezza e 5,5 mm in profondità per la ferramenta. Le collisioni FBX originali sono escluse. Triangoli del telaio 3.684 → 5.292 e dell'anta 2.096 → 3.304.

La clip combinata conserva due nodi separati. Il profilo di rotazione segue la funzione quintica 10t³ − 15t⁴ + 6t⁵ campionata a 60 Hz. Verifiche su 145 pose comprese le estremità. Scarto massimo sulle componenti della matrice locale 2,09 × 10⁻⁷, telaio immobile, nessun incrocio rilevato. La clip è uno studio di trasformazione rigida per DCC. In UE va verificato il percorso di animazione effettivamente supportato.

C usa la stessa geometria di B con microstruttura procedurale periodica del rovere lungo U. Colore base, normale OpenGL e ORM da 512² a 2048². Il dettaglio aggiunto è sintetico e non ricostruisce informazione originale. La somma dei due GLB passa da 1.792.260 a 19.716.348 byte. Il peso dei file comprende risorse ripetute e non misura la memoria GPU. A parità di vista la media assoluta della differenza B/C in Y è 0,008605 nella macro e 0,000727 nella vista intera. Y è calcolata sui PNG dopo AgX e decodifica sRGB. Differenza osservabile e qualità artistica vanno valutate separatamente.

## Braciere · Controllo di luce

In Blender viene eseguita solo la funzione build_shell con i dati verificati per SHA-256 del piano. L'origine è il checkpoint a X 500, Y 500 cm. Nessuna creazione di attori. Pavimento e muri usano un materiale opaco procedurale di laboratorio in metri, comune ad A e B. Il braciere originale è al centro per studiarne la luce, senza proporne lì l'installazione in gioco. Due luci area fredde da 58 e 21 W restano identiche. A conserva l'emissione del GLB con fattore 3. B aggiunge un'unica luce puntiforme a 126 cm da terra, 43 W, raggio 9,5 cm, RGB lineare (1, 0.247, 0.052). Il file Checkpoint_light.blend contiene la luce R10_ember_bounce e le texture impacchettate. La prova misura la risposta del muro vicino e del bordo del recipiente. Nessuna riscrittura dell'asset o aumento dell'emissivo. Questi watt Blender non sono una taratura di lumen UE. Nessuna fiamma, audio o VFX aggiunti.

## Inquadrature fisse e prove

Sensore orizzontale 36 mm, esposizione 0, AgX Medium High Contrast, seed 711, Cycles CPU, 1080 × 720, senza denoiser. Unità metri. A e B condividono camera e scena entro ogni riga. C cambia soltanto le tre mappe del legno.

| Vista | Camera | Mira | Focale | Campioni |
|---|---|---|---:|---:|
| Anta aperta a −38° | (1.4, −4.95, 1.66) | (0, −0.26, 1.31) | 32 mm | 64 |
| Cardine superiore | (−0.484, −0.407, 2.012) | (−0.634, −0.135, 1.91) | 65 mm | 64 |
| Checkpoint | (−2.28, 0.63, 1.51) | (0, 0, 0.57) | 40 mm | 112 |
| Braci | (−0.91, 0.37, 1.59) | (0, 0, 0.943) | 50 mm | 112 |

Linux CPU, Blender 4.3.2, Python 3.12, NumPy 2.3.5, Pillow 13.0.0 e SciPy 1.17.0. Dal checkout Tools dopo la sola patch R10, oppure dalla directory offline con gli script copiati. INPUT è la directory input del pacchetto. S è la cartella degli script. Le destinazioni devono essere nuove ed esterne ai repository e agli ingressi.

```sh
python3 -B "$S/threshold_assets.py" "$INPUT" "$B"
python3 -B "$S/threshold_oak.py" "$INPUT" "$B" "$C"
python3 -B "$S/threshold_checks.py" "$INPUT" "$B" "$C"
blender -b --factory-startup --python-exit-code 1 -t 4 -P "$S/threshold_blender.py" -- "$INPUT" "$B" "$RENDERS" --detail "$C"
blender -b --factory-startup --python-exit-code 1 -t 2 -P "$S/threshold_clip.py" -- "$B" "$FRAMES"
```

Per una prova ridotta aggiungere --quick al primo comando Blender. Salta le scansioni indipendenti a passo 0,5°, la vista intera della porta, il dettaglio delle braci e il salvataggio del laboratorio. La sequenza animata resta verificata. Per la sola B omettere C e --detail e saltare gli script oak e checks. Il controllo completo del formato è stato eseguito anche con Khronos glTF Validator 2.0.0-dev.3.10 su otto GLB, zero errori e zero avvisi. Cinque test Python superati. Verificati anche validate_project.py, create_valdris_prologue.py --validate, create_first_descent_floor.py --validate e create_authored_campaign_maps.py --validate. Nessuna build UE.

## SHA-256 per integrazione

| Contenuto | SHA-256 |
| --- | --- |
| A · telaio | a813fe762ddf983c67fa9a9ace8c95e2f5ae61acf8e2c2bf215a8add87c0e84d |
| A · anta | fb8895d50810c556e68d852604139b5f466c7762ebf4add5b4ba682c1a754bb7 |
| B · telaio | 8cea2ee3bebd4c6e71a81c6284d69355174d9691d09e3c3f798c05a635d09902 |
| B · anta | 342c166efc94ab3a8dbdc876faa649b3ed525ff13bb3c94fbd2750403d34816c |
| B · clip | d7858b4c2d51e5f2f68a5989fa7a619df02cd972d25026e97a0c42bcd809470e |
| C · telaio | e2cadd4475da534746f12c2403aafd301af1166953edfd0b92b085f78d2791f3 |
| C · anta | 20219dd6a2cc13f931dd57e9537d1cbd91cac37ac2954b34d9efa4be1ce73df3 |
| Braciere invariato | 372059b69f2c516243a5ba00fe9767c3d408346ae792a2150e2eaaa15dd9e0c4 |

## In Unreal

Controllare unità, trasformazione e orientamento del perno, luce libera e ingombro durante l'apertura con capsula e collisioni semplici. Verificare anche la posizione effettiva del personaggio, la camera, la continuità con l'interazione e il salvataggio. Importare normale e ORM con le convenzioni del percorso usato una sola volta. Per il braciere ripetere A/B con illuminazione reale, esposizione bloccata e poi dinamica, Lumen attivo e disattivo, ombre in movimento e budget GPU. Confermare che il punto di salvataggio resti accessibile e leggibile. Nessun test di navmesh o prestazioni eseguito.

## Regia Veyr · Correzione della proposta R3 dopo la prova con l'anta reale di 12

R3 era una prova con una luce libera ipotetica e senza cinematica. Il JSON originale è stato riprodotto identico da Game 863c0e1. Applicando il nuovo set di 12, la sagoma del telaio oltrepasserebbe il bordo destro della facciata di 22,28 cm. Nella posizione centrale del personaggio a 100 cm dal muro, la mesh dell'anta attraversa la sfera di raggio 42 cm al centro della capsula nelle pose da −32° a −83° incluse, campionate a 1°. Ad apertura completa la mesh copre anche il raggio centrale della camera H2 originaria. Questi sono errori della precedente ipotesi di regia rispetto al nuovo asset. La casa del generatore rimane un volume pieno.

| Misura in cm, coordinate mondo Game | R3 | Proposta aggiornata |
|---|---|---|
| Centro del telaio sul piano a Z 0 | (−1175, −630) | (−1205, −630) |
| Appoggio del personaggio prima dell'apertura | (−1175, −530) | (−1205, −435) |
| Distanza massima dall'evento, limite 220 | 202,97 | 138,64 |
| Margine destro del telaio rispetto al muro | −22,28 | +7,72 |
| H2, 50 mm | (−1355, −386, 88) | (−1025, −386, 88) |
| Raggi centrali attraverso il gruppo aperto a 90° | H2 intercettato | H1, H2 e H5 liberi |

Orientamento del riferimento R3 invariato. Avanzamento lungo −Y mondo, destra verso +X. La posizione del personaggio arretra di 95 cm rispetto alla facciata, telaio e appoggio traslano a sinistra di 30 cm, H2 passa sul lato opposto. Il marcatore di gioco resta immutato. Il disco che contiene tutti i vertici in rotazione ha raggio 126,87 cm. Il suo limite esterno lascia almeno 10,16 cm per tutti i 651 centri della capsula (±10 in profondità e ±15 lateralmente, passo 1). Questa stima conservativa vale a qualsiasi angolo durante l'apertura con personaggio fermo. Nessuna garanzia sul movimento del personaggio in ingresso, sullo spawn, sull'intero fotogramma, sulla traccia di interazione o sul volume architettonico. Verificare anche la continuità del cambio di lato di H2 con il montaggio.

File aggiunto scripts/review_visual/threshold_marks.py. Da radice del pacchetto, comando di verifica del confronto con R3.

```sh
blender -b --factory-startup --python-exit-code 1 -t 2 -P offline/threshold_marks.py -- input mechanical proof
```

L'output R10_MARKS contiene le coordinate di tutte le camere e delle mire. Controllare proof/marks.json. Il test usa il file originale di R3 in sola lettura. Non sostituire le sorgenti Game con una proposta di regia.
