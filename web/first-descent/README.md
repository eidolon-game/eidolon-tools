# EIDOLON · Prima Discesa

**Prototipo web** per un giocatore. Nell’incarico di esordio della Gilda, Kael Veyr affronta due Striscianti nelle Catacombe sotto Valdris. L’estratto inizia dopo l’iscrizione. Il rientro, il dormitorio e il mattino seguente sono raccontati in tre brevi scene di testo. È un progetto browser indipendente. Non misura lo stato di avanzamento o la qualità grafica di altri prodotti.

## Per giocare

Apri il sito distribuito oppure scarica [il singolo HTML](dist/index.html) con il pulsante di download di GitHub e aprilo in un browser moderno che consenta JavaScript locale. Se il browser gestito vieta i file locali, puoi servire solo il bundle con `python3 -m http.server 4173 --bind 127.0.0.1 --directory dist` da questa cartella e aprire `http://127.0.0.1:4173/`. L’anteprima del codice su GitHub non esegue il gioco.

| Azione | Tastiera e mouse | Touch |
| --- | --- | --- |
| Movimento sul piano | WASD o frecce | Leva sinistra |
| Attacco ravvicinato, ripetibile tenendo premuto | Spazio o clic sinistro | Colpisci |
| Schivata nella direzione di marcia | Maiusc, Q o clic destro | Schiva |
| Scrigno, scale | E o pulsante a schermo | Pulsante contestuale |
| Pausa e guida | Esc o pulsante pausa | Pausa |
| Ripresa | R o menu pausa | Menu pausa |

Avanza verso destra. Evita il cerchio dell’affondo appena le mandibole si aprono. La nicchia sul lato vicino dell’arena contiene un unguento facoltativo. Dopo lo scontro torna al centro del passaggio, raggiungi la luce e attendi che la voce svanisca prima di usare la scala. La ripresa conserva i nemici sconfitti e le tappe concluse finché la pagina rimane aperta. Ricaricando si ricomincia.

## Requisiti e accessibilità

- HTML, CSS, JavaScript, Canvas 2D, WebP, Pointer Events e finestre di dialogo native. Il suono via Web Audio è facoltativo e parte disattivato. Font già presenti sul dispositivo. Nessun backend, cookie, analisi, salvataggio remoto o richiesta di risorse di rete.
- Italiano e inglese. Sottotitoli sempre visibili, avvisi in testo e con forme, indicatore di salute a segmenti, supporto da tastiera e pausa quando la pagina perde il fuoco. Attiva movimento ridotto da Comandi o Pausa. La preferenza di sistema imposta il valore iniziale e limita particelle, oscillazioni, impatto e distorsione.
- La navigazione nello spazio e il combattimento rimangono visivi. Niente modalità interamente non visiva, rimappatura o controller. Nessun salvataggio tra sessioni. Nessuna garanzia di compatibilità con lettori di anteprime HTML. Collaudo previsto in Chromium, da estendere a Safari, Firefox e dispositivi fisici.

## Riproduzione

Dalla cartella `web/first-descent`, usa Python 3.12 e Node 24. Per la sola build basta la libreria standard di Python. Il bundle è versionato e deve coincidere byte per byte con la ricostruzione.

```sh
python3 build.py
node --test tests/*.test.cjs
python3 -m unittest discover -s tests
git diff --exit-code -- dist/index.html
```

Per il test browser su Linux x86_64 usa Chrome o Chromium e un ambiente virtuale Python 3.12. I pacchetti in `tests/requirements.txt` sono esclusivi dei test, con versioni e digest bloccati. Se necessario, imposta `CHROME` sul percorso dell’eseguibile.

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r tests/requirements.txt
python3 tests/play.py --recovery
```

Il test serve solo `dist/index.html` su una porta locale temporanea al percorso `/eidolon-web/`. Per ripetere sul sito usa `python3 tests/play.py "$URL" --recovery` con l’URL HTTPS restituito dal deploy, inclusa la barra finale. Aggiungi `--shots CARTELLA` per salvare le schermate fuori dal pacchetto.

## Pages

[Workflow](../../.github/workflows/first-descent-web.yml) su runner standard Ubuntu. Le PR eseguono solo test e build. Nel repository pubblico dedicato `eidolon-game/eidolon-web` il push su `release/web` o l’avvio manuale da quel ramo autorizzano il deploy. Sorgente Pages impostata su GitHub Actions. Il pacchetto di Pages contiene solo `dist/index.html`. Il job di pubblicazione ha i permessi Pages e OIDC, senza checkout. Confronta il digest del sito con quello della build e passa l’URL restituito a un job separato che completa l’estratto in browser. Verificare anche la pagina dall’esterno prima di comunicare il link. Non sono richiesti servizi a pagamento o segreti personalizzati.

## Origine e licenze

© 2026 titolari dei diritti del progetto EIDOLON. Tutti i diritti riservati. Nessuna licenza open source concessa. Restano validi i diritti previsti dalla piattaforma GitHub.

Testi e meccaniche sviluppati per questo estratto del capitolo 2. Titolo, veduta delle Catacombe e texture di pietra in `assets/` sono immagini originali generate con OpenAI ImageGen per questa demo, senza immagini di riferimento, e codificate in WebP. Interfaccia, emblema, personaggi, animazioni articolate, effetti e suoni sintetizzati sono creati nel codice del prototipo. Nessun font distribuito, campione, pacchetto di asset esterno o materiale della build del gioco. Le dipendenze di sviluppo e le azioni GitHub mantengono le rispettive licenze e restano fuori dal pacchetto.
