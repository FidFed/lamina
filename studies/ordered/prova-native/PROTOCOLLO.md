# Lamina · Ordinare una pila da una griglia nativa

28 dicembre 2026, 13.08 UTC. Protocollo locale prima di ottenere i dati anonimi della prova e prima di eseguire le predizioni. Nessun deposito o controllo di terzi. Il preparatore conserva a parte la chiave fino alla registrazione dei risultati. Le geometrie vengono ricercate proprio perché dovrebbero rappresentare orientamenti diversi. Il responsabile del confronto sa che negli archivi PHerc0800 e PHerc1447 sono stati osservati versi di griglia nativa opposti rispetto a quelli di PHerc0343 e PHerc0211. Né la selezione né l’elaborazione sono un esperimento in doppio cieco. Il programma riceve solo la griglia locale e la TAC, senza identificativo originale, origine globale o centro del rotolo.

## Domanda

Su superfici originali di rotoli in cui non si conosce la convenzione di orientamento, è possibile scegliere fra i due ordini dei 17 strati con più successi che tenendo il verso fisso o invertendolo sempre? Il riferimento è il verso crescente della pila pubblica riportato sulla griglia nativa, con verifica geometrica e di intensità preparata separatamente. Non cerchiamo di certificare la faccia fisica del papiro o la lettura di un testo. Se è disponibile la registrazione stessa, suggeriamo di usare quell’informazione.

Nelle 82 nuove aree della prova precedente (sette rotoli già studiati), la variante basata sui bordi aveva soddisfatto i criteri e fornito 72 indicazioni corrette, 3 errate e 7 astensioni, ma tutte le griglie normalizzate richiedevano l’inversione. Sulle 13 piccole superfici già viste, cinque con pila e otto con riferimento radiale, questa variante aveva concordato in 13 casi su 13. Queste prove hanno motivato la scelta del metodo e sono escluse dal presente confronto.

## Dati e separazione

Il preparatore sceglie in anticipo fino a cinque aree nuove per ciascuno di quattro rotoli già studiati, usando la geometria. Le griglie native non vengono specchiate per creare una differenza artificiale. Ciascuna comprende 5 per 5 celle, con circa 20 voxel per lato di una cella. I valori sono uint8, in ordine ZYX, nello stesso sistema di coordinate dei vertici XYZ traslati all’origine del ritaglio. Si verifica che le nove finestre di 128³ valori, in parte sovrapposte all’interno di ogni area, coprano il campionamento di 17 strati di 100 per 100 pixel. Si evitano le zone riservate del bando 3D e le sovrapposizioni con le prove pregresse, come da piano di selezione. Tutte le esclusioni sono indicate e riguardano dati non disponibili, problemi geometrici o riferimenti non affidabili. Nessuna sostituzione a posteriori per l'esito della stima. Le unità di confronto sono le aree, non gli 1.700.000 voxel di dieci aree, né i nove cubi.

## Metodo principale

Si applica la variante per rotoli `edge_order.py` (SHA-256 `67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb`) con il programma `orient_mesh.py --edge` e la funzione di campionamento di `render_patch.py`. I punti sono al centro delle celle di indici 1, 2 e 3 in ogni coordinata. Una normale che punta nella direzione del prodotto vettoriale colonna per riga in coordinate XYZ indica di mantenere l’ordine. Il metodo usa nove voti locali, ignorando quelli con modulo del punteggio inferiore a 0,001, quelli con coseno in modulo inferiore a 0,5 rispetto alla normale nativa e le posizioni duplicate o illeggibili. L’avviso se l’asse è quasi verticale non cambia il voto. Occorrono almeno cinque voti validi e almeno l’80% dei validi nella stessa direzione. In difetto si registra un’astensione e non si esporta nulla. In caso di decisione si producono i 17 TIFF per la verifica locale, dal livello −8 al livello +8, a distanza di un voxel e con superficie interpolata bilinearmente. Le due uscite binarie possibili differiscono soltanto per l'ordine degli strati.

## Criterio scelto prima delle misure

1. Almeno 12 aree con riferimento valido, da almeno tre rotoli, e almeno quattro casi che richiedono ciascuna delle due decisioni (mantenere e invertire). In caso contrario l’esperimento è descrittivo.
2. Consegna di una pila integra per almeno l’80% di tutte le aree con riferimento valido, **nessuna** pila in ordine errato.
3. Almeno due pile ordinate correttamente in più del migliore fra i due metodi costanti. Almeno due consegne corrette in ciascuna direzione.
4. Ad ogni consegna, controllo inverso di tutti i campioni e di tutti gli strati rispetto all’ordine atteso, con codice indipendente. Si tollerano differenze di arrotondamento fino a una sola unità di intensità uint8. Mancanze di copertura, direzione errata, uscite a fronte di astensione o problemi di esportazione impediscono il superamento. Le anomalie di esecuzione non danno luogo all’eliminazione del caso.

Si registra la decisione e l’impronta delle immagini prima del confronto. Le soglie servono a scegliere se proporre lo strumento. Non sono un test di significatività. Indicare il risultato di ogni rotolo e degli orientamenti, compresi casi sfavorevoli. Le aree di uno stesso rotolo possono essere fortemente correlate. Un legame con la provenienza delle griglie potrebbe bastare per un’altra regola di orientamento. Il protocollo non dimostra efficacia su rotoli, formati o scanner nuovi.

## Controlli secondari

Riportare anche gli esiti dell’algoritmo originale di Lamina (stessa votazione, soglia 0,003), l’eventuale accordo dei singoli voti e l’effetto dell’inversione virtuale dell’ordine delle colonne della griglia. Quest'ultimo controllo di simmetria non genera ulteriori dati sperimentali. Separare i confronti basati su informazioni esterne, quali un asse del rotolo noto o la curvatura di un’intera superficie. Non attribuire a strumenti che richiedono una superficie estesa un insuccesso per la semplice indisponibilità di tale superficie. Nessun esito secondario modifica il giudizio principale.
