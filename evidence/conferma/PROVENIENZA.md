# Nuova verifica della direzione degli strati

28 dicembre 2026. **75 cubi disponibili su 80 aree scelte**. Si tratta di nuovi ritagli di due frammenti e due rotoli già usati nella ricerca. La prova riguarda il verso d’incremento degli indici di una pila pubblicata. Non identifica necessariamente il lato scritto del papiro. Non viene misurata la leggibilità, né viene ricavato alcun testo.

## Che cosa contiene questa cartella

Questo pacchetto contiene i programmi, i riferimenti alle fonti pubbliche e i controlli. Non comprende scansioni, immagini, etichette, previsioni o pesi di modello. Il [piano locale](PIANO.md) e le 80 coordinate in `selection.json` sono stati fissati prima di richiedere i valori dei nuovi ritagli. La lista è ordinata con un’impronta deterministica delle coordinate. La codifica separa gli ingressi dai riferimenti ma non è una misura crittografica di riservatezza. Durante una verifica passare al metodo soltanto i tensori nella cartella `anonimi`. Nessun identificativo o altro campo del riferimento deve entrare nella previsione. Riservare il contenuto della cartella principale a chi valuta i risultati.

| Campione | Ricostruzione | Livello | Passo µm | Accettati | Centro r minimo | Differenze r minimo | Fra livelli r minimo | Z escluso / guardia L0 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| PHerc0009B | 20250820154339 | 2 | 9,604 | 16 / 20 | 0,99990 | 0,99642 | 0,99996 | 18944 / 19280 |
| PHerc0500P2 | 20250526151718 | 2 | 8,86 | 19 / 20 | 0,99595 | 0,98227 | 0,99831 | 18432 / 18602 |
| PHerc0800 | 20250521135224 | 0 | 8,64 | 20 / 20 | 0,99980 | 0,98001 | – | 13056 / 16070 |
| PHerc0211 | 20250821151803 | 0 | 9,362 | 20 / 20 | 0,99988 | 0,96302 | – | 9088 / 12816 |

