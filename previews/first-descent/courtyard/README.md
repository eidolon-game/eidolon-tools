# Cortile di Valdris · controllo degli esterni

Tre immagini Cycles degli asset reimportati. Nessuna ripresa in motore. Si osservano ingressi di diversa altezza, sigillo e stendardi sul portale della Gilda, dormitorio singolo, metallo scuro alla discesa. Le mura volutamente chiudono l'orizzonte. La fascia alta, il retro degli edifici e la ripetizione delle superfici richiedono ancora revisione nel gioco. Luce da studio temporanea. La soglia Veyr resta fuori dal perimetro.

![Piazza](square.png)
![Ingresso della Gilda](guild.png)
![Accesso all'Abisso](passage.png)

Eseguire da tools con Blender 4.3.2, NumPy 2.2.4 e Pillow 11.1.0. Servono i due repository affiancati.

```bash
set -eu
work="$(mktemp -d)"
blender -b -t 4 --factory-startup --python-exit-code 1 --python environment/build_first_descent.py -- ../eidolon-game "$work/kit"
diff -qr "$work/kit" ../eidolon-game/ContentSource/FirstDescent
blender -b -t 4 --factory-startup --python-exit-code 1 --python environment/review_first_descent.py -- "$work/kit" "$work/output" --court
```

Due esportazioni identiche degli otto GLB e del manifest. Il primo render locale presentava il fianco della struttura perché la rotazione Euler era ignorata sugli oggetti in modalità quaternion. Corretto con modalità esplicita e controllo delle normali locali dei due accessi. Il passaggio GLB conserva la geometria. La prova delle collisioni nel gioco resta separata. Tutto il nuovo lotto proviene da environment/valdris_court.py, dalla libreria di superfici EIDOLON e dal generatore di progetto. Tutti i diritti riservati.
