# Lamina · 17 strati per volta

**Su 18 aree verificate, la variante basata sui bordi ha prodotto 16 pile nell’ordine atteso e si è astenuta due volte.** In otto aree ha rispettato la normale nativa e in otto l’ha invertita. La prima versione aveva 16 risposte corrette, un errore e un’astensione. Questo è un confronto privato tra due programmi. Non dimostra di avere trovato scrittura o inchiostro.

[Protocollo di valutazione](prova-native/PROTOCOLLO.md) · [Numero delle aree](prova-native/NOTA.md) · [Selezione e riferimenti](orientamenti-nuovi/privato/PIANO.md) · [Dati e licenze](orientamenti-nuovi/privato/PROVENIENZA.md) · [Tutti gli esiti](prova-native/esiti.json)

## Quanto è utile il risultato

La griglia di una superficie ci dice dove campionare la TAC. Scorrendo le immagini lungo la sua normale si possono ottenere due sequenze, una inversa dell’altra. A chi dispone di una pila già ordinata o di informazioni sicure sulla provenienza conviene conservare quell’ordine. Lamina può suggerirlo quando sono rimasti soltanto i punti della griglia e la TAC corrispondente. Non dovrebbe sostituire il controllo di una persona. In questa prova la normale nativa è il prodotto vettoriale delle tangenti di colonna e di riga, in questo ordine, nello spazio XYZ.

| Rotolo | Pianificate | Verificate | Mantenere / invertire nel riferimento | Originale | Con i bordi |
|---|---:|---:|---:|---:|---:|
| PHerc0800 | 7 | 6 | 5 / 1 | 5 / 1 / 0 | 5 / 0 / 1 |
| PHerc1447 | 7 | 5 | 4 / 1 | 5 / 0 / 0 | 5 / 0 / 0 |
| PHerc0343 | 5 | 5 | 0 / 5 | 4 / 0 / 1 | 4 / 0 / 1 |
| PHerc0211 | 5 | 2 | 0 / 2 | 2 / 0 / 0 | 2 / 0 / 0 |
| **Totale** | **24** | **18** | **9 / 9** | **16 / 1 / 1** | **16 / 0 / 2** |

Le ultime due colonne riportano risposte conformi alla pila pubblicata, errori, astensioni. Nell’area 013 il metodo originale avrebbe invertito erroneamente la pila. La variante corregge l’errore all’unanimità. Nell’area 012 perde una risposta corretta. Cinque voti su sette suggeriscono di mantenere l’ordine, sotto l’80% minimo. Nell’area 003 solo quattro voti sono sufficientemente forti e ben allineati. Ne occorrono almeno cinque. Dei 24 casi previsti, sei sono esclusi perché la correlazione centrale con la pila è inferiore a 0,90. Non sono stati sostituiti.

I criteri locali fissati prima di valutare i file sono soddisfatti, compreso il controllo sui primi cinque casi previsti per rotolo. In quel controllo, 13 pile corrette e due astensioni sui 15 casi verificabili. Invertendo a scopo di verifica l’ordine delle colonne di ciascuna delle 18 griglie, si scambiano le decisioni e rimangono incerte le due aree di prima.

### Dove si può essere tratti in inganno

- Sono aree nuove di rotoli e segmenti già studiati. All’interno dell’area le nove finestre di voto si sovrappongono. Le 272 immagini prodotte non sono 272 prove indipendenti.
- Si sono cercate deliberatamente griglie con versi diversi. La frequenza di ciascun verso non stima la prevalenza su altri archivi. La regola fissa di mantenere sempre o di invertire sempre azzecca 9 casi su 18.
- **Una regola individuata dopo il confronto dai percorsi di origine ne azzecca 18 su 18.** Tutti i nove file provenienti da `tifxyz_original` richiedono di mantenere l’ordine. I sette provenienti da `tifxyz_flattened` e i due ritagli delle griglie registrate richiedono di invertirlo. Questo esito è specifico della selezione. Non abbiamo una verifica della regola su altri dati. Anche il valore non arrotondato della scala originale distingue i gruppi in questa prova. Il nome a monte e la precisione della scala non erano disponibili al programma, che riceveva file anonimi con scala uniforme. La forma del volume resta correlata all’esito. Tenere il verso se la dimensione Z supera 170 voxel e invertirlo negli altri casi darebbe 17 risposte corrette su 18, con una regola scelta dopo la verifica. Lamina usa le dimensioni solo per controllare che le finestre rientrino nel ritaglio.
- Le coppie 001 e 009, 006 e 016 mostrano versi diversi in aree disgiunte dello stesso segmento. Si tratta di versioni di griglia diverse. Non sono stati scambiati i vertici per costruire l’esperimento. Nei quattro casi 001, 006, 008 e 010 i vertici si ritrovano nelle griglie registrate. Negli altri 14 casi nessuno dei 36 vertici coincide esattamente con quelli del reticolo registrato.
- Si verifica l’ordine pubblicato. Il riferimento non è una misura anatomica indipendente della faccia rivolta all’interno e non certifica la leggibilità del testo. Le conoscenze sulla convenzione degli archivi non sono state nascoste a chi ha pianificato l’esperimento. Le previsioni sono state registrate in locale prima del confronto con la chiave. Non c’è un deposito cronologico presso terzi.