Z indica la massima quota esclusiva dei cubi accettati nel reticolo di livello 0. La guardia è la parte intera di due terzi della profondità meno 128 voxel. Le intere tessere delle pile sono state sottoposte al controllo sul terzo superiore, anche dove si usano solo 64 × 64 punti. Le indicazioni esplicite del [premio sull’inchiostro 3D](https://scrollprize.org/prizes#3d-ink-detection-prize) valgono per i rotoli elencati dal bando. Qui si applica un margine aggiuntivo anche ai due frammenti. Non si esegue addestramento.

Sono stati confrontati 417.111 punti di controllo. La colonna del centro riporta la correlazione di Pearson fra il centro della pila e i valori interpolati nella TAC. Per le differenze si misura la correlazione di quattro coppie di strati ai due lati della superficie, dopo averne attribuito il verso. Il minimo è calcolato su tutte le aree e tutte le distanze del gruppo. Il confronto fra livelli è disponibile per i soli frammenti. I dettagli sono fissati nel piano. Queste cifre verificano l’affidabilità del riferimento numerico e non misurano il successo di Lamina.

**Esclusi senza sostituzione** · 013 (PHerc0009B), 022 (PHerc0500P2), 034 (PHerc0009B), 041 (PHerc0009B), 052 (PHerc0009B). Il file `missing.json` elenca 5 casi con HTTP 404 su almeno un oggetto necessario durante l’acquisizione. Un oggetto assente non è trattato come uno strato valido di zeri. Per ricostruire la stessa prova si mantiene l’esclusione anche se la risorsa divenisse accessibile in seguito. Le altre eventuali esclusioni sono indicate nel rapporto di valutazione.

## Scelta e disgiunzione

I dati storici usati per escludere sovrapposizioni sono memorizzati in `sources.json`. Vi figurano 18 cubi di PHerc0009B, 14 di PHerc0500P2 e 24 per ciascuno degli altri due rotoli. Si aggiungono 8 e 4 precedenti finestre bidimensionali dei frammenti e le chiavi degli oggetti CT e delle pile usati come controlli. Gli altri gruppi censiti, incluse le griglie w035, hx4 e i test su due superfici, appartengono ad altre scansioni. Il controllo riguarda il materiale di ricerca locale documentato e non esclude usi da parte di terzi.

Le origini delle nuove TAC sono allineate a blocchi interi. Ciascuna acquisizione impiega un oggetto 128³ di byte non compressi. Per i frammenti la finestra di verifica corrisponde a 128 × 128 punti a risoluzione nativa e il controllo del verso è svolto nella porzione di un blocco L0 interno al ritaglio L2. Per i rotoli la finestra occupa 64 × 64 punti L0 interni a un nuovo blocco CT. La parte restante della tessera di controllo di 128 × 128 in questo caso non è analizzata. Le 80 aree sono separate dai cubi precedenti del medesimo volume e fra loro, senza voxel CT condivisi. Alcune regioni si toccano sul bordo. Le finestre precedenti sono protette anche da un involucro della geometria con margine per la profondità di campionamento. Non si riutilizza nessuna tessera delle pile. Cubi non sovrapposti di un medesimo rotolo non equivalgono a osservazioni statisticamente indipendenti.

La selezione geometrica premia copertura spaziale e margine dal bordo. Nei rotoli procede per turni fra i segmenti, con distanza minima ridotta da 512 a 128 voxel se necessario. La distanza è calcolata dalle origini dei cubi già selezionati e delle prove precedenti. Si usano esclusivamente scale e griglie delle superfici. Nessuna etichetta d’inchiostro o valore di un predittore viene letto dai selettori. Il codice di selezione e gli elenchi storici congelati consentono di replicare la scelta completa.

## Procedura

Python 3.12.14, NumPy 2.3.5 e Pillow 13.0.0. La sola acquisizione esplicita con `--download` usa HTTPS, in lettura anonima sul bucket pubblico indicato sotto. Non invia credenziali e non segue reindirizzamenti. I comandi vanno eseguiti dalla cartella del pacchetto. Sostituire `prova` con una directory nuova. Il controllo indipendente rilegge le sorgenti, quindi conservare la cache.

~~~text
python -m pip install -r requirements.txt
python test_references.py -v
python ricostruisci.py prova --download --reselect
python ricostruisci.py prova --verify
python independent_check.py prova
~~~

Con una cache locale completa si può invece ricostruire senza connessione.

~~~text
python ricostruisci.py altra_prova --local --cache prova/cache --reselect
python independent_check.py altra_prova --cache prova/cache
~~~

`--reselect` ripete l’intero ordinamento geometrico e controlla che coincida con la lista congelata. Senza questa opzione resta comunque obbligatoria la verifica di non sovrapposizione prima di produrre i file. Il programma `independent_check.py` è autonomo rispetto agli altri moduli di questo pacchetto. Ricalcola i punti in coordinate cartesiane, le normali, le correlazioni e il confronto tra risoluzioni usando formule di interpolazione separate. I test sintetici controllano i due ordini, le profondità pari e dispari, un esempio privo di segnale e i limiti della zona autorizzata.

La ricostruzione da zero richiede 342.351.760 byte di contenuto su 236 risorse, elencate in `objects.json` con lunghezza e impronta SHA-256. Nell’acquisizione originale sono stati richiesti 321.456.277 byte di contenuto includendo gli oggetti validi appartenenti a casi poi esclusi e riutilizzando le geometrie già disponibili. Le risposte 404 non sono conteggiate. La cache usa come nome l’impronta SHA-256 della chiave S3 codificata in UTF-8. Conservare terminatori di riga LF o CRLF.

### File ricostruiti

* `anonimi/NNN.npy` è il solo ingresso consentito per il programma di previsione. Si tratta di 128 × 128 × 128 valori uint8 in ordine Z,Y,X, senza altra informazione. Gli identificativi esclusi mancano dalla sequenza.
* `riferimenti.json` separa `cases` ed `excluded`. Ogni caso valido ha `file`, `sample`, `volume`, `segment`, `level`, `spacing_um`, `origin_zyx` e `normal_zyx`. L’origine è il primo voxel incluso, in coordinate del livello indicato. La normale è la media rinormalizzata dei versori dell’intera finestra, diretta verso gli indici crescenti della pila. Il verso concorda con una stima se il prodotto scalare è positivo. Il campo `sign` si riferisce unicamente all’orientamento della convenzione usata internamente per le tangenti.
* `riferimenti.csv` è una tabella ridotta dei soli casi validi. `ct_sha256` si riferisce ai valori binari contigui Z,Y,X senza l’intestazione del file NPY.

## Provenienza e condizioni

L’[archivio AWS Open Data](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/), il [catalogo del progetto](https://scrollprize.org/data) e la [licenza del bucket](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/LICENSE.txt) indicano [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Impiego privato di ricerca non commerciale. Conservare attribuzione, collegamento alla licenza e descrizione delle modifiche. Verificare [i termini di divulgazione](https://scrollprize.org/faq) prima di rendere pubblici eventuali risultati. Nessuna proposta, immagine o trascrizione è stata presentata.

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge. Sono stati estratti blocchi e trasformate le geometrie in coordinate, versori e statistiche di registrazione secondo la procedura descritta.
