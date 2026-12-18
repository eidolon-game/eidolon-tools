# Spada da recluta · controllo dei rivetti

[Vista completa](sword.png) · [Dettaglio](pins.png) · [Hash e dimensioni](stage.json)

Sorgente EIDOLON interna. Il master resta invariato in previews/art-fidelity/valdris. Per la sua ricetta environment/refine_valdris_props.py sono risultati cinque SHA diversi su cinque tentativi con Blender 4.3.2, incluse tre prove a un thread. Nella prima comparazione con il master le dodici immagini incorporate coincidono. Cinque mesh sferiche hanno buffer differenti. La diversa enumerazione dei triangoli non dimostra un difetto visivo.

In equipment/stage_recruit_sword.py viene ordinata la rappresentazione delle sei teste di fissaggio, con ordine spaziale dei vertici, rotazione ciclica dei poligoni e UV associate agli angoli. Controllo esatto delle posizioni prima e dopo l'ordinamento. Tre processi distinti hanno generato lo stesso nuovo SHA. La ricetta verifica UV, tangenti, materiali, numero di triangoli e ingombro. Rilettura del GLB prima dei render. Dimensioni 24,571 × 4,6 × 102,2 cm. Nessuna sostituzione del master o variante nel runtime. Prima del montaggio 13 e 14 devono calibrare il socket della mano, il contatto, il centro dell'impugnatura e la traiettoria con il rig di Kael.

```bash
set -eu
work="$(mktemp -d)"
blender -b -t 4 --factory-startup --python-exit-code 1 --python equipment/stage_recruit_sword.py -- "$work/first" --render
blender -b -t 4 --factory-startup --python-exit-code 1 --python equipment/stage_recruit_sword.py -- "$work/second"
cmp "$work/first/valdris_recruit_sword.glb" "$work/second/valdris_recruit_sword.glb"
cmp "$work/first/stage.json" previews/first-descent/sword-staging/stage.json
```
