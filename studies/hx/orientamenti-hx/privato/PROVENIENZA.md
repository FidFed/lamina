# Riproduzione privata della prova HX4

Questo pacchetto contiene solo codice, protocollo, impronte, identificatori e coordinate. I valori TAC, le superfici, le normali, il contenuto delle ricostruzioni e le previsioni sono esclusi. **Tenere riservato.** Il piano di selezione e gli URL contengono le identità e il segno radiale di ciascuna posizione. Chi valuta il metodo deve ricevere soltanto la cartella `anonimi` e congelare i propri risultati prima di consultare il resto.

## Che cosa misura

Il controllo usa tre griglie HX4 in sei strisce di nove righe, con due strisce per rotolo. Tutte le griglie provengono dallo stesso archivio, dalla stessa versione di HerculeX e dallo stesso metodo di esportazione. Per ciascuna striscia il piano registra uguale numerosità dei due versi radiali. Il numero di casi effettivi si riduce se mancano blocchi pubblici o si incontrano voti TAC uniformi. Non si scelgono sostituti.

L’esito primario `expected` è il **proxy radiale locale**. Si conserva la normale nativa se il prodotto vettoriale delle derivate rispetto a colonna e riga, in questo ordine e in assi XYZ, punta verso l’asse pubblicato sulla sezione corrispondente. Una direzione opposta richiede l’inversione. `archive_expected` riporta separatamente la concordanza con i vettori originali `nx, ny, nz`. In presenza di una discordanza locale tra asse e vettori d’archivio non si corregge nessuno dei due. Mancano una pila ordinata indipendente e un’etichetta anatomica per determinare quale criterio sia appropriato presso ripiegamenti o pezzi separati.

La selezione ha privilegiato zone geometricamente regolari e con forte componente radiale. Le sei strisce appartengono a tre soli rotoli. La frequenza dei segni e dei disaccordi nell’archivio completo non si può stimare dai casi così scelti. Consultare `PIANO.md` per criteri, soglie, riserve e limiti. Le finestre sono disgiunte anche dagli 88 blocchi preesistenti elencati in `settings.json`. Il pacchetto riporta le esclusioni storiche, senza ricostruire o importare gli studi precedenti.

| Rotolo | ID volume | Pezzi dichiarati | Mosaici dichiarati | Passo TAC |
| --- | --- | ---: | ---: | ---: |
| PHerc0358 | 20250821151737 | 9.448 | 4.338 | 9,362 µm |
| PHerc0826 | 20250821151701 | 6.692 | 3.253 | 9,362 µm |
| PHerc0125 | 20250821151825 | 10.913 | 4.070 | 9,362 µm |

Questi conteggi riguardano il rotolo intero. I file pubblicati non identificano il pezzo di provenienza per vertice. La continuità del ritaglio è controllata con criteri geometrici. Una giunzione regolare fra pezzi diversi può superare quei controlli.

## Esecuzione

Eseguire da questa cartella in un ambiente dedicato. Per la riproduzione si sono usati Python 3.12.14, NumPy 2.3.5 e Pillow 13.0.0 con un solo thread numerico. La verifica del catalogo scarica solo sette file pubblici di metadati. Il comando di ricostruzione delle fonti usa 196 oggetti o intervalli identificati in `objects.json` per 381.764.462 byte complessivi, al netto delle intestazioni e delle richieste di metadati. Le richieste sono sequenziali e senza credenziali.

```sh
python -m pip install -r requirements.txt
python -B test_proxy.py -v
python -B check_catalog.py --download
python -B fetch.py --download
python -B build.py prova --reselect
python -B build.py prova --verify
python -B independent.py prova
```

Il parametro `--reselect` ricalcola le posizioni usando solo vertici, assi e vincoli registrati. I file contenenti intensità non intervengono nella scelta. Il comando `fetch.py --download` riutilizza i file locali già verificati. Non riprova un caso con risposta 404 annotata in `missing.json`, anche se l’archivio nel frattempo lo rendesse disponibile. Questa risposta storica non può essere dimostrata ex novo dai dati rimasti. Per ricostruire senza rete da una cartella `cache` già popolata, sostituire i due download con `python -B check_catalog.py --meta PERCORSO_META` e aggiungere `--cache PERCORSO_CACHE` a `build.py prova --reselect` e `independent.py prova`.

Il nome della directory di destinazione deve essere nuovo. `prova/anonimi/NNN` contiene una TAC `ct.npy` in ZYX uint8 di 224³ voxel e la griglia `mesh` di 8 × 8 vertici in coordinate locali XYZ. Il passo nominale è 16 voxel fra vertici, la scala per entrambi gli assi della griglia è 1/16. Usare passo volumetrico unitario e origine zero sul ritaglio locale. Il rendering comprende 112 × 112 campioni e 17 strati. L’origine XYZ si recupera invertendo le componenti di `ct_origin_zyx` e sommandole a ciascun vertice. Le sole modifiche ai dati sono ritaglio, traslazione intera reversibile della griglia, conversione di contenitore, semplificazione dei metadati e identificatori numerici.

`prova/privato/riferimenti.json` elenca i casi accettati e le esclusioni. I digest sono calcolati sui byte degli array in ordine C, senza intestazioni. La griglia contiene XYZ interlacciati in virgola mobile little endian a 32 bit. L’audit `independent.py` legge le fonti originali senza importare il codice di selezione e ricostruzione. Verifica gli ingombri, le distanze, i nove cubi di voto, tutti i punti e gli estremi dei raggi con margine per l’interpolazione trilineare, entrambi i criteri di direzione e l’esatta corrispondenza dei dati. I test sintetici coprono anche inversioni speculari e disaccordi con le normali pubblicate.

| File | SHA-256 |
| --- | --- |
| `freeze.json` | `6003469c9b84b504ce8f994849fa19777771b77e135ce63d4bfc8c9bf5fa850a` |
| `selection.json` | `6505213e2871d4ba219f87e4c572501a9b20e8038930abe7a7c723b0149bb0ba` |
| `objects.json` | `73e11bede8cda1b9225493d85414e35d5f680d94908cebe7924573410e2c86fd` |
| `prova/privato/riferimenti.json` | `417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f` |

## Provenienza e condizioni d’uso

Le griglie e le normali provengono da [broekzak, HerculeX sheets, revisione d9e4df7](https://huggingface.co/datasets/broekzak/herculex_sheets/blob/d9e4df7959bed7b4882ec2e5f2c2c79e214e9738/README.md), cartella `old`, metodo HX4. L’autore indica che questa versione è deprecata e che le giunzioni possono essere approssimative. I segmenti richiamano [HerculeX di adambetka2, revisione eace0b2](https://github.com/adambetka2/HerculeX/tree/eace0b23ac4e9f95d10d185f08be743f0d0af961). Gli URL completi e i byte richiesti sono identificati in `objects.json` e `metadata.json`, i riferimenti di volume e asse sono in `settings.json`. I campioni TAC e gli assi provengono dai [dati Vesuvius Challenge](https://scrollprize.org/data) tramite il [catalogo AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/).

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge.

La scheda del dataset e il [file di licenza AWS](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/LICENSE.txt) indicano [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Mantenere l’attribuzione e la descrizione delle modifiche, limitarsi all’impiego non commerciale e rispettare le [condizioni di divulgazione](https://scrollprize.org/faq) e le [aree di riserva indicate dal concorso](https://scrollprize.org/prizes#3d-ink-detection-prize). Non si rivendicano risultati di lettura né si includono dati a tale scopo.
