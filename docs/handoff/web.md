# Prima Discesa · Prototipo web

## Claim · 2026-12-17

- Area e owner — demo browser e relativa pipeline, Codex Web. Nessun nuovo reparto numerato.
- Ramo `feature/web-prima-discesa` da Tools `integration/studio` a `b0b03fccc9dc76cc0334e08ba75d9e24e3578315`. Collegamento alla PR nella sezione di consegna.
- Percorsi esclusivi — `web/first-descent/`, `.github/workflows/first-descent-web.yml` e questo handoff. Niente modifiche a file o workflow esistenti.
- Dipendenze in lettura — Docs `de96384c68a9758321e43a21de5183cd3a79432e`, Game `82dc0451c7f00ea090249fa4dfb22e7941da0ac7`. Riferimenti di lavorazione sui rami `studio/cloud-foundation` di Docs `bfd1fdc`, Game `863c0e1`, Tools `fbe3975`. Canone, capitolo 2, e specifica di `abyss_001`. Nessun import di codice o asset.
- Obiettivo — estratto del piano 1 con ritorno in superficie, giocabile offline. Verifiche previste su browser desktop e touch emulato, isolamento dell’output e Actions.

## Decisioni e conflitti

D001–D010 e handoff 00 restano i riferimenti. Docs #21 a `61055e5` è aperta, senza approvazione. Nessuna adozione delle sue proposte. Nessuna dipendenza da Gola. Restano esterni integrazione e gameplay Unreal, revisione visiva, ambiente e packaging Win64. Nessuna rivendicazione delle milestone del gioco.

Nessuna sovrapposizione rilevata nei rami o nelle PR aperte, inclusa Tools #16. Un conflitto di proprietà torna alla direzione senza riscrivere il lavoro altrui. Pubblicazione prevista solo dal repository dedicato e solo per il bundle della demo. Creazione del repository bloccata dai permessi GitHub. Nessun sito esistente da riconfigurare.

## Consegna · 2026-12-17

