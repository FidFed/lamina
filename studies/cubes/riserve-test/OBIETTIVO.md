# Lamina · Confronto su nuove aree di rotoli

Piano del 28 dicembre 2026, ore 12.39 UTC. Versione locale preparata prima delle misure sui nuovi casi. Non c’è una registrazione presso terzi. La domanda è se una misura diversa della trama, calcolata in ogni cubo, possa aumentare l’utilità delle indicazioni rispetto al metodo originale. La direzione positiva del riferimento segue la convenzione di una pila pubblica. Il confronto non certifica la faccia scritta, la presenza di inchiostro o una lettura.

## Separazione del lavoro

Un gruppo sceglie fino a 100 cubi di rotoli con griglie e pile pubbliche, obiettivo 10–16 per rotolo, su almeno cinque rotoli se possibile, senza sovrapposizioni con le prove precedenti. Sono comprese le geometrie di PHerc0306B, PHerc0343, PHerc0800 e PHerc0211 se ci sono abbastanza aree nuove. La scelta avviene sulla geometria senza usare risultati della stima o immagini di inchiostro. Resta escluso il terzo superiore più il margine di sicurezza come nei precedenti protocolli. Non si aggiungono casi in sostituzione delle esclusioni per difetto di registrazione o indisponibilità dei file. Il gruppo tiene da parte i riferimenti e consegna cubi anonimi. I dettagli riproducibili saranno nel suo protocollo.

Un secondo gruppo sceglie **una sola** variante della stima, esclusivamente sui dati già disponibili. Conosce i risultati dei confronti precedenti, anche quelli sfavorevoli sui tre rotoli più recenti. I 118 casi di quelle verifiche diventano quindi dati di sviluppo per la nuova variante. Non saranno mai contati come una prova su casi nuovi per essa. È richiesto di specificare una soglia di astensione ed esporre un punteggio di affidabilità confrontabile tra casi. Il metodo può usare solo un cubo di 128³ valori uint8 in coordinate Z,Y,X. Sono esclusi geometrie, nomi, luoghi, convenzioni di griglia e altri cubi come ingressi della stima.

Il responsabile del confronto fisserà le impronte del piano di campionamento, del codice originario, della variante, dei pesi o parametri, della procedura di stima e dei criteri prima di avviare le previsioni sugli input anonimi. Archivierà le previsioni e le loro impronte prima di leggere la chiave e calcolare gli esiti, senza rettifiche della soglia o esclusioni successive. In caso di rinuncia alla variante confronterà soltanto il metodo originario con il riferimento, senza attribuirgli un nuovo risultato di sviluppo.

## Confronto primario

Il riferimento è il verso crescente della pila, risolto mediante registrazione. L’angolo deve avere coseno strettamente positivo per una concordanza. Un’astensione non è una concordanza. Il confronto principale pesa allo stesso modo tutti i cubi con riferimento valido. Una versione che risponde su più casi può introdurre più errori. Rendo quindi esplicita la seguente decisione pratica conservativa.

1. Almeno 40 cubi e almeno quattro rotoli con quattro o più aree ciascuno, contando anche gli altri nel totale. In mancanza di queste condizioni la prova resta solo descrittiva.
2. Almeno l’80% di copertura e almeno il 95% di concordanza fra le indicazioni della variante sull’intero gruppo.
3. Il numero di suggerimenti corretti deve superare quello del metodo originario di almeno il 5% del numero complessivo di cubi, con arrotondamento per eccesso. Il numero di suggerimenti sbagliati non deve aumentare. Nessun rotolo deve avere più di un errore aggiuntivo.

La conclusione primaria è favorevole solo se sono rispettate tutte e tre le condizioni. La regola stabilisce una soglia pratica per una proposta futura. Non è un test di significatività e non misura la probabilità di vincere. L’originale è entry/local_order.py, SHA-256 f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987, astensione se il valore assoluto del punteggio è inferiore a 0,003, avvisi di asse quasi verticale a parte.

## Risultati secondari

Riportare casi esclusi e conteggi per oggetto, media delle coperture per rotolo, media delle concordanze ove definite, tabella appaiata concordante, discordante, astensione. Ripetere senza astensione e a parità di numero di indicazioni selezionando i casi di fiducia più alta per ciascun metodo, con spareggi per indice anonimo. Confrontare anche il verso nativo della griglia e la sua inversione, se verificabili, su tutti i casi e sulle sole indicazioni. La griglia contiene un’informazione che il singolo cubo non riceve. Calcolare i risultati escludendo gli avvisi di asse quasi verticale. Nessuna analisi secondaria cambia l’esito primario. I casi su uno stesso rotolo possono essere fortemente dipendenti. La prova riguarda la separazione fra aree e non nuovi reperti se gli oggetti erano già presenti nello sviluppo.
