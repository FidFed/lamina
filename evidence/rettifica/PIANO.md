# Verifica su nuovi ritagli di TAC

Piano locale del 28 dicembre 2026. È stato scritto prima di ricevere dati o punteggi per la prova successiva. Non è stato registrato presso terzi. L'oggetto è la scelta del verso, non la leggibilità delle lettere o la faccia fisica del papiro. Il riferimento sarà l'ordine degli strati pubblici. La coincidenza con una direzione radiale non lo sostituisce.

## Metodo fissato

La funzione riceve soltanto il cubo TAC 128 × 128 × 128 in ordine Z, Y, X, senza segno a 8 bit. Nessun identificativo del rotolo, geometria esterna, asse o riferimento entra nel calcolo. Il modulo Python iniziale local_order.py estrae il riferimento curvilineo e il punteggio fine s. La proposta di verso è sempre quella del metodo iniziale. Il limite storico è |s| ≥ 0,003.

Nel volume raddrizzato, centrato, standardizzato e limitato fra −3 e +3, si valutano le differenze simmetriche a distanza 8 lungo la profondità e le due direzioni tangenti. Siano W, U e V i loro quadrati. Si moltiplica (U−V)/(0,25+W+U+V) per la differenza di intensità in profondità a distanza 1. La media è b. Le posizioni sono [16,113) × [10,86) × [10,86), tutte a passo unitario. Si tratta di una correlazione empirica. Il segno invertito rispetto alla scala fine deriva dai confronti sui dati di sviluppo.

La forza residua è |s| − 0,5 × min(0,012, max(0, −segno(s) × b)). Si propone il verso soltanto se la forza residua è almeno 0,003 e il valore assoluto della componente Z della normale non supera 0,90. Non si converte mai un'astensione della regola iniziale in un suggerimento. Il punteggio non è una probabilità.

La scelta delle scale e delle soglie è retrospettiva. I 236 cubi individuali già esaminati e le 13 griglie della ricerca precedente sono sviluppo. La prima ricerca sulle 196 superfici con ordine noto ha identificato i quattro errori accettati dalla regola iniziale. I quaranta confronti radiali sono solo diagnostici. Né i quattro errori evitati in sviluppo né gli esperimenti sulla lettura già esaminati dimostrano generalizzazione.

| File | SHA-256 |
| --- | --- |
| guard.py | 338609b53fc84beaef483df275ab9c74793702c609abf06f6a45ac4d3023b36b |
| local_order.py | f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987 |

Per ogni cubo, eseguire il comando seguente inviando esattamente 2.097.152 byte su stdin, X variabile più veloce. Basta NumPy. In alternativa chiamare guard.estimate(x) con lo stesso array.

~~~sh
python -B guard.py --stdin
~~~

Conservare il JSON restituito e l'impronta del cubo prima di valutare gli esiti. La proposta è normal_zyx quando ambiguous è falso. L'astensione iniziale è base_ambiguous. Il valore score è s, broad è b, margin è la forza residua. Il motivo di astensione è in reason. Un errore di input non va sostituito con una proposta.

## Popolazione

Usare cubi nuovi e separati da quelli già studiati, se disponibili, senza riadattamento e senza selezione sulla base del segnale di Lamina. I due gruppi di maggiore interesse sono PHerc0009B e PHerc0800. Segnalare le mancanze, l'eventuale sovrapposizione e la selezione geografica. È una prova su zone nuove di oggetti già noti. Richiedere almeno quattro cubi con riferimento verificato per ciascun gruppo prima di trarre una conclusione sul confronto fra i due gruppi. Altri eventuali oggetti vanno rendicontati separatamente. Non sostituire i casi mancanti con inversioni o rotazioni. Non dedurre significatività statistica da osservazioni correlate.

## Esito primario e criteri

Per ogni cubo con ordine noto normalizzare la media delle normali di riferimento fornite nella stessa convenzione ZYX. Un suggerimento concorda se il prodotto scalare tra la normale proposta e la normale media è strettamente positivo. Verificare anche la distribuzione del coseno assoluto, in particolare i casi inferiori a 0,5, senza rimuoverli dal denominatore. Riportare tutti i casi senza riferimento separatamente, mai come successi.

Misurare per ogni gruppo e aggregando i cubi con pari peso la copertura (proposte / totale) e la concordanza (corrette / proposte), con numeri interi di corrette, errate e astensioni, sia per il metodo iniziale sia per quello nuovo. Contare le proposte iniziali corrette successivamente scartate e quelle errate scartate. Un esito privo di proposte ha concordanza indefinita. Confrontare in via descrittiva anche la semplice soglia su |s| mantenendo lo stesso numero di suggerimenti nel campione con ordine noto. In caso di parità al limite indicare l'intervallo ottenibile.

Obiettivo pratico sul gruppo aggregato di PHerc0009B e PHerc0800, se entrambi disponibili, è almeno l'80% di copertura, almeno il 95% di concordanza e una perdita di copertura non oltre dieci punti percentuali rispetto al metodo iniziale. Per parlare di un miglioramento del numero di errori richiedere inoltre almeno un errore evitato e non più di un nuovo rifiuto corretto per ogni errore evitato. Se il riferimento di partenza non produce errori, il test non può dimostrare la riduzione degli errori. Presentare anche i risultati negativi. Non utilizzare queste misure per riscrivere il precedente esito del test di lettura.
