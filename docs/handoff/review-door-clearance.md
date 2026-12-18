# R9 · Due lastre e un varco · Revisione → 12, 17, 18, 20 e 00

**Esito.** Nessun disallineamento di scala, pivot o appoggio confermato sui riferimenti accessibili. Nessuna correzione proposta sugli asset. Il telaio dello studio sottrae 15 cm di margine per lato rispetto al varco del generatore. Non approvarne una sostituzione diretta senza prima scegliere con 12 e 17 la luce di passaggio richiesta.

Tools feature/review-door-clearance, codice 008b2c3e1b58836c6fe5e16a57214f4aee564e38 da R7 b5df1ae765dbb5470dc15ed8df464d2826b3c13a. Aggiunte scripts/review_visual/door_clearance.py, door_clearance_tests.py e questo documento. Nessuna dipendenza da R8. Nessun cambiamento a tangenti, gioco, kit, mappa o prototipo web.

## Riferimenti e perimetro

- Game studio/cloud-foundation 863c0e14770bf5b4361c750bc9a2bda28c209f97. Il generatore della campagna chiama scripts/create_first_descent_floor.py. Da quel file provengono le dimensioni dei cubi e le posizioni di AbyssFloor001. Layout Content/Eidolon/Data/Dungeons/abyss_001_authored.json, SHA-256 6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf. I file della prova coincidono anche con il ramo Game #30 a 72562e30e4a5988d648845e62b5eb7df94e9ae98. Il generatore è assente dalla base Game integration/studio 82dc045. Nessuna mappa .umap salvata o versione privata dell'integrazione ispezionata. Il generatore riusa una mappa preesistente, che potrebbe differire.
- Source/Eidolon/EidolonCharacter.cpp riga 34, InitCapsuleSize(42.f, 96.f), diametro 84 cm e altezza complessiva 192 cm. La modalità del piano eredita da AEidolonGameMode che seleziona questo personaggio. Ipotesi di capsula verticale a scala 1, piedi a Z 0, nessun margine del motore. EidolonAbyssFloorGameMode.cpp righe 187–195 disabilita la collisione dell'anta all'apertura. Stati modellati separatamente, transizione non eseguita.
- Game #15 cb7c289f09ca0a9a4eb6206e4671412a2c2d3efc, Content/Eidolon/Environment/FirstDescent/assembly-studies.json e kit-manifest.json. Tools #5 31edb07e086fd7ca18e1d6ac344083bae986bdbb, spaccato env_study_abyss_trial e kit originale di 12. Manifesto degli assemblaggi c72f7590fc58c67fbf021af649e9a9b6bb42d5af764f3c0d627eafd88eb6d13a, GLB spaccato 7c3ce5ff152d62a8b3cae0f85003c2e0fcfd726a24f37647081374a20a65655d. Lo spaccato è uno studio locale collegato ad abyss_001 solo come riferimento. I proxy UCX separati sono proiettati con le pose delle parti. Non risulta che il livello li usi.

## Misura ripetibile in centimetri

**Generatore.** read_layout e build_map sono eseguite fino al primo marcatore sostituendo in memoria la creazione del mondo con un raccoglitore delle chiamate box. Nessuna istanza Unreal. Pavimenti floor_09_02 e floor_10_02, centri (1900,500,−9) e (2100,500,−9), 200 × 200 × 18, pivot centrale. Giunto a X 2000, appoggio Z 0, nessun gradino. Il gruppo porta comprende stipiti, architrave e anta mobile di spessore 25. Passaggio da (1900,500+d,96) a (2100,500+d,96). Sono inclusi nel calcolo anche muri e soffitti del generatore. Ad anta chiusa il primo contatto centrale è X 1945,5, verificato anche 1 cm prima e dopo.

**Studio.** Istanze 4, 8 e 20 della shell, due floor_stone a (−100,−300,−18) e (100,−300,−18), door_frame a (0,−385,0), yaw zero. Pivot centrali alla base dei moduli. Conversione da glTF in metri a coordinate Z alto in cm, trasformazioni dei nodi incluse. Confronto delle cinque scatole tra visivi singoli, spaccato e proxy. Scarto massimo tra estremi delle scatole UCX posizionate e volumi nello spaccato 0,00000954 cm, tolleranza numerica 0,001 cm. Giunto a X 0 e appoggio Z 0. Il pavimento inizia a Y −400, appena 15 cm prima del centro del telaio. Da (d,−399,96) a (d,−300,96) si misura il contatto locale. Lo spaccato aperto non documenta un avvicinamento completo da fuori.

Il percorso rettilineo dell'asse interno della capsula descrive un rettangolo verticale da Z 42 a 150. La distanza minima continua rettangolo–scatola meno il raggio classifica spazio libero, contatto o intersezione. Le lastre sono controllate come appoggio. Non si simula il passo fisico. Nel JSON l'ordine degli assi locali è trasversale, avanzamento, verticale. L'origine si trova al centro del varco sul pavimento.

| Riferimento separato | Luce | Margine laterale centrato | Sopra la testa | A d = ±25 | Limite laterale misurato |
|---|---|---|---|---|---|
| Generatore aperto | 150 × 240 | 33 | 48 | 8 liberi | 32 libero, 33 contatto, 34 intersezione |
| Studio di 12 | 120 × 220 | 18 | 28 | 7 di intersezione | 17 libero, 18 contatto, 19 intersezione |

L'offset ±25 cm è una sonda comparativa. Nessun requisito di progetto impone quel margine. I 150 × 240 cm esterni dello studio includono stipiti e architrave. Sono numericamente uguali alla luce libera del varco generato.

## Replica e verifiche

Da Tools con R7 e R9, GAME indica il checkout Game Cloud, CLOUD il checkout Tools fbe3975cad233f2cd7542de212f8f8d72f51c528 per gli helper verificati e INPUT la cartella input privata. Python 3.12, NumPy 2.3.5, Pillow 13.0.0, Linux CPU. Nessun Blender richiesto.

```sh
python3 -B "$GAME/scripts/create_first_descent_floor.py" --validate
python3 -B scripts/review_visual/door_clearance.py "$GAME" "$CLOUD" "$INPUT"
python3 -B scripts/review_visual/door_clearance_tests.py "$GAME" "$CLOUD" "$INPUT"
```

Attesi codici 0, 52 celle e attraversamento unico (10,2). SHA-256 del JSON fc3f1500b855514b9a7f03b68fcb75605f03731a6745ea6953ef488bc22e4145. Sei test superati, inclusi spostamento di 1 cm, gradino, fessura, scala ×100, traiettoria senza appoggio, ingombro inatteso, ostacolo sottile e calotta arrotondata. Una copia di EidolonCharacter.cpp con raggio 43 è rifiutata per SHA. Sul checkout completo superati anche scripts/create_authored_campaign_maps.py --validate e i controlli strutturali Tools sulle due basi Game.

## Da verificare nel motore

00 identifichi la mappa salvata e la revisione realmente in uso. 12 e 17 confermino la luce netta voluta. 18 e 20 verifichino scala e pivot effettivi, collisioni semplici importate, associazione dei proxy UCX, profili della porta aperta e chiusa, capsula runtime, contatto e scorrimento a entrambi gli stipiti, giunto al suolo e percorso della navmesh con le impostazioni dell'agente. Rilevare anche eventuali override della mappa. Collisione UE, navigazione e giocabilità restano da verificare. Nessuna spesa, pubblicazione o autorizzazione per riuso web.
