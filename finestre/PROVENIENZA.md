# Cinque finestre della superficie w035 di PHerc0139

Esempio per verificare il verso di una superficie mediante la [discussione pubblica della PR 3161 di ScrollPrize/villa](https://github.com/ScrollPrize/villa/pull/3161). Le finestre riprendono gli esempi dei revisori. La griglia di nove celle per finestra e il confronto locale fra TAC e strati ufficiali sono la procedura di verifica adottata qui. La prova non ricostruisce un’intera immagine renderizzata, né riesegue una revisione storica di Villa.

Il pacchetto contiene solo il programma, il manifesto con le impronte, le versioni delle dipendenze e questa nota. Le immagini, i volumi, le coordinate di superficie e il riferimento numerico vengono ricostruiti localmente. Il rotolo di sviluppo PHerc0139 è esterno ai tredici elencati dal [bando 3D Ink Detection](https://scrollprize.org/prizes). La procedura non usa etichette di inchiostro.

## Esecuzione

Eseguire i comandi dalla cartella che contiene `finestre/`. Ambiente provato con Python 3.12.14, NumPy 2.3.5 e Pillow 13.0.0. Il programma legge direttamente lo Zarr v2 non compresso. La destinazione deve essere nuova e la cartella superiore deve esistere. In caso di interruzione la cartella parziale rimane sul disco. Nessun file esistente viene sostituito.

Per ricostruire usando una cache privata o uno specchio locale

```text
python finestre/ricostruisci.py prova_finestre --cache percorso_cache
```

Per autorizzare il recupero dei soli oggetti pubblici previsti

```text
python finestre/ricostruisci.py prova_finestre --download
```

Per verificare senza rete i file già ricostruiti

```text
python finestre/ricostruisci.py prova_finestre --verify
```

Solo `--download` consente la rete. Le 110 risorse pubbliche ammontano a 162.586.596 byte di contenuto. Le richieste usano HTTPS con verifica TLS, senza reindirizzamenti o credenziali, sul solo dominio AWS del manifesto. Il limite complessivo è 164.000.000 byte e ciascun oggetto può pesare al massimo 2.097.152 byte. Il manifesto identifica i file sorgente e gli intervalli di byte nella sezione `files`. Le impronte sono SHA-256. La cache usa `percorso_cache/cache/<sha256>` dove l’impronta è calcolata sulla chiave UTF-8, compreso l’eventuale suffisso `|inizio-fine`. In alternativa lo specchio locale può contenere l’oggetto intero in `percorso_cache/<chiave S3>`, senza suffisso.

Il programma verifica il manifesto, la dimensione e l’impronta di ogni fonte letta. Ricalcola l’allineamento durante la ricostruzione. L’opzione `--verify` controlla i 110 file prodotti e ricava di nuovo i 45 cubi interi dai blocchi locali. Ricontrolla le celle, le coordinate, i ritagli TIFF e il riempimento di E. Con le versioni indicate la prova dalla cache ha riprodotto tutti i file byte per byte. La modalità di rete del ricostruttore è stata provata con risposte simulate dalla stessa cache. La verifica è stretta anche per la serializzazione TIFF e JSON.

## Input e coordinate

Le [tre matrici TIFF e meta.json originali](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/segments/20260317000000-w035_2026031718/mesh/20260317000000-on-20250728140407-9.362um.tifxyz/meta.json) vengono copiate integralmente in `originale.tifxyz/`. Le matrici sono float32, 291 righe per 262 colonne. Vengono creati altri sei tifxyz locali con il sottoinsieme dei vertici, lo stesso passo, un identificativo locale e i limiti ricalcolati sui vertici validi. Gli indici partono da zero. I numeri di cella indicano l’angolo superiore sinistro nel sistema di coordinate del TIFF ritagliato.

| Cartella | Righe dell’originale | Colonne dell’originale | Righe locali delle celle | Colonne locali delle celle |
|---|---|---|---|---|
| `A.tifxyz` | 16–49 | 208–241 | 8, 16, 24 | 8, 16, 24 |
| `B.tifxyz` | 8–41 | 208–241 | 21, 24, 27 | 17, 20, 23 |
| `C.tifxyz` | 32–41 | 148–157 | 2, 4, 6 | 2, 4, 6 |
| `D.tifxyz` | 32–47 | 148–186 | 3, 7, 11 | 9, 19, 28 |
| `E.tifxyz` | 70–79 | 136–145 | 2, 4, 6 | 2, 4, 6 |
| `E_pad.tifxyz` | stessi vertici di E | stessi vertici di E | 2, 4, 6 | 2, 4, 6 |

Nella tabella gli intervalli elencano il primo e l’ultimo indice incluso. Il manifesto usa intervalli semiaperti. Il caso B usa il ritaglio di rendering a scala 1 con origine X = 280, Y = 360 e dimensione 240 × 240. Il passo nominale di 20 pixel identifica 12 × 12 celle a partire da X = 14, Y = 18. Le celle nell’originale hanno indici Y = 29, 32, 35 e X = 225, 228, 231. In E_pad il riempimento a destra e in basso usa −1 in tutte le coordinate fino a 450 × 450 vertici. Le celle valide restano 9 × 9. Questa variante riusa i nove punti di E.

In ogni finestra si prendono il prodotto cartesiano delle frazioni 0,25, 0,50 e 0,75 e l’indice di cella `floor(f × N)` su ciascun asse, dove N è il numero di celle. L’eventuale origine del ritaglio B viene aggiunta dopo l’arrotondamento per difetto. Il punto 3D è la media aritmetica float64 dei quattro vertici della cella. L’origine del cubo vale `floor(point_zyx) − 63` componente per componente.

Il file `punti.json` contiene le 45 voci da A01 a E09, in ordine di riga e poi di colonna. I campi `window`, `fraction_yx`, `cell_local_yx` e `cell_global_yx` individuano le celle. I campi `point_zyx` e `origin_zyx` sono coordinate assolute nella [TAC nativa di PHerc0139](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/0/.zarray) in voxel isotropi da 9,362 µm.

Il gruppo sparso `volume.zarr/0` conserva la forma globale ZYX 20.974 × 6.621 × 6.621. Sono presenti 76 blocchi integrali originali di 128³ voxel uint8 con separatore `/`. I soli cubi garantiti sono quelli definiti da `punti.json`. **Le regioni mancanti sono ignote** anche quando un lettore Zarr le restituisce come zeri. Il file `cubi_sha256.json` contiene le impronte dei cubi ricomposti in ordine C. Le 45 origini sono tutte diverse, ma 152 delle 990 possibili coppie di cubi hanno voxel in comune. Si tratta di cinque prove locali sulla stessa superficie, con sovrapposizioni intenzionali.

## Verifica del verso a posteriori

Conservare `riferimento.json` separato dal lettore. Per ottenere il riferimento si usano i sei strati centrali da 11 a 16 inclusi, indicizzati da zero, dei 28 [strati ufficiali](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/segments/20260317000000-w035_2026031718/surface-volumes/9.362um-1.2m-113keV-volume-20250728140407.zarr/.zattrs). Si leggono 23 intervalli di byte in altrettante tessere, limitati ai sei strati. In ciascuna cella si confrontano i 400 pixel di riferimento con la TAC, per 18.000 posizioni complessive. I punti di prova restano i 45 centri definiti prima di questo confronto.

Per ogni pixel la coordinata di superficie è `(indice + 0,5) × scala` con la scala effettiva del file meta.json. La mappa bilineare della cella restituisce la posizione e le due derivate. In coordinate XYZ si definisce la normale unitaria tramite il prodotto vettoriale della derivata di colonna per quella di riga. L’interpolazione trilineare della TAC lungo questa normale a distanza ±0,5, ±1,5 e ±2,5 voxel produce sei valori per pixel. Si confrontano entrambi i versi con gli strati ufficiali e si sceglie quello con errore quadratico medio in radice, RMSE, più basso. Si verifica anche il segno della correlazione fra le differenze degli strati estremi.

Ogni voce di `riferimento.json` contiene la normale centrale XYZ in `normal_xyz_dx_cross_dy`, il segno misurato in `stack_sign_xyz` e la direzione crescente degli strati ufficiali già corretta in `stack_direction_zyx`. Scambiare l’ordine delle componenti da XYZ a ZYX prima di calcolare il prodotto vettoriale ne inverte il segno. Per tutte le 45 celle il riferimento usa −1 in XYZ, equivalente a +1 quando il prodotto colonna per riga viene calcolato direttamente in ZYX.

| Finestra | Correlazione minima al centro | Correlazione minima sui sei strati orientati | Minimo valore assoluto della correlazione delle differenze | Minimo rapporto fra RMSE errato e corretto |
|---|---:|---:|---:|---:|
| A | 0,999796 | 0,999138 | 0,996888 | 34,34 |
| B | 0,999888 | 0,998142 | 0,997129 | 19,14 |
| C | 0,999807 | 0,996758 | 0,995344 | 18,22 |
| D | 0,999925 | 0,994739 | 0,980952 | 11,32 |
| E | 0,999867 | 0,998859 | 0,992818 | 32,30 |

I valori centrali sono la media delle due intensità a ±0,5 voxel. Tutte le correlazioni sono di Pearson. Questi risultati verificano l’ordine locale degli strati pubblici. Non dimostrano l’orientamento di ogni cella del segmento, il lato storico di scrittura o l’accuratezza del lettore da valutare. Eventuali varianti della PR possono astenersi su finestre piccole e avere comportamenti diversi da quelli discussi nei commenti originari.

## Provenienza e condizioni

L’[archivio AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) consente accesso anonimo. Il [catalogo Vesuvius Challenge](https://scrollprize.org/data) e il [file di licenza](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/LICENSE.txt) riportano [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Conservare attribuzione, collegamento alla licenza, descrizione delle modifiche e impiego non commerciale. Rispettare le [condizioni di divulgazione](https://scrollprize.org/faq) per eventuali nuove scoperte.

Attribuzione — Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge.

