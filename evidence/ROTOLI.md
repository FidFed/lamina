# Tre rotoli senza un asse disponibile

**Lamina non raggiunge l'obiettivo pratico in questa verifica.** Il programma ha proposto un verso su 32 dei 43 casi valutabili. Ventotto scelte concordano con la pila pubblicata. Sono l'87,5% delle proposte, con una copertura del 74,4%. Gli obiettivi fissati in anticipo erano almeno 95% e almeno 80%. Inoltre sul terzo rotolo mancano i quattro casi minimi richiesti. Non sostituirei la convenzione di una griglia nota con questo suggerimento locale.

| Rotolo | Pianificati | Con riferimento | Corretti | Errati | Astensioni |
|---|---:|---:|---:|---:|---:|
| PHerc0306B | 24 | 22 | 16 | 2 | 4 |
| PHerc0343 | 24 | 19 | 10 | 2 | 7 |
| PHerc0841 | 3 | 2 | 2 | 0 | 0 |
| **Totale** | **51** | **43** | **28** | **4** | **11** |

La media delle tre coperture è 81,66% e quella delle tre percentuali di concordanza è 90,74%. Queste medie danno lo stesso peso ai soli due campioni di PHerc0841 e ai 22 di PHerc0306B. Gli obiettivi principali usano un voto per cubo.

Su tutte le griglie provate la normale ottenuta dal prodotto della tangente lungo le colonne per quella lungo le righe in coordinate XYZ è opposta al verso positivo degli strati già pubblicati. Quindi **invertire sempre riproduce 43 riferimenti su 43**, compresi 32 su 32 dove Lamina risponde. Il verso della griglia è un'informazione esterna che l'algoritmo sul solo cubo non riceve. Il confronto interessa chi ha già quella griglia. Non garantisce lo stesso risultato su altre geometrie.

## Perché il caso è interessante

Si tratta di tre oggetti diversi dagli otto rotoli precedenti. Nel catalogo consultato mancava un asse centrale per queste scansioni. Su due rotoli la geometria consente molte finestre. Su PHerc0841 soltanto tre posizioni distinte rispettano il margine di sicurezza sotto il terzo superiore. Otto riferimenti dei 51 complessivi falliscono il controllo di registrazione centrale con soglia 0,90. Non sono stati sostituiti. La validazione indipendente del riferimento ha interessato 176.128 punti. Nessuna direzione ha un coseno assoluto inferiore a 0,5 rispetto alla pila. Le quattro inversioni compaiono anche quando l'asse stimato è ben allineato.

Se si ignorassero le astensioni, sarebbero corrette 34 risposte su 43. Usando la variante a due scale ne resterebbero 22 corrette, 4 sbagliate e 17 sospese. Non c'è stato alcun avviso sull'asse verticale. Gli esiti si riferiscono a cubi singoli su quattro griglie. Non misurano il voto di nove punti previsto per una griglia né la capacità di leggere nuovo inchiostro.

## Verifica

[Protocollo di valutazione](riprovare/PROTOCOLLO-ROTOLI.md) · [Selezione e margini](esterni/PIANO.md) · [Riferimenti e attribuzioni](esterni/PROVENIENZA.md) · [Previsioni congelate](riprovare/extra_predictions.json) · [Esiti per cubo](riprovare/extra_metrics.json).

Dalla radice dell'archivio, i due comandi seguenti controllano i conteggi congelati senza rete e senza installare librerie aggiuntive.

~~~sh
python -B riprovare/judge_extra.py
python -B riprovare/verify_extra.py
~~~

Per rifare l'esperimento partendo dalle scansioni occorrono le librerie elencate in esterni/requirements.txt. Usare una cartella nuova. Solo il primo comando richiede rete e scarica 135.517.803 byte dall'archivio pubblico.

~~~sh
python -B esterni/ricostruisci.py prova_ext --download --reselect
python -B esterni/independent_check.py prova_ext
python -B riprovare/blind_extra.py prova_ext/anonimi prova_ext/risposte.json
python -B riprovare/judge_extra.py --predictions prova_ext/risposte.json --references prova_ext/riferimenti.json
~~~

La selezione delle coordinate, i calcoli sui cubi e il confronto con le risposte hanno usato registri locali separati. Non si tratta di una preregistrazione esterna. I risultati si aggiungono alla prova sui 75 casi disgiunti, senza sommarne i denominatori. Valgono i limiti e le condizioni del [fascicolo principale](LEGGIMI.md).