## Due controlli diversi sulle immagini

1. Un secondo programma ha interpolato da capo la superficie e i valori 3D nell’ordine atteso. Tutti i **2.720.000** campioni a otto bit dei 272 TIFF coincidono esattamente. È un controllo numerico dell’esportazione sullo stesso volume, non una conferma indipendente del riferimento.
2. **Analisi successiva al confronto.** Abbiamo confrontato i TIFF con la pila pubblicata, riportata in coordinate locali. Per ogni pixel togliamo la media dei 17 campioni di profondità e calcoliamo la correlazione sull'intera area. Sulle 16 aree consegnate la correlazione media è **0,981**, tra 0,965 e 0,999. Per le stesse aree vale 0,398 con la scelta fissa di mantenere e 0,391 invertendo sempre. La registrazione con la pila ha partecipato alla scelta delle aree verificabili e al riferimento. La correlazione illustra il risultato sul campione selezionato. Non è un test indipendente di generalizzazione.

## Riproduzione

Per il controllo senza dati bastano Python 3.12 e le dipendenze in [requirements.txt](orientamenti-nuovi/privato/requirements.txt). Dalla radice estratta, con asserzioni di Python attivate, eseguire i comandi seguenti.

~~~text
python -B verifica.py
python -B prova-native/test_native.py
python -B orientamenti-nuovi/privato/test_reference.py
~~~

Lo script di controllo legge i registri e verifica i voti, le astensioni, le impronte delle previsioni e della chiave, la coerenza degli esiti e la regola per provenienza. Per controllare i singoli pixel occorre avere accesso alle fonti. Le scansioni e le immagini degli strati non sono incluse nel pacchetto.

Per riprodurre le prove sui dati, seguire [la guida ai dati](orientamenti-nuovi/privato/PROVENIENZA.md) se si è autorizzati a usarli. Impostare un solo thread per BLAS e OpenMP. Nella guida specificare come destinazione una nuova cartella chiamata `prova` all’interno di `orientamenti-nuovi/privato`. Poi, dalla radice estratta, eseguire la sequenza seguente. I file generati rimangono sul computer locale. Le istruzioni presuppongono una directory cache completa in `orientamenti-nuovi/privato/cache`.

~~~text
python -B prova-native/fissa.py
python -B prova-native/choose.py orientamenti-nuovi/privato/prova/anonimi ripetizione
python -B prova-native/judge.py orientamenti-nuovi/privato/prova/anonimi ripetizione orientamenti-nuovi/privato/riferimenti.json 4f1163f4c861827189066847e7fb765cf563f755a9900fb7bb619879d23ab189 2e19c6611bae414867f57795ce4379887e542b5c36694b264f51c164ef28713f --save confronto.json
python -B prova-native/plates.py --raw ripetizione --metrics profili.json
~~~

La fotografia dei risultati è in [decisions.json](prova-native/calcolo/decisions.json). Si richiede la stessa impronta del file completo per escludere cambiamenti. Se una libreria o la macchina cambiano le ultime cifre, confrontare i nuovi risultati separatamente senza sovrascrivere l’originale. Le sintesi dei 18 casi sono in [measured.json](prova-native/measured.json). La funzione `plates.py` accede soltanto alla cache locale dei dati. Non genera una copia delle immagini a meno che sia specificata l’opzione aggiuntiva `--arrays`.

Le fonti e le elaborazioni sono descritte nei [crediti integrali](orientamenti-nuovi/privato/PROVENIENZA.md) del Vesuvius Challenge, con licenza [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Il materiale è una verifica privata. Non è stato pubblicato o inviato.
