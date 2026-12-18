# Registro di provenienza · Lotto 01

Estratto del registro di provenienza per il checkpoint pubblico. I contributi originali per il lotto seguono COPYRIGHT.md del progetto. I diritti dei terzi e il regime dei dati CC0 rimangono invariati. Nessun acquisto, servizio di rendering esterno, scansione, asset Marketplace, Mixamo, MetaHuman o trasferimento di contenuti da La Gola o da Rattoppo.

## Origini dei file

| Dato | Provenienza verificabile | Uso e condizioni |
|---|---|---|
| Proporzioni e abiti | Docs, ramo feature/character-art, art/characters/first_descent_profiles.json e catalog.json | Specifiche interne proposte. Identità e abiti al primo ingresso. |
| Linguaggio dei materiali | Docs, ramo feature/environment-art, art/environment/art-bible.md e location-catalog.json | Gilda dell’Egida, fortezza civica di Valdris. Interpretazione del lotto, nessuna aggiunta al canone. |
| Testa, collo e mani | [MakeHuman Community](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data), commit a8bc2d54ff0ac92e78ff71431b1023eda42bf482 | Solo dati grafici inclusi nel repository, CC0 1.0 Universal. src/anatomy.py applica i target indicati nel dizionario t alla mesh 3dobjs/base.obj, normalizza le misure e conserva in input/study.json i frammenti utilizzati e riferimenti anatomici. Nessun codice MakeHuman incluso. [Dichiarazione del progetto](input/MakeHuman.md) e [testo CC0](input/CC0.md). |
| Volto e personaggio | src/kael.py, src/surfaces.py | Adattamento anatomico, pigmentazione, occhi, ciocche, sopracciglia, abiti, stivali, cuciture, scheletro, pesi e curve originali. |
| Scorcio e arredo | src/gilda.py, src/banco.py, src/common.py, src/lib.py | Nuova geometria, motivi e mappe originali. Ingombro e disposizione di registro, timbro e calamaio derivano dallo studio interno del reparto 12. Il registro fa parte dell’export B. Le righe di inchiostro sono segni procedurali senza testo di missione. |
| Spallacci | src/kael.py, src/shoulders.py | Pannelli, distribuzione dei pesi, pigmenti e rugosità dell’atlante Spalle 2048 × 1024 realizzati per la revisione 02. |
| Mappe | src/surfaces.py, src/shoulders.py e maps/ | Generate numericamente con seme fisso. Nessuna texture fotografica o di libreria. |
| Movimento R03 e video | r03/src/action.py e filmati R02 e R03 | Animazioni e riprese originali del lotto. Restano applicabili i diritti del progetto e dei dati anatomici indicati sopra. |

Il checkpoint non trasferisce diritti sul progetto. Le registrazioni dei test descrivono gli asset del lotto, inclusi i file di grandi dimensioni conservati separatamente. Le istruzioni per la prova sono in [docs/handoff/18.md](../docs/handoff/18.md).
