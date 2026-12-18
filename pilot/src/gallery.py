"""Bundle unmodified Cycles renders into one offline HTML proof sheet."""

from pathlib import Path
import base64, json

P = Path("proof")
views = {
    "Gioco": [
        "Camera di gioco",
        "Braccio di 3,50 m, spostamento laterale di 45 cm e campo orizzontale di 90° simulati. Verifica la silhouette di Kael e l’asse fra il banco e lo stendardo.",
    ],
    "Volto": [
        "Volto",
        "Controlla palpebre, incarnato, attaccatura dei capelli e risposta degli occhi alla luce. Espressione fissa. Il manichino di partenza è privo di lineamenti.",
    ],
    "Abito": [
        "Abito",
        "Segui il bordo del collo, le cuciture e le pieghe delle maniche. Lino, lana e cuoio devono restare distinti in entrambe le luci.",
    ],
    "Gilda": [
        "Gilda",
        "Confronta lo studio di ingombri con la muratura a corsi sfalsati, i vetri alti, gli scaffali e il drappo dietro il banco.",
    ],
    "Arredo": [
        "Banco intero",
        "Il registro resta a sinistra. Confronta montanti, ferri, incastri e direzione delle fibre sulle tre specchiature.",
    ],
    "Banco": [
        "Piano e registro",
        "Osserva il cambio di tonalità sulla fascia dove si appoggiano le mani e le differenze fra le due pagine. La luce radente aiuta a leggere la rugosità.",
    ],
}


