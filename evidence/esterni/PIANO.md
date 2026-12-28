# Verifica dell’ordine degli strati su altri tre rotoli

Protocollo locale del 28 dicembre 2026. La selezione è stata studiata e provata sulle sole geometrie prima di congelare l’elenco, senza aprire intensità, risultati del metodo, immagini di inchiostro o pesi. I file selezionati provengono dal [catalogo pubblico del concorso](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/metadata.min.json). Si conserva l’impronta delle coordinate prima di richiedere le intensità. Il registro è privato.

## Oggetti e geometrie

Il catalogo riporta 43 rotoli e 17 frammenti. Scartati i frammenti e gli otto rotoli delle precedenti prove di riferimento diretto, restano tre rotoli con griglia tifxyz, pila ordinata e volume della stessa ricostruzione all’interno di 7,5–11,5 µm. In nessuno dei tre il catalogo riporta un asse umbilicus nella scansione usata. Sono tre oggetti distinti. I ritagli della stessa scansione possono essere correlati.

| Rotolo | Volume | Passo in µm | Strati | Segmenti considerati |
| --- | --- | ---: | ---: | --- |
| PHerc0306B | 20250521133212 | 8,64 | 31 | 20261028110559 |
| PHerc0343 | 20250521140437 | 8,64 | 31 | 20261007213123 |
| PHerc0841 | 20250821151531 | 9,366 | 28 | 20260220213127, 20260220214732 |

Per PHerc0306B si mantiene la ricostruzione non compressa, come negli altri due rotoli. L’altra ricostruzione della stessa scansione viene esclusa. Su PHerc0841 la terza griglia 20260221022814 è fuori già in base al minimo z del rettangolo di ingombro, senza leggerne le coordinate.

## Separazione delle aree

Usare per ogni caso un solo cubo nativo di 128³ allineato alla griglia dei blocchi. Sia D la profondità e sia G la parte intera di 2D/3 meno 128 voxel. La massima quota esclusiva ammessa è G sia per il cubo sia per l’intera tessera 128 × 128 della pila scaricata. Si riserva quindi il terzo superiore con un margine aggiuntivo anche su questi rotoli, esterni ai tredici elencati nel [bando](https://scrollprize.org/prizes).

Il controllo riguarda tutti i vertici in grado di contribuire all’interpolazione bilineare di ciascuna tessera. Si usa il massimo z di tali vertici come limite superiore per la posizione centrale, per convessità. Con N strati a distanza unitaria l’escursione massima lungo la normale è R = (N − 1)/2. L’ultimo voxel richiesto dalla trilineare è al massimo floor(zmax + R) + 1. Riservare anche un ulteriore voxel, cioè richiedere floor(zmax + R) + 3 ≤ G. I vertici mancanti con terna (-1,-1,-1) sono ammessi solo fuori dalle interpolazioni dei 4.096 punti osservati. Non aumentano il limite superiore. Verificare anche la base e i due assi trasversali per i vertici presenti.

Rispetto al controllo precedente, questo calcolo conserva il margine di 128 voxel ed esplicita il mezzo voxel delle pile pari. Sono cambiate la prudenza supplementare sugli arrotondamenti e l’ammissione delle sentinelle nelle zone non usate di una tessera. La verifica geometrica preliminare su PHerc0841 ha motivato queste due scelte. Esigere una tessera interamente popolata avrebbe escluso tutte le aree di questo rotolo. Accettare le sentinelle con il vecchio arrotondamento avrebbe lasciato un solo cubo. Con queste regole rimangono tre cubi, con due segmenti rappresentati.

## Scelta anonima

Esaminare tutti gli scostamenti interi da 0 a 64 per entrambi gli assi della finestra di 64 × 64 nella propria tessera di 128 × 128. Tutti i punti e i quattro vertici di ciascuna interpolazione devono essere validi. Usare i centri dei pixel e la scala pubblicata. Richiedere margine interno al cubo di almeno 12 voxel per ogni punto e norma della media dei versori di almeno 0,80. Nessun criterio dipende dal loro verso. Per ogni combinazione di cubo e tessera massimizzare il minimo margine arrotondato per difetto al millesimo, a parità scegliere la minore riga e poi colonna.

Prendere fino a 24 cubi per rotolo, a turno fra i segmenti in ordine crescente, con distanza minima fra origini dapprima di 512 voxel poi 384, 256, 192, 128. Privilegiare la distanza dai precedenti, poi il margine, infine le coordinate di riga e colonna più basse. Per lo stesso segmento richiedere distanza massima fra le differenze assolute di riga e colonna almeno pari alla metà della distanza minima corrente. Non riutilizzare alcun cubo o tessera. I blocchi TAC non hanno voxel in comune. Le sole finestre osservate delle pile restano ciascuna all’interno del proprio cubo, compresi gli scostamenti di controllo e la relativa interpolazione. Le parti non osservate di tessere diverse possono corrispondere ad aree vicine o comuni. La selezione si arresta con errore se lascia posizioni distinte ammissibili prima della quota. La prova geometrica dà 404, 165 e 3 posizioni disponibili e quindi 24, 24 e 3 assegnazioni rispettivamente. Assegnare numeri a tre cifre con l’ordinamento deterministico SHA-256 implementato in select_holdout.py.

## Riferimento indipendente e confronto previsto

Ricalcolare nei punti osservati le due tangenti della griglia e il loro prodotto vettoriale colonna × riga in coordinate Z,Y,X. Orientare il versore medio rinormalizzato secondo l’indice crescente della pila pubblicata. Confrontare le intensità della pila con la trilineare della TAC su tutti i 4.096 punti. La correlazione centrale deve essere almeno 0,90. Le correlazioni delle differenze a distanza 1, 2, 4 e 6 devono concordare nel segno e avere modulo almeno 0,50. Per profondità pari si usano la media dei due strati centrali e scostamenti maggiorati di 0,5 voxel da ciascun lato. Il fattore registrato in sign moltiplica il prodotto colonna × riga calcolato direttamente in ZYX. Il fattore native_xyz_sign moltiplica il prodotto colonna × riga calcolato in XYZ e vale quindi −sign. Non si presume che la pila documenti quale sia la faccia scritta del papiro.

Un oggetto HTTP 404, una TAC costante o il fallimento dei controlli di concordanza lasciano una posizione vuota, registrata senza sostituzione. Gli altri errori fermano la preparazione. Nessuna selezione in funzione della previsione.

Conservare soltanto i tensori numerati uint8 Z,Y,X di forma 128³ nella cartella anonima. La verifica indipendente è locale e separata. Il confronto principale affidato all’altro programma è il metodo già fissato in riprovare/blind.py tramite entry/local_order.py con soglia 0,003, senza accesso a coordinate, griglie o riferimenti. La variante a due scale ha funzione solo secondaria. Qui non viene eseguito alcuno dei due metodi. Non si pubblicano file, immagini o testo.
