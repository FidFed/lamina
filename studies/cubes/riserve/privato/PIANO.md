# Nuove aree per la verifica del verso degli strati

Protocollo locale privato del 28 dicembre 2026. La fase di scelta usa esclusivamente metadati, piani storici, registri delle richieste e coordinate geometriche. Le quantità disponibili sono state verificate prima di scegliere definitivamente le regole e prima di accedere alle nuove intensità. Si congela la lista delle coordinate con impronta SHA-256 prima del primo scaricamento TAC o di pila. Nessun addestramento. Nessun risultato o previsione del metodo entra nel calcolo dei riferimenti.

## Materiale

Sette rotoli già studiati in altre aree, nessun frammento. Si usano esclusivamente ricostruzioni originali a livello 0 del catalogo Vesuvius Challenge con griglia tifxyz e pila ordinata corrispondenti allo stesso volume. I controlli misurano il recupero del verso crescente della pila pubblicata. L’orientamento della superficie scritta rimane una domanda distinta.

| Rotolo | Volume | Passo in µm | Segmenti | Vecchi cubi | Vecchie tessere | Piano |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| PHerc0306B | 20250521133212 | 8,64 | 1 | 24 | 24 | 16 |
| PHerc0343 | 20250521140437 | 8,64 | 1 | 24 | 24 | 16 |
| PHerc0800 | 20250521135224 | 8,64 | 6 | 44 | 44 | 2 |
| PHerc0211 | 20250821151803 | 9,362 | 1 | 44 | 44 | 7 |
| PHerc1447 | 20250521151220 | 8,64 | 2 | 12 | 12 | 16 |
| PHerc0172 | 20241024131838 | 7,91 | 12 | 12 | 12 | 16 |
| PHerc0139 | 20250728140407 | 9,362 | 5 | 102 | 10 | 16 |

L’inventario storico comprende independent, conferma, orientamento, esterni, rotoli, finestre, coppie e verifica_inchiostro. I registri di quest’ultimo sono usati solo per escludere indirizzi di cubi già prelevati. Le aree scartate dai controlli precedenti rimangono interdette. I 262 blocchi TAC e 170 oggetti di pila sono identificati in sources.json, con gli ingombri tridimensionali. I ritagli della stessa scansione possono essere correlati.

## Separazione fisica e guardia

Un solo cubo nativo di 128³ per caso, allineato al reticolo di archiviazione. Sia D la profondità e sia G la parte intera di 2D/3 meno 128 voxel. La massima quota esclusiva ammessa è G, sia per il cubo sia per l’intera tessera 128 × 128 della pila scaricata. Si riserva il terzo superiore con un margine aggiuntivo su tutti i rotoli.

Per ogni tessera verificare tutti i vertici in grado di contribuire all’interpolazione bilineare. Per convessità, le coordinate di ogni punto sono limitate dagli estremi dei vertici validi. Con N strati a distanza unitaria l’escursione massima lungo la normale è R = (N − 1)/2. Su tutti e tre gli assi l’intervallo conservativo è [floor(min − R) − 1, floor(max + R) + 3), incluse entrambe le celle della trilineare e un voxel ulteriore. Le celle vuote con unica sentinella (-1,-1,-1) sono consentite solo fuori dai vertici usati dalla finestra di verifica. Il limite superiore riguarda tutta la tessera e si controllano anche la base e i due assi trasversali. Mantenere sempre le scale fornite dalle griglie, comprese le piccole differenze di arrotondamento.

Rifiutare qualunque cubo o ingombro di tessera che intersechi un cubo o un ingombro di tessera dei casi storici o degli altri nuovi casi della medesima ricostruzione. Il cubo e la propria tessera di controllo naturalmente si intersecano. Gli intervalli sono semiaperti, possono essere adiacenti e non devono condividere voxel. Controllare anche l’unicità di ogni indirizzo remoto.

## Scelta prima delle intensità

Per PHerc0172 e PHerc0139, che possiedono griglie estese, esaminare per segmento le prime 160 tessere complete del reticolo in ordine di SHA-256 della stringa formata da identificativo del segmento, riga, colonna e parola riserve, separati da trattini. Il limite riduce il costo della scansione geometrica. Sugli altri rotoli esaminare tutte le tessere complete. Su ciascuna considerare le 65 × 65 finestre intere di 64 × 64 interne alla tessera, con interpolazione ai centri dei pixel. Esigere per i 4.096 punti tutti i vertici validi e tangenti non degeneri, distanza minima di 12 voxel dalle sei facce del cubo e norma della media dei versori di almeno 0,80. Nessuna condizione distingue il verso delle normali.

Tenere per ogni coppia cubo e tessera la finestra col maggiore margine minimo, arrotondato per difetto al millesimo, poi la minore riga e colonna. Alternare i segmenti in ordine crescente, con distanza minima dalle origini storiche e appena scelte dapprima di 512 voxel poi 384, 256, 192, 128. Preferire il candidato più lontano dall’origine più vicina, poi il margine, infine riga e colonna crescenti. All’interno dello stesso segmento richiedere distanza fra le finestre nella norma del massimo di almeno metà della soglia corrente. Procedere fino a 16 per rotolo, fermandosi prima se non restano inserimenti validi. È una selezione sequenziale, senza garanzia di massima cardinalità.

La ricognizione ha mostrato che si potrebbero ottenere più cubi su PHerc0800 e PHerc0211 riducendo il controllo alle sole regioni effettivamente osservate. Si mantiene invece il controllo dell’intero ingombro delle tessere. Si aggiunge quindi PHerc0139 come settimo gruppo per raggiungere cinque gruppi pieni. Il piano risultante comprende 89 casi. Assegnare numeri a tre cifre con l’ordinamento deterministico SHA-256 definito in select_holdout.py.

## Registrazione indipendente

Ricalcolare le tangenti di griglia e il loro prodotto vettoriale colonna × riga in coordinate Z,Y,X. Orientare il versore medio rinormalizzato secondo l’indice crescente della pila pubblicata. Confrontare le intensità della pila con la trilineare della TAC su tutti i 4.096 punti. La correlazione centrale deve essere almeno 0,90. Le correlazioni delle differenze a distanza 1, 2, 4 e 6 devono concordare nel segno e avere modulo almeno 0,50. Per profondità pari si usano la media dei due strati centrali e scostamenti maggiorati di 0,5 voxel da ciascun lato. Il fattore sign moltiplica il prodotto colonna × riga calcolato direttamente in ZYX. Il fattore native_xyz_sign moltiplica il prodotto colonna × riga calcolato in XYZ e vale quindi −sign. Una seconda implementazione indipendente controllerà questi valori.

Escludere senza sostituzione le posizioni con un oggetto HTTP 404, TAC costante o controllo di registrazione fallito. Gli altri errori fermano temporaneamente la ricostruzione e non cambiano il campionamento. Decomprimere i dati Blosc dove richiesto dai metadati. Non consultare né produrre previsioni, lettere o inchiostro.

## Separazione delle informazioni

Conservare soltanto i tensori numerati uint8 Z,Y,X di forma 128³ nella cartella anonimi. I riferimenti, le coordinate, le esclusioni e il codice sono separati in privato. Non fornire la chiave o risultati disaggregati prima che le previsioni siano state completate. Nessuna trasmissione o pubblicazione.
