# Riferimenti esterni per il verso degli strati

Materiale privato di ricerca. Il pacchetto contiene istruzioni, codice, elenco delle coordinate, metadati essenziali e impronte. Non contiene TAC, superfici, pile, previsioni o immagini. La cartella che si può sottoporre a uno stimatore cieco è solo `anonimi` generata dalla ricostruzione. I file di coordinate e riferimento restano separati.

La selezione ha impronta SHA-256 `124d5d451223d4f57f3ce62d6d0fdbd0800bfba5fba02e4b3e1c1dfee81875a3`. Il piano locale e le scelte effettuate prima di accedere alle intensità sono documentati in [PIANO.md](PIANO.md). I dati sono stati prelevati dal [catalogo pubblico del concorso](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/metadata.min.json). I percorsi, relativi alla [radice pubblica](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/), sono registrati in `sources.json` e `objects.json`.

## Controllo delle fonti

Su 51 posizioni iniziali, 43 hanno un riferimento utilizzabile e 8 sono escluse. Le correlazioni indicate sono i minimi fra le finestre ammesse. La correlazione direzionale è il minimo dei quattro confronti dopo l'orientamento della normale. Le tre colonne Z riportano quote esclusive in voxel, rispettivamente per i cubi ammessi, tutti gli ingombri delle tessere pianificate e il limite superiore con margine di 128 voxel.

| Rotolo | Volume | Casi | Centrale | Direzionale | Z cubi | Z tessere | Limite Z |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0306B | 20250521133212 | 22 | 0,998766 | 0,774258 | 10368 | 10405 | 10470 |
| PHerc0343 | 20250521140437 | 19 | 0,999751 | 0,960932 | 11008 | 11002 | 11870 |
| PHerc0841 | 20250821151531 | 2 | 0,999966 | 0,985996 | 12800 | 12805 | 12805 |

La correlazione controlla il riferimento. La prestazione del metodo da valutare resta da misurare separatamente. L'orientamento richiesto è l'indice crescente della pila pubblicata. I ritagli della stessa scansione possono essere correlati. Sul terzo rotolo solo due delle tre posizioni iniziali superano il controllo, una per ciascuna griglia utilizzabile.

Le otto esclusioni derivano tutte dal controllo centrale sotto 0,90. I 43 riferimenti validi coprono 176.128 punti e hanno tutti lo stesso fattore di orientamento rispetto alla griglia. Il prodotto colonna × riga in XYZ richiede il segno −1, quello calcolato in ZYX richiede +1. Questo insieme da solo non consente di provare la risposta ai due possibili versi nativi.

## Ricostruzione locale

Testato con Python e le dipendenze in `requirements.txt`. Impostare un solo thread per BLAS e OpenMP. Eseguire i comandi da questa directory con una directory di destinazione nuova.

~~~text
python test_references.py
python ricostruisci.py prova --download --reselect
python ricostruisci.py prova --verify
python independent_check.py prova
~~~

Con una cache locale completa si può ripetere il controllo senza connessione.

~~~text
python ricostruisci.py altra_prova --local --cache prova/cache --reselect
python independent_check.py altra_prova --cache prova/cache
~~~

La ricostruzione usa 135.517.803 byte di contenuto su 125 oggetti. Nella verifica iniziale sono stati prelevati 135.636.535 byte, inclusi i metadati di inventario. Le risposte HTTP senza oggetto valido non sono conteggiate. I file generati `riferimenti.json` e `riferimenti.csv` riportano nomi, coordinate e orientamenti. Il campo `sign` si riferisce al prodotto colonna × riga in coordinate ZYX. Il campo `native_xyz_sign` riferisce la stessa scelta al prodotto vettoriale calcolato in XYZ e ha quindi segno opposto. L'asse `normal_zyx` ha già il verso desiderato.

I test sintetici includono entrambe le parità del numero di strati e i due versi. Il controllo indipendente usa direttamente le coordinate XYZ con un'altra formula di interpolazione e ricontrolla anche il limite superiore delle tessere complete.

## Attribuzione

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge. [Registro AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) e [licenza CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Sono stati estratti blocchi e convertite le geometrie in coordinate, versori e statistiche di registrazione. Prima di ogni eventuale divulgazione consultare i [termini del progetto](https://scrollprize.org/faq).
