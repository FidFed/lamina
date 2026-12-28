# Lamina · Verifica indipendente delle previsioni congelate

**Non adottare la variante a due scale come metodo predefinito.** L'aumento di concordanza complessiva dipende dalla minore quota di proposte su PHerc0009B, l'oggetto più difficile. La concordanza entro ciascun oggetto resta invariata. Sui 36 cubi del confronto primario la variante conserva 27 proposte, delle quali 23 concordano con il verso di riferimento. Selezionando semplicemente i 27 punteggi iniziali più forti si ottengono ancora 23 concordanze.

## Esito secondo il piano fissato

Ogni cubo verificato pesa uno. La copertura è il rapporto tra proposte e cubi. La concordanza è il rapporto tra proposte corrette e proposte totali. Le terne riportano nell'ordine **corrette / errate / astensioni**. Le ultime due colonne riportano le corrette sul numero di proposte, a parità di quantità. La soglia semplice è calcolata per ciascuna riga ordinando il valore assoluto del punteggio iniziale. Il confronto è descrittivo e non fissa una nuova soglia operativa.

| Gruppo | Cubi | Iniziale | Copertura | Concordanza | Due scale | Copertura | Concordanza | Due scale | Soglia semplice |
| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| PHerc0009B | 16 | 5 / 5 / 6 | 62,50% | 50% | 4 / 4 / 8 | 50% | 50% | 4/8 | 4/8 |
| PHerc0800 | 20 | 19 / 0 / 1 | 95% | 100% | 19 / 0 / 1 | 95% | 100% | 19/19 | 19/19 |
| **Primario** | **36** | **24 / 5 / 7** | **80,56%** | **82,76%** | **23 / 4 / 9** | **75%** | **85,19%** | **23/27** | **23/27** |
| PHerc0211 | 20 | 20 / 0 / 0 | 100% | 100% | 19 / 0 / 1 | 95% | 100% | 19/19 | 19/19 |
| PHerc0500P2 | 19 | 14 / 2 / 3 | 84,21% | 87,50% | 14 / 2 / 3 | 84,21% | 87,50% | 14/16 | 14/16 |
| Altri due oggetti insieme | 39 | 34 / 2 / 3 | 92,31% | 94,44% | 33 / 2 / 4 | 89,74% | 94,29% | 33/35 | 34/35 |
| Tutti, descrittivo | 75 | 58 / 7 / 10 | 86,67% | 89,23% | 56 / 6 / 13 | 82,67% | 90,32% | 56/62 | 56/62 |

Entrambi i gruppi primari superano i quattro cubi minimi. Il metodo a due scale manca sia l'80% di copertura sia il 95% di concordanza. Rispetta il limite di perdita di dieci punti di copertura, con una perdita di 5,56 punti. Sul primario evita un errore (055) al costo di una proposta corretta (053), come richiesto dal criterio secondario. Restano errati 002, 029, 048 e 060. La soglia semplice a 0,0037916568108194147 scarta 053 e 029, conserva 055 e finisce con lo stesso numero di errori. Nessun pareggio al limite in alcuna riga.

Le due astensioni aggiuntive nel primario e la terza su PHerc0211 (072, corretta) dipendono tutte dal disaccordo fra scale. Nessun caso ha attivato il veto sulla componente Z. Questo campione non permette quindi di valutare l'utilità di quel veto. Su PHerc0800 e PHerc0211 il metodo iniziale non aveva errori da evitare.

## Dati e controlli

Il programma controlla le impronte dei due input, l'identità della selezione, i riferimenti ai file del metodo, la corrispondenza delle impronte TAC per ogni coppia, gli identificativi unici e la coerenza di punteggi e decisioni con il piano. I riferimenti sono le normali ZYX già dirette verso gli indici crescenti della pila pubblica. Il prodotto scalare normalizzato deve superare zero. La verifica riguarda soltanto il verso rispetto a tale convenzione. Non misura la leggibilità dei testi o l'identificazione della faccia anatomica.

Sul primario i cinque valori del coseno assoluto, dal minimo al massimo passando per i quartili, sono 0,9610 / 0,9883 / 0,9955 / 0,9981 / 0,9997. Sui 75 casi sono 0,8545 / 0,9871 / 0,9934 / 0,9977 / 1,0000. Nessun valore è inferiore a 0,5. Anche le astensioni entrano in questa verifica geometrica.

Ci sono 75 coppie valutabili su 80 identificativi. Restano esclusi per HTTP 404 i casi 013, 034, 041 e 052 di PHerc0009B e 022 di PHerc0500P2. Nei metadati dei 75 casi non risultano intersezioni fra cubi dello stesso volume o fra finestre dello stesso segmento. Questo controllo interno non certifica la distanza dai precedenti dati di sviluppo. PHerc0009B e PHerc0500P2 provengono ciascuno da un solo segmento al livello 2, PHerc0211 da uno al livello 0 e PHerc0800 da sei al livello 0. Le osservazioni possono essere correlate e la selezione geografica limita l'estensione delle conclusioni.

## Riproduzione

Dalla cartella `work/vesuvius`, con la sola libreria standard Python, eseguire il comando seguente. Il programma legge solo i due JSON di ingresso. Senza `--out` stampa i conteggi. L'opzione facoltativa `--out rettifica/confronto/replica.json` crea una copia dei risultati se il percorso è libero.

~~~sh
python -B rettifica/confronto/independent.py riprovare/predictions.json conferma/riferimenti.json
~~~

| File | SHA-256 |
| --- | --- |
| riprovare/predictions.json | c26056c05a6693768d08cac197b30d5ce109578226f4a0995c299a8ecc8b524f |
| conferma/riferimenti.json | bafbbd868de3e8629c3bcaf900bab5e3f7c914a95472a532474981e57af1963f |
| rettifica/confronto/independent.json | fe848940f984b856c65bcbb5903e965ea1a20e991b8cb9f82d258ec687056c2a |

Il JSON di uscita conserva i valori non arrotondati, i confronti a pari copertura, gli ID delle proposte discordanti e l'esito di ogni cubo. L'analisi non modifica il modello o le previsioni.
