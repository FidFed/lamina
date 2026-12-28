# Otto finestre con entrambi i versi radiali

Questa prova verifica se il lettore distingue i due orientamenti presenti in superfici originali di PHerc0358 e PHerc0826. Le finestre sono ritagli diretti di una griglia tridimensionale pubblica. L’ordine delle righe, l’ordine delle colonne e i vertici float32 rimangono invariati. Per ogni rotolo si usano due finestre per ciascun verso geometrico.

**La direzione radiale è un riferimento approssimativo.** Questi campioni non dispongono di strati di riferimento verificati. La direzione usata è quella che, al centro di ogni cella, punta all’asse ufficiale sulla stessa sezione Z. Una piega o una delaminazione possono dissociare il lato fisico della superficie dalla direzione radiale. Anche un accordo perfetto con questa prova non identificherebbe il lato storico di scrittura.

Il pacchetto contiene il ricostruttore, il manifesto con le impronte, le versioni delle dipendenze e questa nota. Non contiene TAC, superfici o campi di riferimento. Le fonti sono pubbliche, senza autenticazione. Il programma non usa modelli, pesi o etichette di inchiostro.

## Esecuzione

Eseguire i comandi dalla cartella che contiene `miste/`. Ambiente provato con Python 3.12.14, NumPy 2.3.5 e Pillow 13.0.0. Il programma esegue le richieste in serie e usa un solo thread per le librerie numeriche. La destinazione deve essere nuova e la cartella superiore deve esistere. Nessun file esistente viene sostituito. In caso di interruzione la cartella parziale rimane sul disco.

Per ricostruire usando una cache privata o uno specchio locale

```text
python miste/ricostruisci.py prova_miste --cache percorso_cache
```

Per autorizzare il recupero dei soli oggetti pubblici previsti

```text
python miste/ricostruisci.py prova_miste --download
```

Per verificare senza rete i file già ricostruiti

```text
python miste/ricostruisci.py prova_miste --verify
```

Solo `--download` consente la rete. Le 88 risorse ammontano a 151.178.976 byte, di cui 16.933.087 da Hugging Face e 134.245.889 da AWS. Le richieste HTTPS usano la verifica TLS. Si accettano i soli URL del manifesto. Per Hugging Face il programma consente anche il reindirizzamento al dominio pubblico di distribuzione osservato, `us.aws.cdn.hf.co`. Il limite complessivo è 152.000.000 byte e ciascuna risposta dati è limitata a 3.000.000 byte. Una modifica alle fonti o al dominio di distribuzione interrompe l’esecuzione.

La sezione `files` del manifesto contiene gli URL sorgente, gli eventuali intervalli inclusivi di byte, le dimensioni e le impronte SHA-256. La cache usa `percorso_cache/cache/<sha256>` dove l’impronta è calcolata sull’URL UTF-8, compreso l’eventuale suffisso `|inizio-fine`. In alternativa uno specchio locale può contenere l’oggetto intero in `percorso_cache/hf/` con il percorso relativo alla revisione, o in `percorso_cache/s3/` con la chiave S3.

Entrambe le modalità di ricostruzione verificano le fonti e ripetono la selezione sulle due strisce complete prima di leggere la TAC. Il controllo finale verifica i 105 file prodotti e ricava di nuovo i 72 cubi dai blocchi locali. Dalla cache si sono ottenuti gli stessi file byte per byte con le versioni indicate. Il percorso HTTPS del ricostruttore è stato collaudato con risposte simulate a partire dalla cache. La verifica è stretta anche per la serializzazione TIFF e JSON.

## Uso separato degli input e del riferimento

Per la valutazione usare i TIFF e il gruppo Zarr corrispondente. Congelare le predizioni prima di aprire `riferimento.json`. Questo file, le coordinate dell’asse e i valori radiali non fanno parte degli ingressi del lettore.

| Rotolo | Cartelle da aprire nella cartella del rotolo | TAC ZYX | Volume originale | Z coperta dai soli cubi di prova |
|---|---|---|---|---|
| PHerc0358 | `A.tifxyz` fino a `D.tifxyz` | `PHerc0358/volume.zarr/0` | 20250821151737 | 2.485–3.873 |
| PHerc0826 | `E.tifxyz` fino a `H.tifxyz` | `PHerc0826/volume.zarr/0` | 20250821151701 | 4.009–5.361 |

I numeri Z sono indici di voxel da zero, estremi inclusi. I gruppi Zarr v2 sparsi mantengono le coordinate globali, il passo isotropo nativo di 9,362 µm e i blocchi originali uint8 di dimensione 128³. Ogni rotolo contiene 32 blocchi. I soli cubi garantiti sono quelli indicati in `punti.json`. **Le regioni mancanti sono ignote** anche quando un lettore Zarr le restituisce come zeri.

Le 72 voci di `punti.json` vanno da A01 a H09, in ordine di riga e poi di colonna. I campi `sample`, `window`, `fraction_yx`, `cell_local_yx` e `cell_global_yx` identificano la finestra e l’angolo superiore sinistro della cella locale e originale. Il calcolo usa `floor(f × N)` con N = 4 celle e f = 0,25, 0,50 e 0,75 su ciascun asse. Il centro `point_zyx` è la media aritmetica float64 dei quattro vertici. L’origine del cubo è `origin_zyx = floor(point_zyx) − 63`. Il file `cubi_sha256.json` contiene le impronte dei cubi ricomposti in ordine C.

Le 72 origini sono diverse. All’interno di ciascuna finestra tutti e nove i cubi si sovrappongono a coppie. Finestre diverse non condividono blocchi TAC. Anche le sedici finestre della precedente prova radiale su questi due rotoli sono escluse. Le unità da confrontare sono otto finestre su due rotoli. Condividono le stesse sorgenti degli esempi radiali precedenti e non rappresentano otto rotoli indipendenti.

