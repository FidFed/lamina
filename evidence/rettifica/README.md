# Lamina, controllo del verso a due scale

**Versione sperimentale privata del 28 dicembre 2026.** Il controllo può astenersi quando due misure della trama si contraddicono. Conserva sempre l'orientamento iniziale nei casi accettati. Serve su un singolo ritaglio di TAC in assenza di una direzione affidabile. Se il verso di uno stack è noto, userei quello.

## Come provarlo

Mettere guard.py nella stessa cartella di local_order.py, oppure in una sua sottocartella. La procedura richiede soltanto NumPy. Le prove sono state eseguite con Python 3.12.14 e NumPy 2.3.5. Importare il modulo dalla cartella che lo contiene.

~~~python
from guard import estimate
out = estimate(crop)
if out['ambiguous']:
    print('Verifica manuale', out['reason'])
else:
    print('Verso suggerito', out['normal_zyx'])
~~~

crop è un array uint8, 128 × 128 × 128, in ordine Z, Y, X a passo isotropo vicino a 9 micrometri. Si presume che Z segua grossomodo l'asse del rotolo e che nel ritaglio prevalga un foglio locale. Un input costante viene respinto. Fornire una trama qualsiasi non garantisce che l'oggetto sia davvero un foglio. Un'immagine a 16 bit richiede una conversione coerente con la scala fotometrica. Non si identificano lettere.

Per l'interfaccia da riga di comando, inviare su stdin un solo array di 2.097.152 byte in ordine contiguo, con la coordinata X che varia più velocemente delle altre. L'uscita è una riga di JSON. Il programma respinge dimensioni errate e non apre file di dati.

~~~sh
python -B guard.py --stdin
python -B test_guard.py
python -B readback.py
~~~

Il primo comando attende dati binari su stdin. Il secondo esegue sei prove sintetiche senza dati reali. Il terzo ricontrolla la coerenza dei registri in development senza ricalcolare i risultati dalle TAC. La prova in uso reale passa per il ricalcolo indicato in fondo.

## Che cosa cambia

Il punteggio storico s misura il rapporto fra la trama delle fibre e il gradiente di densità attraverso il foglio in un sistema di coordinate locale. La differenza fra due intensità si prende a un voxel dal centro in ciascuna direzione. La correlazione in profondità usa un intervallo di tre voxel per lato.

Il nuovo controllo calcola b con differenze a distanza otto, la correlazione in profondità a distanza uno e il segno opposto alla misura fine. Questo segno è una scelta empirica derivata dai ritagli noti. Se b contraddice s, dalla forza |s| si sottrae metà di |b|, con penalità massima 0,006. La forza così ridotta deve raggiungere 0,003, la soglia già in uso. Quando la normale è troppo allineata a Z, la scelta viene sospesa per il rischio di confondere le due direzioni delle fibre. I dettagli matematici, le impronte del codice e i criteri per un test successivo sono in [PIANO.md](PIANO.md).

L'uscita conserva normal_zyx e score per il confronto con il programma originale. Una proposta con ambiguous uguale a vero va ignorata anche se il valore assoluto di score supera 0,003. Il campo base_ambiguous mostra l'astensione della regola originale. La penalità è già detratta in margin. Nessuno dei due punteggi rappresenta una probabilità.

| Motivo in reason | Interpretazione |
| --- | --- |
| ok | Suggerimento utilizzabile con le cautele sopra. |
| weak_signal | La trama era già insufficiente nel metodo iniziale. |
| scale_conflict | La scala maggiore contraddice quella fine abbastanza da sospendere la scelta. |
| near_vertical_axis | La normale stimata coincide quasi con Z. |

## Risultati sui dati di sviluppo

Questi risultati sono retrospettivi. Le scelte di metodo sono state fatte conoscendo gli errori. I ritagli selezionati non sono indipendenti fra loro. Il riferimento è l'ordine degli strati già disponibili. Un accordo con quell'ordine non dimostra l'identificazione della faccia fisica del papiro o la leggibilità del testo.

| Casi | Metodo iniziale, corretti / errati / astenuti | Due scale, corretti / errati / astenuti |
| --- | ---: | ---: |
| 164 zone su rotoli, ordine noto | 150 / 1 / 13 | 150 / 0 / 14 |
| 32 zone su frammenti, ordine noto | 29 / 3 / 0 | 29 / 0 / 3 |
| 196 con ordine noto, totale | 179 / 4 / 13 | 179 / 0 / 17 |
| 40 con sola indicazione radiale, a parte | 27 / 5 / 8 | 27 / 3 / 10 |

Per i cubi singoli si confronta il segno della normale curva proposta da Lamina con la media normalizzata delle normali del riferimento. La prova storica sull'adattatore usava l'asse calcolato da vc_reader. Le due procedure hanno le stesse cardinalità sui 164 campioni di rotolo. Il calcolo dei 40 casi a parte confronta invece la normale con l'asse geometrico, che può dare indicazioni fuorvianti sulle pieghe.