**Owner e stato.** Codex Web, [Tools PR #18 in bozza](https://github.com/eidolon-game/eidolon-tools/pull/18). Claim `a7358129e1fa79b8a7fedd58e4e59956069ef991`. Gioco e bundle `e7f6f034b5cabf8dc57788f8d31603cb503d9f13`. Candidato completo con pipeline e istruzioni `90166235ad74d16f5f404bdd4d28becc0e8fc1de`. Consegna su ramo dedicato. Nessun merge richiesto.

**Verifica di coordinamento.** Basi invariate, PR di integrazione ancora aperte Docs #15, Game #21 e Tools #12. Il canone ha blob `1472f5be51fcfff4c7020d14cc70ab1723ac8104`. Riletto il nuovo head di Docs #21 a `f911ee84832cf6752b9dedcb3bec52d6c6c9a53c`, aperta senza review. Verificati Game #30 a `72562e3` e #31 a `b679e17`, Tools #16 a `42858e4` e relativi percorsi. Nessun conflitto con il prototipo e nessuna importazione da quelle proposte.

**Fatto.** Dopo la registrazione alla Gilda, Kael attraversa il piano 1, con 52 celle, due avversari in sequenza, segnali d’attacco e schivata, nicchia facoltativa, cancello, anomalia e ritorno. Il dormitorio precede la scena a casa. La ripresa vale per la sessione. Italiano e inglese, audio sintetizzato opzionale e movimento ridotto. [Guida e provenienza](../../web/first-descent/README.md). Immagini originali generate con ImageGen, disegni e audio procedurali. Diritti riservati EIDOLON. Nessuna risorsa esterna runtime.

**Output verificato.** [Solo index.html](../../web/first-descent/dist/index.html), 1.013.649 byte. SHA-256 `72c18862a7fa5b24ab039decb51623be0a0d0efde28ba30737f36ab5591801de`. La copia recuperata da GitHub coincide byte per byte. L’esportazione del repository dedicato riparte con cronologia propria e 16 file ammessi. Pages riceve solo il file finale. Esclusi altri progetti, handoff, configurazioni, cronologie e file di lavoro.

| Prova | Risultato |
| --- | --- |
| Layout Tools e validazione workflow con actionlint 1.7.12 | Superati |
| Node 24, Python 3.12 | 5 test della logica e 2 del bundle superati, ricostruzione identica |
| Chromium 156, server locale sotto /eidolon-web/ | 1280×720 tastiera e mouse, inclusa sconfitta e ripresa. Touch emulato 390×844 IT e 844×390 EN con movimento ridotto. Tutti arrivati al finale e al riavvio. Tre immagini decodificate, un’unica richiesta, zero errori |
| Altri formati | Controllati pulsanti, avvio e pausa a 320×568, 568×320, 360×640, 768×1024, 1024×768 e 1920×1080 |
| Esportazione locale | Due commit con radice nuova, 16 file e bundle identico. Rifiuto di un sito preesistente simulato |
| Dispositivi fisici, Safari, Firefox e ascolto audio | Non verificati. L’apertura diretta con file:// è bloccata dal browser gestito |
| GitHub Actions | [Prima esecuzione](https://github.com/eidolon-game/eidolon-tools/actions/runs/50113455401) e [candidato completo](https://github.com/eidolon-game/eidolon-tools/actions/runs/50114524788) superati. Upload e pubblicazione esclusi sulle PR. Test remoto escluso in assenza di deploy |
| Release pubblica | Bloccata. Nessun tag, deploy o URL Pages verificato. Nessun cambio a siti o rami condivisi |

### Comandi dalla radice di Tools

```sh
python3 scripts/validate_project.py ../eidolon-game
cd web/first-descent
python3 build.py
node --test tests/*.test.cjs
python3 -m unittest discover -s tests
python3 tests/play.py --recovery
python3 publish.py
```

Per Playwright usare l’ambiente descritto nella guida. Il comando senza flag verifica l’esportazione senza rete.

### Passaggio mancante per la pubblicazione

La creazione di `eidolon-game/eidolon-web` è stata rifiutata da GitHub con HTTP 403, `Resource not accessible by integration`. Un amministratore autorizzato a creare repository pubblici per l’organizzazione e configurare Pages può eseguire il comando seguente **dalla radice del checkout di questa PR** con Git e GitHub CLI già autenticata.

```sh
python3 web/first-descent/publish.py --publish
```

Lo [script](../../web/first-descent/publish.py) crea soltanto il nuovo repository pubblico, inizializza `release/web`, attiva Pages in modalità Actions e invia il progetto isolato. Si ferma se la creazione viene rifiutata. Non può riutilizzare un repository già presente. La parte remota resta da provare con i permessi necessari. A pubblicazione riuscita registrare SHA di release, URL della run e URL effettivo restituito da Pages. Verificare il digest e l’esito di `live-test`, quindi riaprire l’URL e riprovare la partita.

## Claim · Consegna a chi gestisce Pages · 2026-12-17

- Owner Codex Web, stessa [PR #18](https://github.com/eidolon-game/eidolon-tools/pull/18), ramo `feature/web-prima-discesa` da `d63d3a40c32b505a7c75530cfdb6292fdf139761`. [CI di partenza](https://github.com/eidolon-game/eidolon-tools/actions/runs/50114947187) superata.
- Area limitata a `web/first-descent/publish.py`, test dell’esportazione, istruzioni di consegna e questo handoff. Confermati i riferimenti di integrazione precedenti, nessuna collisione. L’HTML approvato rimane identico.
- Obiettivo — consegnare un pacchetto amministrativo verificabile senza checkout preesistente, seguire il workflow fino alla verifica del sito e riportare solo l’URL effettivo. Il pacchetto è per l’amministratore e resta fuori da Pages.
- Dipendenza e rischio — l’integrazione vede i repository ma non possiede i permessi di amministrazione o Pages. Nessun tentativo di riusare un sito o cambiare i permessi. Nessun cambiamento alle licenze.

## Esito · Kit Pages · 2026-12-17

**Consegna.** Codex Web, Tools `feature/web-prima-discesa` [PR #18](https://github.com/eidolon-game/eidolon-tools/pull/18). Claim `fca7dc5da4ed7a494624058d65c5b9c9e409ed36`, codice `c9c0b2e2fd69886aba3f93ee93c4824342a9eed9`. [GitHub Actions](https://github.com/eidolon-game/eidolon-tools/actions/runs/50116078326) ha superato `verify`. Come previsto su PR, `publish` e `live-test` sono stati saltati. Ricontrollati rami, PR e handoff dei tre progetti. Nessuna interferenza con Game, Docs o Win64. Docs #21 ancora aperta.

**Decisione.** Per eliminare la dipendenza dal checkout di Tools, è disponibile un kit privato autonomo. La [procedura di esportazione](../../web/first-descent/publish.py) è la stessa per entrambe le modalità. Solo i 16 file del prototipo elencati in `PATHS` sono destinati al nuovo repository pubblico. Il launcher, il manifesto del kit e i documenti di coordinamento ne restano esclusi. Solo `index.html` arriva su Pages. Licenze e requisiti invariati, vedi [guida](../../web/first-descent/README.md).

- `Eidolon-Pages.pyz` di 1.513.990 byte, SHA-256 `975ff08caf805cce203c9a1098a1e86771802c5d56be4d9b929fdd930d72968c`. Due generazioni identiche con `python3 web/first-descent/publish.py --kit Eidolon-Pages.pyz` dalla radice di Tools, in destinazioni nuove. Il comando `python3 Eidolon-Pages.pyz` controlla il contenuto in locale senza pubblicare.
- Verificati 5 test Node e 10 Python in Tools. Otto dei test Python coprono l’esportazione e scenari GitHub simulati, inclusi rifiuto 403, archivio alterato, sito diverso, SHA superato e job saltati. Copia estratta collaudata fino al riavvio su Chromium via HTTP locale, tastiera e mouse 1280×720 e touch emulato 390×844 e 844×390. Digest HTML invariato.
- Stato remoto bloccato alla creazione del repository. GitHub ha risposto HTTP 403. All’ultimo controllo l’integrazione non ha permessi di amministrazione o Pages. Nessun rilascio, deploy o URL verificato. Nessuna modifica ad altri siti o rami condivisi.

**Unico passaggio operativo.** Un amministratore abilitato alla creazione di repository pubblici in `eidolon-game`, alla scrittura dei workflow e a Pages esegue dalla cartella del kit con Python 3.12, Git e GitHub CLI autenticata il comando seguente. Su Windows si può usare `py` al posto di `python3`.

```sh
python3 Eidolon-Pages.pyz --publish
```

Lo script si arresta se il repository esiste già. Crea solo `eidolon-game/eidolon-web` con cronologia indipendente e ramo `release/web`. Configura Pages tramite Actions, invia la demo e attende l’esito per circa 15 minuti. Registra SHA di release, run e URL solo dopo il completamento dei controlli. Se interrotto dopo la stampa dello SHA, riprendi la sola verifica con `python3 Eidolon-Pages.pyz --verify SHA_COMPLETO`. Se la creazione è parziale, ispeziona il nuovo repository prima di altre operazioni. Nessun tentativo automatico di sovrascrittura. La sequenza remota richiede ancora una prova reale e la riapertura del link risultante.
