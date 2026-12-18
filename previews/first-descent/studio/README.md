# Prima Discesa • revisione Blender

Immagini di controllo Cycles degli stessi GLB consegnati in game. Luci di studio e pavimento esterno di confronto. Nessuna cattura UE. Opere interne EIDOLON con tutti i diritti riservati. Il generatore riusa la libreria di superfici del progetto. Ogni inquadratura viene costruita dopo la reimportazione.

| Casa Veyr al commiato | Stessa inquadratura al ritorno |
|---|---|
| ![Panca vuota](before.png) | ![Il gioco sulla panca](after.png) |

| Incontro del tutorial | Cancello sbloccato |
|---|---|
| ![Strisciante e grata](encounter.png) | ![Varco aperto](unlocked.png) |

| Dettaglio del giocattolo | Gola e mandibole |
|---|---|
| ![Ruote e sella](doorstep.png) | ![Mandibole dello Strisciante](mandibles.png) |

## Riproduzione

Dalla radice tools con il checkout game accanto. Usare Blender 4.3.2 con NumPy 2.2.4 e Pillow 11.1.0 nella sua distribuzione Python. I comandi scrivono in una nuova directory di lavoro e non sovrascrivono gli originali.

```bash
set -eu
work="$(mktemp -d)"
blender -b -t 4 --factory-startup --python-exit-code 1 --python environment/build_first_descent.py -- ../eidolon-game "$work/kit"
diff -qr "$work/kit" ../eidolon-game/ContentSource/FirstDescent
blender -b -t 4 --factory-startup --python-exit-code 1 --python environment/review_first_descent.py -- "$work/kit" "$work/review"
python3 -B scripts/audio/render_abyss_floor01.py "$work/abyss"
python3 -B scripts/audio/render_valdris_family.py "$work/family"
cmp "$work/abyss/sfx_amb_abyss_floor_01.wav" "$work/kit/sfx_amb_abyss_floor_01.wav"
cmp "$work/family/music_valdris_family.wav" "$work/kit/music_valdris_family.wav"
```

Due esportazioni hanno prodotto gli stessi byte per i cinque GLB, il manifest e i due WAV. I WAV rigenerati sono identici alle copie in game. Le SHA-256, le dimensioni in cm, le superfici verificate, la versione Blender e le due sorgenti d'ingresso sono in ContentSource/FirstDescent/manifest.json. Nessuna dipendenza dal repository tools durante la creazione di un pacchetto.

Il Crawler usa il [master revisionato](../../art-fidelity/crawler/CatacombCrawler.glb) ridotto al 34% per la sfera del tutorial. Una mesh rigida statica da 30.032 triangoli. Blender avverte della condivisione dei sampler nel materiale. Controllare le texture in Unreal. I 1.519 raggi di prova coprono il vano aperto su una griglia interna larga 148,8 cm e alta circa 237 cm. Servono ancora prove con capsula, camera e grata chiusa, animazioni articolate, ottimizzazione, UV, densità e luci nel gioco. L'asset unico da 89.340 triangoli del piano 1 è una base da profilare per occlusione e suddivisione.
