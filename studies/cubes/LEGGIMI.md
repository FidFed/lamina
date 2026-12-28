# Lamina · Trama e ordine degli strati su 82 nuove aree

**Prova privata del 28 dicembre 2026.** La variante sceglie correttamente il verso in 72 dei 75 casi in cui si pronuncia. I sette casi senza risposta e i sette esclusi sono distinti. Il vantaggio rispetto alla prima versione si concentra in due rotoli già studiati. **Tutte le 82 griglie di riferimento, però, hanno la stessa convenzione.** Invertire sempre la loro normale nativa avrebbe dato 82 risposte corrette. Se si dispone dell’ordine della pila, conviene usare quello.

Il compito qui è prevedere il verso crescente della pila a partire da un solo cubo di TAC, senza nessuna informazione sulla griglia o sulla posizione. Un risultato corretto significa che il vettore proposto forma un angolo minore di 90 gradi col riferimento. Non è un riscontro di scrittura o inchiostro, e la prova non verifica l’orientamento fisico del papiro con una misura indipendente dalla pila.

## Esito e limiti

[Protocollo del confronto](riserve-test/OBIETTIVO.md) · [Metodo](ricalibrare/METODO.md) · [Selezione dei dati](riserve/privato/PIANO.md) · [Provenienza e licenza](riserve/privato/PROVENIENZA.md).

| Rotolo | Aree | Prima versione | Con i bordi |
| --- | ---: | ---: | ---: |
| PHerc0139 | 16 | 16 / 0 / 0 | 16 / 0 / 0 |
| PHerc0172 | 15 | 12 / 0 / 3 | 12 / 1 / 2 |
| PHerc0211 | 5 | 5 / 0 / 0 | 5 / 0 / 0 |
| PHerc0306B | 16 | 11 / 1 / 4 | 12 / 1 / 3 |
| PHerc0343 | 16 | 7 / 2 / 7 | 13 / 1 / 2 |
| PHerc0800 | 2 | 2 / 0 / 0 | 2 / 0 / 0 |
| PHerc1447 | 12 | 12 / 0 / 0 | 12 / 0 / 0 |
| **Totale** | **82** | **65 / 3 / 14** | **72 / 3 / 7** |

Ogni terna indica concordanze, errori e astensioni, in quest’ordine. Le soglie pratiche stabilite in anticipo sono soddisfatte. La variante risponde sul 91,46% delle aree e concorda nel 96,00% delle risposte. Sono sette risposte corrette in più, con lo stesso numero di errori complessivi. Sul singolo rotolo peggiore si aggiunge un errore. I 75 casi con risposta includono 64 concordanze comuni alle due versioni. Dei 14 casi prima incerti, otto ottengono una risposta giusta e due una sbagliata. In due degli errori del metodo originario la variante ora si astiene. Il terzo errore, n. 007, rimane. Il n. 011 e il n. 035 sono nuovi errori. Una precedente risposta corretta diventa incerta.

Il controllo senza facoltà di astenersi passa da 74 a 75 risposte corrette su 82. Alle 68 risposte di maggiore margine di ciascun metodo si passa da 65 a 67 concordanze. Tralasciando anche i suggerimenti quasi verticali la variante concorda in 72 casi su 74. L’avviso è già presente per il n. 035. Dando lo stesso peso ai sette rotoli, la copertura media dei due metodi passa dall’87,32% al 93,63% e la concordanza media tra le rispettive risposte dal 95,63% al 96,78%. I siti sono correlati. Un solo rotolo, PHerc0343, contribuisce sei delle sette concordanze aggiuntive.

Il metodo con i bordi è stato scelto dopo avere visto i risultati di 247 cubi di rotoli precedenti, anche quelli dei precedenti controlli. Qui sono state campionate aree disgiunte di sette rotoli già conosciuti, con procedure concordate prima di aprire la chiave. È un controllo locale senza registrazione presso terzi. Il preparatore delle aree conosceva le fonti. Il valutatore ha fissato il codice prima di ottenere i risultati e ha registrato le stime prima di usare la chiave. Non vi è stata alcuna modifica dopo il confronto. Degli 89 casi previsti, i sette esclusi per registrazione insufficiente non sono stati sostituiti. Le tabelle complete riportano ogni esclusione.

## Ripetere la verifica

Per il confronto numerico sono sufficienti Python con NumPy e, per la verifica indipendente facoltativa, Node.js. Dalla radice di questa cartella, con destinazioni nuove, eseguire i comandi seguenti.

~~~text
python riserve-test/freeze.py
python riserve-test/test_measure.py
python riserve-test/measure.py 3ec755a885afb8e975e133ef3153da6816ff116142f6850944dc6f607e126f2f --save ricalcolo.json
node riserve-test/independent.cjs
~~~

`ricalcolo.json` deve contenere gli stessi valori di [outcome.json](riserve-test/outcome.json). Lo script Node ricalcola dalla chiave e dalle previsioni gli angoli e i conteggi della tabella, per rotolo, per metodo e con quattro regole di selezione. Usa l’opposto della normale nativa invece del versore della pila, avendo verificato che il campo di orientamento è −1 nei casi ammessi.

### Ricostruzione delle stime

Non è necessario accedere alla rete per leggere o verificare i risultati archiviati. Le TAC non sono incluse. Soltanto se si hanno i diritti di usare le fonti, seguire [la guida alla ricostruzione](riserve/privato/PROVENIENZA.md) nella sua cartella. Per il passo successivo, adattare il percorso alla nuova directory anonima e fissare un thread per BLAS e OpenMP. I file e le versioni sono controllati da [frozen.json](riserve-test/frozen.json).

~~~text
python riserve-test/predict.py riserve/privato/prova/anonimi nuove.json
~~~

L’impronta delle previsioni ottenute qui è `3ec755a885afb8e975e133ef3153da6816ff116142f6850944dc6f607e126f2f`. Le cifre finali dei punteggi possono dipendere dalla libreria numerica e dal processore. Il file [COMMIT.txt](riserve-test/COMMIT.txt) registra le tre impronte prima dell’apertura della chiave. Non forzare l’accettazione di un file che non corrisponde. Conservare le nuove previsioni a parte se i numeri differiscono.

### Prova del codice per il browser

Il pacchetto contiene i sorgenti della versione per browser. L’eventuale ricompilazione, con Zig 0.15.2, e il confronto con le TAC disponibili localmente si effettuano dalla radice.

~~~text
python webrilievo/build.py
node riserve-test/independent.cjs riserve/privato/prova/anonimi --rotations
~~~

Abbiamo confrontato i due programmi sugli 82 cubi nativi. Per entrambi gli stimatori coincidono tutte le scelte di astenersi e i versi. L’errore massimo assoluto dei punteggi è inferiore a 2,02 × 10⁻⁸. Inoltre abbiamo controllato tre rotazioni di ogni cubo attorno a Z in passi di 90°. È un controllo esplorativo successivo all’apertura della chiave. Due cambi di decisione riguardano il solo cubo 035, che con la variante passa da un errore all’astensione. Anche il segno del vettore cambia in due rotazioni di 044, che rimane sempre incerto. Nessun ribaltamento fra due risposte accettate. Le rotazioni non sono nuovi dati. [Registro del controllo](riserve-test/rotations.json).

L’archivio non include immagini di lettere, scansioni o pesi e non è una candidatura. I dati numerici di ricerca derivano dai dati Vesuvius Challenge distribuiti sotto [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Crediti e dettagli nella guida alla provenienza.
