# Prova di Lamina su griglie provenienti dallo stesso archivio

Protocollo del 28 dicembre 2026, 15.03 UTC, prima di ricevere i ritagli e prima del recupero delle pile. Il metodo proviene dal [commit pubblico](https://github.com/FidFed/lamina/commit/b93affd7264dce56b2dd262af6dd143c31bcc39a). Un secondo programma usa esclusivamente le coordinate delle superfici. Nessuna previsione indirizza la scelta del campione.

## Ipotesi

Su 12 aree nuove di PHerc. 172, le cui superfici iniziali hanno tutte la stessa origine tifxyz_flattened, la stima locale dalle fibre può conservare o invertire l'ordine più spesso in modo corretto di una scelta costante o di una semplice regola sul verso di un asse della griglia. L’ordine di riferimento si ricava dalla registrazione con le immagini pubblicate. La prova non assegna il recto anatomico e non misura se il recupero del testo migliori.

Il preparatore ha già osservato una separazione sulla geometria globale. Le griglie native cambiano orientamento attorno alla spira numero 88. Il segno mediano di ΔX dell’intera superficie separa i due gruppi. Perciò considero in anticipo il numero di spira come un possibile predittore da archivio e non pretendo di superarlo. Il numero e la griglia completa sono assenti dai dati ricevuti dal programma. Il formato del file e il rotolo sono uguali per tutto il campione. Le sei coppie sono bilanciate per orientamento locale delle colonne. La scelta è mirata, sui soli metadati e geometria, senza rappresentatività statistica della prevalenza degli errori. Il rotolo è già stato studiato su posizioni disgiunte. Ogni zona deve rispettare anche il limite superiore z con margine di 128 voxel del preparatore.

## Calcolo

Il programma pubblico choose.py applica la variante per i rotoli del pacchetto Lamina. Usa solo il volume CT traslato all'origine del ritaglio e la griglia 6×6 in coordinate XYZ locali. I nove punti, le soglie 0,001 e 0,5 sul coseno assoluto e il voto di almeno cinque con almeno 80% concorde non cambiano. In parallelo riporta il metodo originale e il controllo con i vertici in ordine invertito. Le 17 immagini di 100 × 100 pixel sono riservate alla verifica. I cubi entro una zona possono sovrapporsi e non contano come osservazioni separate.

Il file delle decisioni e quello delle caratteristiche geometriche sono congelati e ne comunico le impronte prima del recupero dei riferimenti di intensità. Ogni esclusione per irreperibilità o allineamento insufficiente viene registrata. Non si scelgono sostituti.

## Valutazione

Per ciascuna area classificabile verifico le 17 uscite e i voti con un secondo calcolo. Ogni suggerimento errato conta come errore anche se c’è una maggioranza unanime. Un’astensione non è un successo. Il risultato primario è il numero di aree per le quali il programma produce una pila nel verso corretto. Per considerare l’esito pienamente positivo richiedo tutti questi criteri.

- Almeno otto aree classificabili con almeno tre in ciascuna direzione.
- Almeno quattro coppie complete nel riferimento, almeno tre delle quali entrambe giuste.
- Copertura di almeno l’80%, nessun errore di direzione o di elaborazione e almeno due risposte corrette in più della migliore scelta costante.
- Su ogni area classificabile la decisione cambia verso allo specchio, o resta un’astensione. Per ogni pila prodotta, tutte le 17 impronte corrispondono e nessun pixel differisce di oltre una unità dal campionamento indipendente.
- Almeno un’area corretta in più della migliore delle diciotto regole locali predefinite, incluse le regole scelte con il senno di poi.

Le diciotto regole danno il segno della mediana di una singola componente degli assi di colonna e riga o del loro prodotto vettoriale normalizzato sulle 25 celle. Ogni segno viene provato nei due sensi, anche se ciò favorisce le alternative. A zero si usa il segno positivo. La regola per spira viene provata nei due sensi e riportata a parte. Queste alternative non esauriscono le regole geometriche né sostituiscono un ordine verificato. In un caso di conflitto è preferibile il riferimento indipendente.

Il protocollo non impone alcuna ipotesi di indipendenza dei 12 casi. Non si traduce il numero di successi in un tasso di affidabilità generale né in probabilità di vincita.
