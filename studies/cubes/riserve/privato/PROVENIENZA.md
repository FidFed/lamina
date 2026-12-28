# Prova privata su altre aree di sette rotoli

Aprire soltanto dopo aver completato e registrato le previsioni cieche. Per la previsione si sottopone unicamente la cartella anonimi con file numerici NPY. Questa directory contiene le coordinate private e il materiale per riprodurre la verifica. Non contiene TAC, superfici, pile, previsioni o immagini.

La selezione ha impronta SHA-256 `a5c54ea248fa251a206c26e5cfb07e11253bb0fbf12aeeeabb83b45724777583`. Il piano locale e le scelte effettuate prima di accedere alle nuove intensità sono documentati in [PIANO.md](PIANO.md). I dati sono stati prelevati dal [catalogo pubblico del concorso](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/metadata.min.json). I percorsi, relativi alla [radice pubblica](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/), sono registrati in `sources.json` e `objects.json`.

## Controllo delle fonti

Su 89 posizioni iniziali, 82 hanno un riferimento utilizzabile e 7 sono escluse. Cause di esclusione, anche concomitanti, 7 per correlazione centrale insufficiente, 1 per correlazioni direzionali deboli o discordanti. Le correlazioni indicate sono i minimi fra le finestre ammesse. La correlazione direzionale è il minimo dei quattro confronti dopo l'orientamento della normale. Le tre colonne Z riportano quote esclusive in voxel, rispettivamente per i cubi ammessi, tutti gli ingombri delle tessere pianificate e il limite superiore con margine di 128 voxel.

| Rotolo | Volume | Casi | Centrale | Direzionale | Z cubi | Z tessere | Limite Z |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0306B | 20250521133212 | 16 | 0,999915 | 0,929091 | 10368 | 10424 | 10470 |
| PHerc0343 | 20250521140437 | 16 | 0,999902 | 0,848380 | 10880 | 10938 | 11870 |
| PHerc0800 | 20250521135224 | 2 | 0,999899 | 0,987085 | 11776 | 11809 | 16070 |
| PHerc0211 | 20250821151803 | 5 | 0,999944 | 0,988528 | 8960 | 9246 | 12816 |
| PHerc1447 | 20250521151220 | 12 | 0,994989 | 0,991665 | 7040 | 7085 | 16070 |
| PHerc0172 | 20241024131838 | 15 | 0,999877 | 0,962542 | 13440 | 13432 | 13872 |
| PHerc0139 | 20250728140407 | 16 | 0,999792 | 0,905347 | 7936 | 7943 | 13854 |

La correlazione controlla il riferimento. La prestazione del metodo da valutare resta da misurare separatamente. L'orientamento richiesto è l'indice crescente della pila pubblicata. Sono nuove regioni di oggetti già usati. I ritagli della stessa scansione non costituiscono campioni statisticamente indipendenti. La scarsa disponibilità geometrica limita in particolare la portata delle osservazioni su PHerc0800 e PHerc0211.

## Ricostruzione

Testato con Python e le dipendenze in `requirements.txt`. Impostare un solo thread per BLAS, OpenMP e Blosc. Eseguire i comandi da questa directory con una directory di destinazione nuova.

~~~text
python test_references.py
python ricostruisci.py prova --download --reselect
python ricostruisci.py prova --verify
python independent_check.py prova
~~~

Con una cache locale completa si può ripetere il controllo senza connessione.

~~~text
python ricostruisci.py altra_prova --local --cache prova/privato/cache --reselect
python independent_check.py altra_prova --cache prova/privato/cache
~~~

La ricostruzione usa 266.552.578 byte di contenuto su 325 oggetti. Nella verifica iniziale sono stati prelevati 223.999.656 byte, riusando i soli metadati e griglie locali. Le risposte HTTP senza oggetto valido non sono conteggiate. Le tessere compresse Blosc sono controllate sia come payload di origine sia come volume di destinazione. Gli indirizzi già conosciuti sono congelati insieme ai rispettivi volumi e ingombri di esclusione, senza richiedere nuovamente dati di intensità storici.

La chiave privata si trova nei file `privato/riferimenti.json` e `privato/riferimenti.csv` generati. Il campo `sign` si riferisce al prodotto colonna × riga in coordinate ZYX. Il campo `native_xyz_sign` riferisce la stessa scelta al prodotto vettoriale calcolato in XYZ e ha quindi segno opposto. L'asse `normal_zyx` ha già il verso desiderato. I test sintetici includono entrambe le parità del numero di strati e i due versi. Il controllo indipendente ricostruisce le coordinate cartesiane, ricontrolla inclusioni ed esclusioni con un'altra formula di interpolazione e controlla la disgiunzione degli ingombri completi.

## Attribuzione

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge. [Registro AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) e [licenza CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Sono stati estratti blocchi e convertite le geometrie in coordinate, versori e statistiche di registrazione. Prima di ogni eventuale divulgazione consultare i [termini del progetto](https://scrollprize.org/faq).
