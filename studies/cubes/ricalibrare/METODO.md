# Lamina · Densità e bordi delle fibre

**Variante sperimentale per rotoli.** Un solo cubo TAC di 128 × 128 × 128 voxel senza segno a 8 bit entra nella funzione. Le coordinate sono Z, Y, X, con X come indice più veloce. La stima suggerisce in quale direzione aumentare l'indice della pila. La trama non certifica la faccia fisica del papiro o la leggibilità del testo.

Il metodo iniziale verifica se l'orientamento della trama cambia con la densità attraverso il foglio. Su alcuni cubi il contrasto assoluto porta fuori strada. La variante confronta anche **da quale lato la densità cambia più rapidamente**. Il contributo viene misurato a due scale della trama. Un quarto termine, di peso minore, tiene conto della curvatura locale del segnale di intensità. L'interpretazione è un'ipotesi fisica. La scelta dei termini, del verso relativo e della soglia è empirica.

## Versione fissata

| File | SHA-256 |
| --- | --- |
| edge_order.py | 67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb |
| local_order.py | f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987 |

Il primo file contiene l'intera modifica. Usa NumPy e il secondo file originale, collocato nella stessa cartella, nella cartella superiore o nella sottocartella entry della cartella superiore. Nessun peso da caricare. Le impronte sono state comunicate prima dell'uso su nuove aree. Il calcolo non legge l'identità del reperto, il percorso del cubo, i riferimenti, la posizione nella TAC o la convenzione di una griglia. L'ipotesi fisica è che Z sia abbastanza vicino all'asse del rotolo e che la TAC sia isotropa con la polarità di densità originale.

La chiamata è disponibile con Python 3 e NumPy. Le prove locali usano NumPy 2.3.5. Importare il modulo dalla sua cartella.

~~~python
import edge_order
result = edge_order.estimate(cube)
~~~

In alternativa, passare esattamente 2.097.152 byte grezzi privi di intestazioni sul flusso d'ingresso. Il comando produce un unico oggetto JSON.

~~~sh
python -B edge_order.py --stdin
~~~

| Campo | Definizione |
| --- | --- |
| normal_zyx | Versore con il segno scelto, restituito anche in caso di astensione. |
| score | Media pesata con segno rispetto alla normale canonica del cubo. |
| confidence | Valore assoluto di score. È un margine, non una probabilità. |
| abstain | Vero se confidence è strettamente inferiore a 0,001. |
| near_vertical_axis | Avviso separato quando la componente Z in valore assoluto supera 0,90. Non modifica l'astensione. |
| density, edge_1, edge_2, curvature | I quattro termini prima della combinazione finale. |

I cubi costanti e i formati errati producono un errore esplicito. Un cubo di rumore può generare una risposta. Un confronto di segni tra cubi deve usare il prodotto scalare tra le normali orientate. La normale canonica dipende dal singolo cubo.

## Calcolo

Il sistema di coordinate locale e la compensazione della curvatura del foglio sono quelli della versione di partenza. W è la profondità, U è la proiezione dell'asse Z sul foglio tranne quando la normale è quasi verticale, V è la seconda direzione tangente. La TAC trasformata ha forma 129 × 96 × 96. Si sottrae la media globale, si divide per la deviazione standard limitata inferiormente a 0,00001 e si tronca il risultato fra −3 e +3. Sia I l'intensità così trasformata. Tutte le differenze sono valutate in voxel locali.

Per ogni asse e raggio h, g è la differenza di I fra +h e −h sull'asse considerato. Definisco Q(h) come la differenza dei quadrati gV² − gU² divisa per 0,25 + gU² + gV² + gW². Per brevità I(k) indica uno spostamento di k lungo W.

1. D è il punteggio storico. Media di Q(1) per la differenza I(3) − I(−3), sulle profondità da 16 a 112 incluse e sulle coordinate U e V da 10 a 84 incluse, tutte a passo 2.
2. E1 ed E2 sono le medie di Q(h) per la differenza [I(−1) − I(−3)]² − [I(3) − I(1)]², con h rispettivamente 1 e 2. Si usano le profondità intere da 16 a 111 incluse. U e V vanno da 12 a 82 incluse a passo 2. I due termini condividono la misura dei bordi e differiscono nella misura della trama.
3. Per C si usano le posizioni di E1 ed E2. Per ogni asse, c è la somma delle intensità a +2 e −2 meno il doppio dell'intensità centrale. Il termine misto m è un quarto della differenza alternata dei quattro valori agli spostamenti di due voxel lungo U e V, segno positivo sui due angoli con spostamenti dello stesso segno. Si media il prodotto di I(4) − I(−4) per il rapporto (cV² − cU²) / (0,25 + cU² + cV² + cW² + 2m²).

Il punteggio è **(D + E1 + E2 + 0,25 C) / 3,25**. Un valore negativo inverte la normale canonica. Il punteggio nullo mantiene la normale canonica e impone l'astensione.

## Come è stata scelta la variante

Tutti i 247 cubi ordinati dei rotoli già studiati sono sviluppo. Comprendono 164 cubi storici, i 40 cubi di rotoli della precedente conferma e i 43 cubi dei tre rotoli più recenti. I 67 cubi di frammenti restano fuori dal confronto. Restano fuori anche i confronti soltanto radiali. Non è stato applicato alcun adattamento per singolo oggetto.

La ricerca ha esaminato quattro raggi tangenti, otto distanze in profondità e più indicatori di trama e di contrasto. Il segnale della differenza tra le energie dei bordi era complementare alla densità nei casi difficili. Corregge in particolare i quattro errori accettati di PHerc0306B e PHerc0343. Da solo introduce errori su PHerc0800. La combinazione con la densità limita questo problema. L'aggiunta della curvatura riduce gli errori rispetto alla media dei primi tre termini. Il peso di un quarto limita la sua influenza. Valori vicini danno risultati simili in sviluppo.

Sono state provate anche una rotazione dell'asse tangente stimata dal quarto armonico della trama e un voto in 24 sottoregioni. In sviluppo nessuna delle due sostituisce con beneficio costante il confronto dei bordi con la densità. La variante fissata mantiene la base di partenza. Si sono esaminati anche esiti sfavorevoli e soglie alternative. Questa selezione retrospettiva rende necessaria una verifica separata su nuove aree.
