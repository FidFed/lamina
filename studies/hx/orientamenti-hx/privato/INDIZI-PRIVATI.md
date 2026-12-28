# Controllo descrittivo dopo il congelamento dei dati

**Riservato fino al blocco delle previsioni.** Questo controllo usa geometrie e riferimenti. Non legge i risultati dei metodi valutati e non cambia alcuna inclusione o esclusione.

## Le due definizioni danno risposte diverse

Su 18 posizioni registrate ne sono rimaste 17. Il caso 005 sulla striscia PHerc0125-1118 è stato escluso per risposta HTTP 404 di un blocco TAC, senza sostituzione. L’asse viene interpolato alla quota di ogni punto sulla ricostruzione esatta dichiarata dall’archivio. Nella tabella, “radiale” indica la direzione verso l’asse nella sezione locale. “Archivio” indica la direzione dei vettori nativi distribuiti con HX4, descritti nella scheda della raccolta come orientati verso il centro.

| Rotolo | Radiale keep | Radiale reverse | Archivio keep | Archivio reverse | Concordanze fra i due criteri |
| --- | ---: | ---: | ---: | ---: | ---: |
| PHerc0125 | 2 | 3 | 5 | 0 | 2 |
| PHerc0358 | 3 | 3 | 0 | 6 | 3 |
| PHerc0826 | 3 | 3 | 0 | 6 | 3 |
| Totale | 8 | 9 | 5 | 12 | 8 |

I 9 disaccordi sono netti. Sulle 49 celle di ciascuna finestra il coseno medio tra vettori d’archivio e direzione radiale è compreso fra −0,9964 e −0,9687 nei disaccordi, fra 0,9781 e 0,9995 nelle concordanze. Il minimo modulo del coseno fra la normale ricostruita dalla griglia e quella dell’archivio supera 0,9953. Quindi l’incompatibilità coinvolge soprattutto il **segno**.

Le nove finestre discordanti rispettano i vincoli di lato da 8 a 24 voxel anche estendendole di almeno 15 colonne native su entrambi i lati, lungo tutte le otto righe. Per tutte le 17 finestre servirebbe spostare l’asse nella sezione XY di almeno 858 voxel per raggiungere il primo cambio di segno su uno dei punti di rendering, a geometria fissata. Se la normale unitaria è `n` e il vettore orizzontale verso l’asse è `v`, la perturbazione minima in XY che annulla il prodotto scalare ha modulo `abs(n · v) / norm(n_XY)`. Queste verifiche limitano due spiegazioni semplici, un salto grossolano della griglia e un piccolo errore nella posizione dell’asse. Non garantiscono l’appartenenza a uno stesso pezzo e non certificano la faccia fisica del papiro.

## Quali indizi sono sufficienti

I ritagli hanno tutti la stessa forma, scala e provenienza di formato. Le intestazioni NPY coincidono, così come i primi 134 byte dei 51 TIFF e le loro dimensioni. La regola migliore costruita a posteriori assegnando una sola classe radiale per rotolo, oppure per striscia, concorda al massimo in 9 casi su 17. Questa è la conseguenza del disegno bilanciato.

Al contrario, il rotolo identifica perfettamente il criterio delle normali d’archivio su questi casi. Esiste anche un indizio fra gli ingressi anonimi. Se la quota Z decresce con l’indice di riga della griglia, scegliere keep, altrimenti reverse. Tutte le 56 differenze verticali di ciascuna griglia concordano nel segno e hanno modulo almeno 8,08 voxel. La regola coincide con l’archivio su **17/17**, ma con il proxy radiale soltanto su **8/17**. Si tratta di una verifica successiva alla scelta dei casi e non di una previsione indipendente.

## Contesto delle sei strisce

Lo script `audit_orientation.py` riconsidera anche le finestre sovrapposte prima del vincolo di separazione reciproca. Restano applicati i criteri geometrici, la disgiunzione dagli esperimenti più vecchi e la disponibilità geometrica dei nove cubi e dei 17 strati. L’esistenza dei blocchi TAC per i candidati nuovi non è verificata. Non si amplia il campione.

| Striscia | Finestre sovrapposte ammissibili | Archivio concorde con la direzione radiale | Regola delle righe concorde con l’archivio |
| --- | ---: | ---: | ---: |
| PHerc0125-1040 | 761 | 727 | 761 |
| PHerc0125-1118 | 811 | 784 | 811 |
| PHerc0358-0300 | 167 | 152 | 167 |
| PHerc0358-0350 | 271 | 269 | 246 |
| PHerc0826-0360 | 274 | 225 | 274 |
| PHerc0826-0520 | 238 | 211 | 238 |
| Totale | 2.522 | 2.368 | 2.497 |

L’archivio conserva una classe costante per ciascun rotolo anche nell’insieme ampliato. La regola delle righe diventa imperfetta su PHerc0358-0350. La selezione bilanciata ha dato un peso deliberatamente elevato alle geometrie meno frequenti. Le finestre sono fortemente sovrapposte e le strisce sono state scelte anche per la presenza di entrambi i versi. Non si possono usare tali proporzioni per stimare la prevalenza dei disaccordi nell’archivio completo.

**Implicazione.** La prova può documentare se un metodo locale si avvicina al proxy radiale oppure al verso delle normali d’archivio nelle zone in cui i due criteri divergono. Per sostenere un risultato sull’ordine fisico serve una verifica separata su pile ordinate indipendenti. Il criterio ausiliario da solo ammette una scorciatoia basata sulla geometria senza usare la TAC.

Impronta SHA-256 di `audit_orientation.json`, generato dopo il congelamento, `18f44878f26025850dda66794a5be43e5da289581dcf19c0a3e41f735458d209`. Eseguire `python -B audit_orientation.py` nella cartella privata con la cache completa e i ritagli anonimi intatti. La procedura controlla anche che i dati ricalcolati coincidano con il file preesistente.