## Scelta geometrica prima della valutazione

Le strisce provengono dai TIFF originali non compressi della raccolta [HerculeX di broekzak, revisione d9e4df7](https://huggingface.co/datasets/broekzak/herculex_sheets/tree/d9e4df7959bed7b4882ec2e5f2c2c79e214e9738/old). La [scheda della revisione](https://huggingface.co/datasets/broekzak/herculex_sheets/blob/d9e4df7959bed7b4882ec2e5f2c2c79e214e9738/README.md) indica che le versioni hx4 sono precedenti e deprecate. Qui sono fissate per la riproducibilità e per la disponibilità dei due versi nella griglia nativa. Il passo nominale è di 16 voxel fra vertici. Sono stati letti i metadati, l’intestazione TIFF di 272 byte e nove righe complete per ciascuna coordinata. Due sonde preliminari del solo metadato Z, 800 byte in totale, hanno aiutato a fissare le strisce. La ricostruzione usa direttamente le strisce fissate.

| Rotolo | Righe TIFF incluse | Dimensioni della griglia originale, righe × colonne | Asse interpolato |
|---|---|---|---|
| PHerc0358 | 300–308 | 1.328 × 81.499 | [umbilicus 20260922235631](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0358/representations/umbilicus/20250821151737-umbilicus-20260922235631.json) |
| PHerc0826 | 430–438 | 1.922 × 75.178 | [umbilicus 20260808113303](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0826/representations/umbilicus/20250821151701-umbilicus-20260808113303.json) |

La selezione ha usato solo geometria, posizione, disponibilità e numero di blocchi. Le due strisce sono interamente sotto il terzo superiore Z riservato dal [bando 3D Ink Detection](https://scrollprize.org/prizes). Le finestre finali e tutti i blocchi di TAC sono nel terzo più basso in Z delle scansioni originali, con almeno 128 voxel aggiuntivi di margine. Gli indici Z dei blocchi letti arrivano fino a 3.967 su PHerc0358 e 5.375 su PHerc0826, a fronte di dimensioni Z originali di 14.744 e 16.920 voxel rispettivamente.

Per ogni finestra candidata di 5 × 5 vertici si controllano tutte le 16 celle. I lati devono misurare da 8 a 24 voxel. La normale locale è il prodotto vettoriale della derivata di colonna per la derivata di riga in coordinate XYZ, calcolato al centro bilineare. Si richiede un modulo prima della normalizzazione da 100 a 490 voxel quadrati. Il coseno di ogni normale con la normale media deve essere almeno 0,985. L’asse viene interpolato linearmente alla quota del centro della cella, senza estrapolazioni. La distanza dall’asse deve essere almeno 850 voxel. Il prodotto scalare normalizzato con la direzione radiale deve avere lo stesso segno in tutte le celle e modulo almeno 0,94. Queste soglie finali restringono la ricognizione iniziale, in cui il modulo richiesto era 0,70. La scelta privilegia intenzionalmente casi regolari.

Le finestre devono usare otto blocchi di TAC ciascuna. Per ogni rotolo si scelgono prima due finestre a segno positivo, poi due a segno negativo. Si escludono blocchi già usati e si richiedono almeno 128 colonne di distanza fra le origini sul TIFF e almeno 1.000 voxel fra i punti centrali campionati. Si massimizzano nell’ordine il minimo modulo del prodotto radiale e il minimo coseno con la normale media. A parità si preferiscono gli indici più piccoli di riga e colonna. I nomi sono assegnati ordinando le impronte delle stringhe `rotolo/riga/colonna`. Il programma ripete questi passaggi e verifica che le origini risultanti coincidano con il manifesto.

## Limiti del confronto

Il file `riferimento.json` contiene per ogni punto la normale centrale XYZ in `normal_xyz_dx_cross_dy`, l’asse in `axis_xyz`, la direzione unitaria verso l’asse in `radial_direction_zyx`, il raggio in `radius_vox`, il prodotto in `radial_dot_xyz` e il segno in `radial_sign_xyz`. Il segno +1 corrisponde a conservare la normale originale e −1 a invertirla per puntare verso il centro.

| Rotolo | Minimo modulo del prodotto con la direzione radiale | Minimo coseno con la normale media | Raggio minimo in voxel | Distanza minima fra punti centrali in voxel |
|---|---:|---:|---:|---:|
| PHerc0358 | 0,996743 | 0,994991 | 917,24 | 1.352,42 |
| PHerc0826 | 0,986671 | 0,993340 | 860,30 | 1.015,19 |

I primi tre valori sono calcolati sulle 16 celle di ciascuna finestra, comprese quelle non campionate per la TAC. La forte concordanza deriva anche dalla selezione. Non misura l’accuratezza del lettore e non permette di stimare la frequenza dei due versi sull’intera superficie. In particolare la direzione verso l’asse può risultare ambigua nelle zone piegate, proprio quelle meno rappresentate in questa prova.

## Provenienza e condizioni

Le superfici sono pubblicate da [broekzak](https://huggingface.co/datasets/broekzak/herculex_sheets) con il software [HerculeX di adambetka2](https://github.com/adambetka2/HerculeX). La scheda del dataset, il [catalogo AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) e il [file di licenza](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/LICENSE.txt) riportano [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Conservare attribuzione, collegamento alla licenza, descrizione dei ritagli e impiego non commerciale. Rispettare le [condizioni di divulgazione](https://scrollprize.org/faq) per eventuali nuove scoperte.

Attribuzione delle TAC — Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge.

