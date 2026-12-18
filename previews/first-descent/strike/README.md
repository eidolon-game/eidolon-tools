# Strisciante · prova articolata dell'attacco da fermo

[Neutro](rest.png) · [Preparazione](windup.png) · [Contatto previsto](strike.png)

Blender 4.3.2, sorgente interna in previews/art-fidelity/crawler, nessun asset nuovo di terzi. Il riferimento canonico del derivato GLB e del rapporto rig.json è ContentSource/FirstDescentRig in game. Il master resta al 100%, il derivato è al 34% con origine sul pavimento. I vincoli della pelle usano un peso per vertice sulle placche. Sei catene in appoggio, testa e due mandibole ruotano intorno ai rispettivi perni. Manca il ciclo di locomozione. Nessuna conferma di importazione UE.

Dalla radice tools in Bash con Blender 4.3.2, NumPy 2.2.4, Pillow 11.1.0 e FFmpeg per l'anteprima facoltativa.

```bash
set -eu
work="$(mktemp -d)"
blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/creatures/rig_first_crawler.py -- "$work/rig"
diff -qr "$work/rig" ../eidolon-game/ContentSource/FirstDescentRig
blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/creatures/review_first_crawler.py -- "$work/rig" "$work/motion"
ffmpeg -framerate 30 -i "$work/motion/review%03d.png" -c:v libx264 -pix_fmt yuv420p -crf 16 -movflags +faststart "$work/strike.mp4"
```

Due esportazioni identiche. Ricontrollati pesi, tangenti delle 11 primitive mappate e, dopo la reimportazione, i 22 punti di riferimento per 109 campioni a 60 Hz. Il confronto trasforma punti di riposo per la matrice inversa della posa di riferimento. Le sole lunghezze di visualizzazione delle ossa possono essere ricostruite diversamente. Scarto massimo 0,001819 mm, slittamento dei riferimenti delle zampe 0 mm. Apertura tra le estremità delle ossa mandibolari 30,6 → 43,149 → 28,576 → 30,6 cm. Frame 1, 29, 34 e 109. L'anteprima a 30 fps campiona i frame dispari, il fermo strike mostra il 34. Resta l'avviso del sampler condiviso di Blender. Verificare nel motore contatto, eventuali separazioni delle piastre, texture, gola, scala, collisione e tempi. Nessuna conclusione su visibilità o gameplay da queste immagini.

Il GLB finale ha origine temporale 0, contatto a 0,55 s e fine a 1,80 s. La numerazione in tabella è editoriale e parte da 1. I due generatori compensano esplicitamente la differenza e ricontrollano il risultato dopo il round trip.