Le quattro proposte sospese per conflitto erano PHerc0800_raw08 e PHerc0009B_new01, new02, new04. La componente verticale della normale aveva modulo al massimo 0,151 in questi casi. Il controllo sull'asse verticale non avrebbe risolto il problema. Si mantiene il suggerimento in 179 casi su 196, il 91,3%, contro 183 su 196, il 93,4%, con la sola scala fine. Se si conserva lo stesso numero di proposte scegliendo direttamente le 179 con |s| maggiore, ne restano due sbagliate. Una soglia fissa di 0,0065 evita tutti gli errori di questo campione ma conserva solo 163 proposte.

Per ogni griglia si è tenuta la soglia di cinque voti su nove con almeno l'80% di accordo. Le cinque finestre w035 conservano tutti i 40 voti e tutte le cinque scelte di inversione. Sono in parte sovrapposte e un'inversione fissa dà lo stesso risultato. Tra le otto griglie di PHerc0358 e PHerc0826 le concordanze con il riferimento radiale scendono da sette a sei. In F i voti per conservare il verso passano da cinque a uno e la decisione si sospende. Non suggerirei di cambiare l'impostazione standard del programma per le piccole griglie sulla sola base di questi dati.

## Lettura e prove di stabilità

Si riutilizzano i risultati già calcolati del lettore ink_9um. Quando si sospende una proposta, si riprende la mappa ottenuta dalla media dei due punteggi grezzi. Si confrontano le medie di ROC-AUC e precisione media (AP) per regione. Le 16 zone di frammenti indicate come ulteriori erano nuove al momento della prima prova e sono ora dati di sviluppo.

| Regioni | ROC-AUC media dei due versi | ROC-AUC iniziale | ROC-AUC con controllo | ROC-AUC verso di riferimento |
| --- | ---: | ---: | ---: | ---: |
| 24 sui rotoli usati nell'addestramento del lettore | 0,83553 | 0,86927 | 0,86927 | 0,87001 |
| 16 iniziali sui frammenti | 0,68893 | 0,71067 | 0,71067 | 0,71067 |
| 16 ulteriori sui frammenti | 0,74256 | 0,73961 | 0,75998 | 0,74712 |

Nell'ultima riga l'AP passa da 0,56608 a 0,58825. L'uso di entrambi i versi in tre casi richiede tre ulteriori valutazioni del lettore. Per PHerc0009B_new01 la ROC-AUC con la direzione discordante era 0,827 e con quella di riferimento 0,659. Un verso più coerente e una lettura migliore sono obiettivi distinti. Resta valido l'esito negativo della prova storica.

Su dodici casi, compresi tutti i quattro errori noti, le tre rotazioni di un quarto di giro e i suoi multipli, le riflessioni in Z e X, curve gamma di 0,9 o 1,1 e rumore gaussiano di deviazione standard un livello di grigio conservano le decisioni. Queste trasformazioni non aggiungono casi indipendenti. I dettagli sono in [stability.json](stability.json).

## Come ripetere i controlli

Dopo aver ricostruito gli undici gruppi come descritto in FIELD.md e METHOD.md dell'archivio tecnico, porre questa cartella accanto a local_order.py. Dal livello superiore, con Zarr e numcodecs già installati, eseguire i seguenti comandi indicando percorsi di uscita nuovi.

~~~sh
python -B rettifica/audit_guard.py samples_f samples_s samples_l samples_o samples_d samples_r samples_b samples_c samples_n samples_w samples_m --entry . --out new-guard
python -B rettifica/stability.py samples_d samples_n new-stability.json
python -B rettifica/readback.py new-guard
~~~

audit_guard.py ricalcola le 353 stime su cubi distinti e confronta le impronte con il registro portable-result.json. Per ricostruire i confronti sulle griglie legge window-nativ.json, mixed-native.json e mixed-score.json. I 117 ritagli sulle griglie possono sovrapporsi. Gli indici fisici delle celle e le normali delle griglie sono usati solo per il confronto del verso e il conteggio dei voti. Per le misure di lettura servono render-result.json, render-known.json e render-extra.json. Non occorre caricare pesi del lettore per questa aggregazione. Il file [development/metrics.json](development/metrics.json) conserva i risultati separati per gruppo. Le misure di ogni ritaglio sono in [individual.json](development/individual.json) e [grids.json](development/grids.json).

I dati dei papiri provengono dal [Vesuvius Challenge](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) con condizioni [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Si applicano i crediti e le condizioni del fascicolo tecnico originario. Nessuna immagine TAC, modello o lettura di testo è inclusa qui. Uso e pubblicazione del codice sono ancora da approvare.
