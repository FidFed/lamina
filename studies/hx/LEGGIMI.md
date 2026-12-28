# Lamina su tre rotoli con griglie HerculeX HX4

Controllo privato del 28 dicembre 2026. La domanda è se un programma che vede un piccolo ritaglio della TAC e una griglia locale riesca a indicare il verso dell’asse, anche quando il verso cambia nella stessa striscia di superficie. La selezione è intenzionalmente bilanciata. Un riferimento ricavato dall’asse rimane un’approssimazione dell’orientamento fisico. Questa prova va tenuta separata da quella sulle pile di immagini già ordinate.

## Risultato

| Metodo | Concorde con l’asse | Opposto | Senza risposta |
|---|---:|---:|---:|
| Conservare il verso in ogni caso | 8 | 9 | 0 |
| Invertirlo in ogni caso | 9 | 8 | 0 |
| Migliore scelta fissa per ciascuna delle sei strisce, conoscendo tutti gli esiti | 9 | 8 | 0 |
| Seguire le normali allegate all’archivio HX4 | 8 | 9 | 0 |
| Lamina originale | 14 | 0 | 3 |
| Lamina con contrasto delle fibre | 15 | 0 | 2 |

La variante ha mantenuto 7 griglie, ne ha invertite 8 e si è astenuta su 001 e 007. Rispetto alla versione originale ha recuperato 013. Il file mancante nel caso 005 ha dato una risposta HTTP 404. La posizione è rimasta esclusa, senza sostituzione. Per tutte le 17 aree verificabili, invertire le colonne della griglia modifica la decisione nel modo previsto e conserva le astensioni. Le 255 immagini prodotte misurano 112 × 112 pixel. Il secondo campionatore non ha trovato alcuna differenza su 3.198.720 pixel.

Il [piano dei dati](orientamenti-hx/privato/PIANO.md) precede il prelievo delle intensità. Il [protocollo del metodo](prova-hx/PROTOCOLLO.md) fissa la procedura di giudizio. Le [impronte registrate prima del confronto](prova-hx/COMMIT.txt) permettono il controllo dell’integrità locale. La separazione è organizzativa, con accesso allo stesso computer. Manca una marca temporale esterna. I numeri per caso sono in [esiti.json](prova-hx/esiti.json).

## Come interpretare la discrepanza

Solo **6 delle 15 risposte** conservano il verso dei vettori di archivio. Per gli altri nove esempi il prodotto scalare medio fra i vettori pubblicati e la direzione radiale è inferiore a −0,96. Anche in corrispondenza di queste zone il programma ha seguito l’asse. La costruzione delle normali e la curvatura locale possono avere effetti diversi. I dati non provano che l’archivio sia errato o che si possa identificare il lato scritto.

Il controllo successivo [sugli indizi geometrici](orientamenti-hx/privato/INDIZI-PRIVATI.md) mostra che il comportamento dei vettori di archivio può essere riprodotto sui 17 casi con il solo andamento della quota verticale. Le 2.522 finestre di contesto sono sovrapposte e includono gli esempi. In 2.368 finestre il verso d’archivio e l’asse concordano. La selezione dei 17 casi enfatizza i disaccordi. Queste frequenze non stimano la prevalenza nell’insieme dei rotoli. HX4 è una revisione storica deprecata.

## Controlli ripetibili

La prima verifica usa solo i file inclusi. Ricostruisce i voti a partire dai vettori e dai punteggi, verifica le impronte e conta esiti, esclusioni e controlli. Non richiede connessione, TAC o librerie aggiuntive.

~~~sh
python -B verifica.py
~~~

Per rifare i calcoli sui dati originali consultare [provenienza e istruzioni](orientamenti-hx/privato/PROVENIENZA.md). L’archivio non contiene dati TAC, superfici o immagini. Tenere separati i file con i riferimenti fino al termine della previsione. I comandi seguenti partono dalla cartella estratta, con Python 3.12 e le dipendenze in requirements.txt, dopo aver ricostruito la cartella prova sotto orientamenti-hx/privato. La calibrazione dei punteggi usa indici di voxel. La corrispondenza con l’unità fisica è 9,362 µm per voxel.

~~~sh
python -B prova-hx/fissa.py
python -B prova-hx/test_native.py
python -B prova-hx/choose.py orientamenti-hx/privato/prova/anonimi risultati
python -B prova-hx/judge.py orientamenti-hx/privato/prova/anonimi risultati orientamenti-hx/privato/prova/privato/riferimenti.json 096f8284982fbcdef251d90e83a304ceac6e41196b63128f3da6c5927228b35c 417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f --save confronto.json
~~~

Il comando finale richiede la riproduzione esatta dei byte delle previsioni e della chiave. Con altri ambienti matematici possono variare le ultime cifre. In quel caso non sostituire i file inclusi. Registrare separatamente tutte le differenze. L’audit descrittivo facoltativo audit_orientation.py cerca i ritagli in orientamenti-hx/anonimi e la cache nella cartella privato. Per usarlo, copiare la directory prova/anonimi nella prima posizione.

Tutti i materiali sono qui per revisione privata. Nessuna licenza viene concessa con questa copia di lavoro. Rispettare attribuzioni e condizioni delle risorse elencate nella scheda di provenienza.
