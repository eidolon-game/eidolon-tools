# 20 · raccolta delle prove per 00

00/19 forniscono il manifest Win64 con SHA e ZIP. 01/02 passano game 99b75a8 con i campi della visuale. 06 fornisce la traccia facoltativa da ea5627f. Ramo locale feature/first-descent-staging. Nessuna PR. Ripetere con la revisione indicata nel rapporto finale. Separare i file di log dai dati sintetici delle prove di parser.

```bash
python3 -B -m unittest discover -s tests -v
python3 -B scripts/report_first_descent.py --delivery ../eidolon-game/Saved/StudioWin64/delivery --logs /percorso/log-12-prove --rig ../eidolon-game/ContentSource/FirstDescentRig/SK_CrawlerStrike.glb --commit "$(git -C ../eidolon-game rev-parse HEAD)"
```

Servono dodici file .log su una sola risoluzione, uno per combinazione di portata 140/190, spalla 0/60/100 e ausilio spento/acceso. Lasciar completare un attacco a circa la portata richiesta. Registrare il personaggio al centro del percorso senza avanzare durante l'attacco. Per variare l'ausilio cambiare impostazione prima di scendere. Conservare separatamente lingua, ingresso, versione, condizioni, video e log grezzi. Ripetere con l'altro dispositivo e le altre configurazioni. Ripresa da disco e prova con l'originale launcher sono esami distinti.

Lo script legge il manifest, verifica hash e launcher e conta le tracce di ogni prova. Rifiuta campioni sintetici incompleti, doppioni e fonti incompatibili. Non associa da solo un log al binario, non giudica i pixel, non promuove il collaudo. L'output JSON riporta solo la copertura degli input. Riferimenti di prova e blocchi in eidolon-docs/production/first-descent.md. Nessuna esecuzione UE in questa consegna.
