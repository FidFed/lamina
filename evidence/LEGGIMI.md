# Lamina · Verifica cieca su 75 ritagli

**Decisione del 28 dicembre 2026.** Mantengo la regola iniziale con l'avviso sui segnali deboli. La nuova regola a due scale non ha raggiunto il suo obiettivo. Consiglierei lo strumento come ausilio locale sui rotoli, da controllare vicino alle pieghe. Sui frammenti di questa prova l'ordine suggerito è troppo incerto per affidargli un'inversione automatica.

[Seconda verifica su tre rotoli diversi](ROTOLI.md). In quella prova il metodo propone 32 versi su 43 cubi, con 28 risposte corrette. Anche quel risultato è sotto gli obiettivi scelti.

## Come leggere i risultati

Da un cubo di TAC di 128 pixel per lato Lamina stima una perpendicolare al foglio e sceglie in quale dei due versi procedere. Una scelta è corretta in questa prova se concorda con il verso di incremento degli indici della pila di strati già pubblicata. Le astensioni sono casi da controllare. Le misure riguardano il verso numerico degli strati. L'esperimento lascia aperte le questioni della faccia fisica del papiro e della leggibilità dell'inchiostro.

La proposta originale usa la trama delle fibre e il cambiamento di densità attraverso il foglio. Sospende la decisione se la forza del segnale è inferiore a 0,003. La variante usa una seconda misura della trama a una distanza di otto voxel. Se in contrasto con il primo indizio, questa può indurre il programma ad astenersi. Il verso di una scelta mantenuta resta uguale al precedente.

| Oggetto | Disponibili | Iniziale · corrette / errate / sospese | Variante · corrette / errate / sospese |
|---|---:|---:|---:|
| Frammento PHerc0009B | 16 | 5 / 5 / 6 | 4 / 4 / 8 |
| Rotolo PHerc0800 | 20 | 19 / 0 / 1 | 19 / 0 / 1 |
| **Gruppo primario** | **36** | **24 / 5 / 7** | **23 / 4 / 9** |
| Frammento PHerc0500P2 | 19 | 14 / 2 / 3 | 14 / 2 / 3 |
| Rotolo PHerc0211 | 20 | 20 / 0 / 0 | 19 / 0 / 1 |
| **Tutti i casi una volta sola** | **75** | **58 / 7 / 10** | **56 / 6 / 13** |

La variante doveva proporre un verso su almeno l'80% dei casi primari, concordare nel 95% o più delle risposte e perdere al massimo dieci punti di copertura. Raggiunge il 75% di copertura e l'85,19% di concordanza. Perde 5,56 punti di copertura. Scarta una risposta giusta e una sbagliata. Mantenere le 27 previsioni con maggior segnale iniziale sullo stesso gruppo produce anch'esso 23 risposte corrette. Sul totale le due soluzioni a pari copertura danno entrambe 56 risposte corrette su 62. Il confronto a pari copertura è descrittivo, perché la soglia è ricavata sul campione.

La percentuale corretta fra le risposte rimane **identica per ognuno dei quattro reperti**. Il miglioramento apparente sul gruppo dipende dal minor peso del frammento difficile. Le proposte sui due rotoli sono tutte concordi già all'inizio, 39 su 39 con un'astensione su 40 cubi. Sui due frammenti sono concordi 19 proposte su 26 con 9 astensioni su 35 cubi. Questo secondo raggruppamento per tipo di reperto è descrittivo. Con soli due oggetti per tipo non si può attribuire la differenza al fatto che si tratti di rotoli o frammenti.

## Cosa era stato stabilito prima

La variante era stata scelta dopo aver visto i risultati storici. Su 196 ritagli di sviluppo con ordine noto conservava le 179 scelte corrette e scartava i quattro errori, con 17 astensioni finali. Le [misure storiche](rettifica/README.md) sono distinte dai risultati nuovi. In particolare rimane valido il precedente risultato sfavorevole sulle 16 regioni con confronto d'inchiostro.

Il [piano di valutazione](rettifica/PIANO.md) e il [piano di selezione](conferma/PIANO.md) sono documenti locali. La scelta delle aree si è basata sulla geometria e sulla separazione rispetto ai dati usati. I cubi possono essere adiacenti e provengono dagli stessi quattro oggetti di sviluppo. Le coordinate erano fissate prima di scaricare le nuove intensità. Mancavano oggetti pubblici per i codici 013, 022, 034, 041 e 052. Nessuno è stato sostituito. Le previsioni sono state memorizzate su soli ingressi numerati prima del confronto con le risposte. Il codice non riceve il nome del reperto o segmenti orientati. Non c'è stata registrazione preventiva presso un ente esterno.

Una seconda implementazione ha controllato il verso di riferimento su 417.111 punti. Nessun coseno assoluto fra normale proposta e normale pubblicata è inferiore a 0,5. Nessun caso ha attivato l'avviso sull'asse verticale. Tutte le nuove astensioni dipendono dalla seconda misura. La prova in cieco consente di verificare le decisioni in aree disgiunte. Non stabilisce l'indipendenza statistica dei risultati.

## Controllare le tabelle senza scaricare dati

Eseguire dalla cartella estratta, con Python 3.12. Il primo comando usa la sola libreria standard, verifica le impronte dei metodi e dei dati congelati e confronta le decisioni sui 75 casi con due calcoli indipendenti. Il [rapporto di controllo](rettifica/confronto/README.md) e i [dettagli per caso](riprovare/metrics.json) spiegano i denominatori. I successivi test sintetici usano NumPy e Pillow nelle versioni indicate in conferma/requirements.txt.

~~~sh
python -B riprovare/recheck.py
python -B rettifica/test_guard.py
python -B conferma/test_references.py -v
~~~

## Ricostruire ingressi e riferimenti

La [guida alle fonti](conferma/PROVENIENZA.md) elenca la procedura, la selezione iniziale, i vincoli sulla zona protetta e le attribuzioni. Facoltativamente, da questa cartella e con le dipendenze già presenti, si possono scaricare 342.351.760 byte dall'archivio pubblico. Usare una directory nuova. Gli ultimi due comandi applicano sia la regola iniziale che la variante, confrontano il riferimento ricostruito e lasciano intatti i risultati congelati.

~~~sh
python -B conferma/ricostruisci.py prova --download --reselect
python -B conferma/independent_check.py prova
python -B riprovare/blind.py prova/anonimi prova/previsioni.json --check-every
python -B riprovare/judge.py --predictions prova/previsioni.json --references prova/riferimenti.json
~~~

Le verifiche riguardano programmi sperimentali e registri numerici. Le istruzioni per la parte di sviluppo di rettifica/README.md presuppongono che la cartella rettifica sia copiata nella radice di Vesuvius-prova.zip estratto, accanto a local_order.py, e che siano ricostruiti i gruppi storici. Le ricostruzioni dai soli JSON non rieseguono i lettori neurali.

## Diritti

Archivio privato da rivedere. Nessuna candidatura o autorizzazione alla pubblicazione. Non sono incluse scansioni, immagini, modelli addestrati o trascrizioni. Per le misure e i riferimenti spaziali derivati dai dati del [Vesuvius Challenge](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) si applicano le attribuzioni e le condizioni [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) indicate nella [guida](conferma/PROVENIENZA.md). L'eventuale licenza del nuovo codice dovrà restare separata da quella del materiale di origine.