def encode(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


images = {
    k + "-" + l + "-" + a: encode(P / f"{k}-{l}-{a}.png")
    for k in views
    for l in ["Diffusa", "Radente"]
    for a in "AB"
}
for k in ["Gioco", "Volto", "Abito"]:
    for l in ["Diffusa", "Radente"]:
        images[f"{k}-{l}-R"] = encode(P / "r1" / f"{k}-{l}-B.png")
for f in [1, 7, 13]:
    images["walk" + str(f)] = encode(P / f"Passo-{f:02d}.png")
video = (
    "data:video/mp4;base64," + base64.b64encode((P / "Kael.mp4").read_bytes()).decode()
)

page = """<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eidolon · Prima Discesa | Lotto 01</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#111719;color:#e8e4d8;font:16px/1.5 system-ui,sans-serif}
main{width:min(1460px,96%);margin:2rem auto}header,nav,.line,footer{display:flex;align-items:center;justify-content:space-between;gap:.65rem;flex-wrap:wrap}
small,b{font-size:.77rem;letter-spacing:.15em;text-transform:uppercase;color:#cfb58b;font-weight:600}
h1{font:normal clamp(1.7rem,4vw,3rem) Georgia,serif;margin:.28em 0 .45em}
header{border-bottom:1px solid #49504c;margin-bottom:1rem}
nav{justify-content:flex-start}button{font:inherit;font-size:.94rem;border:1px solid #49504c;background:none;color:#cccac5;padding:.51em .91em;border-radius:.28em;cursor:pointer}
button[aria-pressed=true]{color:#102422;background:#d4be92;border-color:#d4be92}
button:hover{border-color:#f1ddba}button:focus-visible,input:focus-visible{outline:2px solid #fff}
#sheet{display:grid;grid-template-columns:1fr 1fr;gap:8px;position:relative;margin:1.1rem 0 .6rem;border-radius:.35rem;overflow:hidden}
figure{margin:0;position:relative}img{width:100%;display:block;aspect-ratio:8/5}figcaption{position:absolute;left:1.2%;top:2%;color:white;background:#091011ca;padding:.3em .65em;letter-spacing:.1em;font-size:.73rem;border-radius:.2em}
#sheet.split{display:block;width:min(100%,1030px);margin:1rem auto}
.split figure+figure{position:absolute;inset:0;clip-path:inset(0 0 0 var(--at))}
.split figure+figure figcaption{left:auto;right:1.2%}.split:after{content:'';position:absolute;top:0;bottom:0;left:var(--at);width:2px;background:#ffeac1;pointer-events:none}
input[type=range]{display:block;accent-color:#e6c690;width:min(100%,1030px);margin:0 auto}
[hidden]{display:none}footer{margin-top:1.4rem;padding:1.1rem 0;border-top:1px solid #48524f;color:#abb7b5;font-size:.83rem}p{max-width:84ch;color:#d0d5d3;margin:.85rem 0}
@media(max-width:760px){#sheet:not(.split){grid-template-columns:1fr}main{margin:.65rem auto}nav{gap:4px}button{font-size:.83rem}}

#pages{display:flex;gap:.45rem;flex-wrap:wrap;margin:0 0 1.4rem}
#pages button{border:0;border-bottom:2px solid #49504c;color:#b9c9c7;background:transparent;border-radius:0;padding: .35rem .7rem}
#pages button[aria-pressed=true]{color:#e1c48b;border-color:#e1c48b}
#pages button:hover{border-color:#fff}
#motion video{width:min(100%,850px);display:block;margin:auto;background:#182328;border-radius:.35rem}
#walk{width:min(100%,960px);margin:2rem auto 0}
#walk img{aspect-ratio:848/408;margin:1.1rem auto .5rem;border-radius:.35rem}
#walk h2{font:normal clamp(1.45rem,3vw,2.1rem) Georgia,serif;margin:0}
#walk nav{gap:4px}#walk button{padding:.35rem .75rem}
#walk p{max-width:96ch}
</style>
<main><header><div><small>Eidolon · Prima Discesa</small><h1>Registrazione a Valdris</h1></div><b>Lotto 01 &nbsp; / &nbsp; Prova Blender</b></header>
<div id="pages" aria-label="Tipo di prova">
<button id="pairs" aria-pressed="true" aria-controls="comparison">Prima e dopo</button>
<button id="play" aria-pressed="false" aria-controls="motion">Kael in movimento</button></div>
<section id="comparison">
<div class="line"><nav id="view" aria-label="Inquadratura"></nav><nav id="light" aria-label="Luce"></nav></div>
<div id="controls" class="line" style="margin-top:.7rem"><label id="origin" style="cursor:pointer;color:#d9cebb;font-size:.88rem"><input type="checkbox" id="prior" style="accent-color:#cfb58b"> Confronta con il primo provino di Kael</label><small id="kind"></small></div>
<div id="sheet" style="--at:50%">
<figure><img id="old" alt="Prima"><figcaption>A &nbsp; PRIMA</figcaption></figure>
<figure><img id="new" alt="Dopo"><figcaption>B &nbsp; DOPO</figcaption></figure>
</div>
<input type="range" min="0" max="100" value="50" hidden aria-label="Posizione del divisore">
<div class="line"><p id="caption" aria-live="polite"></p><button id="slider" aria-pressed="false">Sovrapponi</button></div>
</section>
<section id="motion" hidden>
<video id="film" playsinline controls muted loop preload="metadata" aria-label="Kael si mette in cammino" src="__VIDEO__"></video>
<div id="walk">
<div class="line"><h2>Gli spallacci durante il passo</h2>
<nav aria-label="Fotogramma di Walk"><button value="1" aria-pressed="true">01</button><button value="7" aria-pressed="false">07</button><button value="13" aria-pressed="false">13</button></nav></div>
<img id="pose" alt="Passo di Kael">
<p id="info" aria-live="polite"></p>
<p>Le immagini mostrano la stessa inquadratura della clip Walk a 24 fotogrammi al secondo. L’orlo segue il braccio. La parte alta si flette con il torace. Seleziona un fotogramma per osservare la spalla destra e la piega sotto il collo.</p>
<small>Ripresa di controllo · Blender · GLB reimportato</small></div>
</section>
<footer><span>I render di revisione provengono dai GLB reimportati. Ogni coppia condivide luce, ottica ed esposizione.</span><span>Blender 4.3 · Cycles · AgX &nbsp; / &nbsp; Unreal non verificato</span></footer></main>
<script>
const views=__VIEWS__,images=__IMAGES__;
let shot='Gioco',lighting='Diffusa';
const q=s=>document.querySelector(s);
function draw(){
 const key=shot+'-'+lighting+'-';
 const available=!!images[key+'R'], r=available&&q('#prior').checked;
 q('#origin').hidden=!available;
 q('#old').src=images[key+(r?'R':'A')];q('#new').src=images[key+'B'];
 q('#old+figcaption').textContent=r?'A   PROVINO 01':'A   PRIMA';
 q('#new+figcaption').textContent=r?'B   REVISIONE 02':'B   DOPO';
 q('#kind').textContent=r?'Primo provino / Revisione 02':'Materiali di partenza / Lotto 01';
 const notes={Volto:"Controlla come si separano le ciocche sulla tempia, in particolare a destra nell’immagine. Le due viste hanno lo stesso punto di luce sull’iride.",Abito:"Segui il taglio curvo del bordo, le impronte delle borchie e le pieghe sotto la spalla. Ora il pannello si flette fra torace e braccio.",Gioco:"Verifica il nuovo profilo dei capelli e delle spalle alla distanza della camera. Sala e banco sono identici fra i due provini."};
 q('#caption').textContent=r?notes[shot]:views[shot][1];
 document.querySelectorAll('#comparison nav button').forEach(b=>b.setAttribute('aria-pressed',[shot,lighting].includes(b.value)));
}
function tab(place,id,title,set){
 const b=document.createElement('button');b.value=id;b.textContent=title;b.onclick=()=>{set(id);draw()};q(place).appendChild(b)
}
for(const v of Object.keys(views))tab('#view',v,views[v][0],id=>shot=id)
for(const l of ['Diffusa','Radente'])tab('#light',l,l,id=>lighting=id)
q('#prior').onchange=draw;
q('#slider').onclick=()=>{const on=q('#sheet').classList.toggle('split');q('input[type=range]').hidden=!on;q('#slider').textContent=on?'Affianca':'Sovrapponi';q('#slider').setAttribute('aria-pressed',on)}
q('input[type=range]').oninput=e=>q('#sheet').style.setProperty('--at',e.target.value+'%');draw()
function choose(isFilm){
 q('#comparison').hidden=isFilm;q('#motion').hidden=!isFilm;
 q('#play').setAttribute('aria-pressed',isFilm);q('#pairs').setAttribute('aria-pressed',!isFilm);
 if(!isFilm)q('#film').pause()
}
q('#pairs').onclick=()=>choose(false);q('#play').onclick=()=>choose(true);
function keyframe(n){
 q('#pose').src=images['walk'+n];
 const text={1:"01 · Contatto del piede sinistro",7:"07 · Passaggio del piede destro",13:"13 · Contatto del piede destro"};
 q('#info').textContent=text[n];q('#pose').alt=text[n];
 document.querySelectorAll('#walk button').forEach(b=>b.setAttribute('aria-pressed',b.value==n))
}
document.querySelectorAll('#walk button').forEach(b=>b.onclick=()=>keyframe(b.value));
keyframe(1)
</script></html>"""
(P / "Confronti.html").write_text(
    page.replace("__VIDEO__", video)
    .replace("__VIEWS__", json.dumps(views))
    .replace("__IMAGES__", json.dumps(images)),
    encoding="utf-8",
)
