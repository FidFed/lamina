# Trasferimento su altri tre rotoli

Piano locale del 28 dicembre 2026 fissato prima di ricevere i cubi anonimi o le risposte di questa terza prova. Nessuna registrazione o certificazione esterna. Il primo confronto della variante a due scale sui 75 casi disgiunti di quattro oggetti noti si è già concluso con esito sfavorevole. Non si modificheranno algoritmi, soglie o le due conclusioni primarie dopo aver visto i risultati.

## Scopo e campionamento

La domanda è se Lamina riesca a scegliere il verso numerico di una pila già pubblicata anche su rotoli che non siano stati usati nei precedenti confronti diretti e per i quali alla data della ricognizione non risulti un asse umbilicus nella scansione pertinente. Una pila pubblicata può avere il verso deciso per convenzione geometrica. Il suo ordine non dimostra quale sia il lato scritto del foglio.

I reperti sono PHerc0343, PHerc0306B e PHerc0841. Si chiederanno fino a 24 cubi disgiunti 128³ per rotolo, se disponibili, nella parte inferiore della scansione, mantenendo il terzo superiore fuori dai calcoli oltre a 128 voxel di margine. Una ricostruzione per oggetto. La selezione delle coordinate prima di leggere le intensità si basa sulla geometria, disponibilità e copertura spaziale. Non si selezionano casi per il verso della griglia, per un segnale di Lamina o per la presenza di inchiostro. Esclusioni e motivi saranno elencati. I cubi possono essere vicini e fortemente correlati. Non si inferiscono probabilità di successo su un rotolo casuale.

Il gruppo di preparazione produrrà solo cubi anonimi uint8 in ordine Z,Y,X per il predittore. Il riferimento sarà riservato al confronto dopo il congelamento dei risultati, con i controlli di registrazione del protocollo in conferma. Nessuna informazione sull'oggetto, sulla posizione o sulle dimensioni della griglia verrà letta dal metodo. I percorsi, gli identificativi e le posizioni servono alla replica e al controllo.

## Metodo e confronto primario

Si usa il metodo originario in entry/local_order.py, SHA-256 f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987. Il calcolo è anche quello di riprovare/blind.py con verifica individuale del metodo primario sugli stessi input. Il campo normal_zyx dà il verso proposto. Si astiene se |score| < 0,003 (base_ambiguous). Si riportano separatamente eventuali avvisi near_vertical_axis e il risultato se si escludono anche questi, come nel controllo facoltativo di sicurezza. Il materiale verrà trattato come un insieme indipendente senza aggiungerlo ai vecchi campioni.

Una scelta concorda se il prodotto scalare fra la normale proposta e la normale orientata della pila è strettamente positivo. Per ogni rotolo e per il gruppo a peso uguale per cubo, riportare i conteggi di corrette, errori, astensioni, copertura e concordanza e il coseno assoluto, anche se inferiore a 0,5. Riportare la media fra rotoli di coperture e concordanze. Non eliminare casi difficili o rotoli con risultati inattesi. Obiettivo pratico predefinito per il gruppo aggregato di tutti i nuovi rotoli con riferimenti validi è almeno 80% di copertura e almeno 95% di concordanza fra proposte. Per parlare di trasferimento sui tre rotoli richiedere inoltre almeno 4 riferimenti per ciascuno, copertura di almeno 70% su ogni rotolo e concordanza di almeno 90% su ciascuno. Un gruppo privo di risposte non soddisfa l'obiettivo.

## Confronti secondari

Riportare anche il verso senza astensione e, dove documentabile, i confronti con il solo mantenimento della normale nativa della griglia e con la sua inversione, sia su tutti i casi che sui casi in cui il metodo risponde. La normale della griglia può avere un ordine costante su tutte le aree di uno stesso oggetto. Non è un confronto con l'asse del rotolo. La variante guard.py con gli stessi parametri fissati nel piano delle due scale sarà misurata soltanto a scopo descrittivo, senza selezionare la versione migliore sul nuovo insieme. Il precedente esito negativo rimane separato.
