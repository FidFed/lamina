# Controllo privato del verso radiale locale nelle superfici HerculeX hx4

Piano locale del 28 dicembre 2026. Si congela la selezione prima di prelevare qualsiasi intensità TAC di questa prova. Il disegno è stato studiato sulle sole geometrie e sugli inventari precedenti. Il riferimento primario è un **proxy radiale locale**, ossia il verso che punta all’asse ufficiale sulla stessa sezione. Non è un’annotazione della faccia anatomica né l’ordine verificato di una pila pubblicata. Sono possibili divergenze presso pieghe, delaminazioni, pezzi distaccati e giunzioni. La prova non va aggregata con i confronti diretti su pile ordinate.

## Fonti e motivo della scelta

Si usano tre superfici pubbliche della stessa revisione HerculeX, sottotipo hx4, una per ciascun rotolo. La versione hx4 è archiviata e deprecata dal curatore. I dati documentano il numero di pezzi e mosaici, senza assegnare un identificativo del pezzo ai singoli vertici. Si cerca continuità geometrica locale senza affermare che le finestre appartengano a un unico componente storico certificato. Ogni striscia di nove righe proviene da un solo reticolo pubblicato. Ogni caso è un ritaglio di vertici originali, senza alcuna inversione artificiale.

| Rotolo | Volume ed asse sul medesimo reticolo | Prima riga delle due strisce | Casi per verso nelle due strisce |
| --- | --- | --- | --- |
| PHerc0358 | 20250821151737 | 300 e 350 | 2 e 1 |
| PHerc0826 | 20250821151701 | 360 e 520 | 1 e 2 |
| PHerc0125 | 20250821151825 | 1118 e 1040 | 2 e 1 |

La ricognizione ha provato altre strisce e soglie geometriche, tenendo conto della disponibilità dei due versi e dei limiti del trasferimento. Due sonde della sola coordinata Z su PHerc0125 e PHerc0813 sono state scartate per superamento del limite, prima di richiedere X, Y, normali o TAC delle strisce corrispondenti. Nessuna di queste due strisce entra nel pacchetto. Sulle strisce ammissibili considerate per PHerc0813 non si è ottenuto un numero sufficiente di posizioni con entrambi i versi. Per ogni rotolo e striscia inclusi si richiede uguale numerosità delle due classi. Non si stima la loro frequenza naturale.

La ricognizione geometrica ha rilevato che i vettori nx, ny, nz forniti dall’archivio, descritti come orientati verso il centro, possono divergere dalla direzione radiale punto per punto. Si tratta di una tensione reale tra due definizioni. Includere soltanto i casi concordi avrebbe eliminato uno dei due versi locali. La selezione definitiva usa esclusivamente X, Y, Z, l’asse pubblicato e gli ingombri precedenti. Le normali dell’archivio vengono confrontate a parte e non determinano inclusione o segno del riferimento primario. Nessun risultato o punteggio di Lamina viene consultato.

## Aree e disgiunzione

Sia D la profondità TAC. La massima quota esclusiva ammessa è floor(2D/3) − 128. Verificare su ciascuna striscia selezionata tutti i valori di quota Z prima di leggere le altre coordinate. La linea dell’asse è limitata a un prefisso di punti tutti al di sotto del limite. Interpolare linearmente l’asse tra le quote note, senza estrapolazioni. Anche gli otto blocchi nativi di lato 128 destinati a ciascun caso devono rispettare integralmente la guardia sopra indicata e gli altri limiti della TAC.

Escludere gli 88 blocchi delle prove storiche radial e miste sui medesimi tre rotoli, compresi quelli non utilizzati integralmente. Vietare qualunque condivisione di blocchi fra casi dello stesso rotolo. Richiedere almeno 128 colonne di distanza fra le origini delle griglie e 600 voxel fra i centri di superficie, sia rispetto alle finestre hx4 precedenti sia fra le nuove. Le posizioni di uno stesso rotolo possono comunque essere correlate. Le nove viste dello stesso caso si sovrappongono per costruzione.

## Scelta e verifica dell’asse

Cercare sottogriglie native di 8 × 8 vertici. Per le 49 celle centrali utilizzare il centro bilineare e le derivate di colonna e riga espresse in coordinate XYZ. La normale locale è il versore del prodotto vettoriale colonna × riga. Il versore radiale punta dal punto della griglia all’asse interpolato sulla stessa quota Z. Il criterio è keep se il prodotto scalare fra i due versori è positivo ovunque, reverse se è negativo ovunque.

Tutti i vertici devono essere finiti, positivi e interni alla scansione, con quota all’interno del tratto documentato di asse e distanza radiale di almeno 800 voxel. I quattro lati di ogni cella devono essere lunghi da 8 a 24 voxel. Richiedere modulo del prodotto vettoriale da 100 a 490 voxel quadrati, distanza radiale di ciascun centro di cella almeno 850 voxel, coseno con la normale media rinormalizzata almeno 0,97 e modulo del prodotto radiale di segno concorde almeno 0,92 su tutte le celle. Estendere il controllo ai 12.544 punti di rendering campionando ai centri di sottocelle con passo 1/16. In ognuno richiedere ancora il medesimo segno, modulo radiale almeno 0,90 e distanza radiale di almeno 800 voxel.

In ciascuna striscia procedere prima dal segno meno frequente fra i candidati, scegliendo in ordine decrescente di minimo modulo radiale, poi di minimo coseno di coerenza, infine riga e colonna crescenti. Congelare 18 casi, tre per segno su ciascun rotolo, con uguale numerosità anche nelle singole strisce. Ordinare i nomi a tre cifre per SHA-256 come indicato in mesh_selection.py. Nessuna sostituzione a seguito delle esclusioni.

## Forma identica degli ingressi

Ogni caso dispone di una TAC uint8 ZYX di 224³, con forma uguale per tutti. Le origini dei nove cubi di voto sono il pavimento delle coordinate del centro bilineare meno 63 su ciascun asse, sulle celle locali di riga e colonna 1, 3, 5. Richiedere nove origini distinte e nove cubi 128³ integri. Posizionare il ritaglio il più vicino possibile al centro della superficie, limitando la traslazione fra il minimo e il massimo compatibili con tutti i voti e con gli otto blocchi consentiti. La forma fissa elimina una possibile scorciatoia basata sulla profondità della TAC, emersa in una verifica precedente. Il confronto non elimina ogni possibile indizio presente nella geometria stessa.

Verificare che ogni punto del rendering 112 × 112 sia interamente coperto, comprese le due celle d’interpolazione su ogni asse, da almeno uno dei nove cubi lungo tutto il raggio da −8 a +8 voxel. Sono quindi coperte 17 profondità. La geometria locale si ottiene sottraendo un’origine intera reversibile alle coordinate originali. I file anonimi contengono solo ct.npy e mesh con x.tif, y.tif, z.tif e meta.json a scala 0,0625. Per l’esecuzione locale passo 1 e origine 0. Tutti i TIFF esportati sono coordinate e non immagini di intensità.

## Criterio ausiliario e limiti

Per ogni cella confrontare la normale di griglia con la media normalizzata delle quattro normali dell’archivio ai suoi vertici. Riportare archive_expected soltanto se tutti i vettori sono finiti e non degeneri e i 49 prodotti scalari concordano nel segno con modulo almeno 0,80. Indicare il grado di accordo radiale dell’archivio. Una divergenza non invalida il proxy radiale e non dimostra che l’archivio o la griglia siano sbagliati. Senza una pila di riferimento indipendente il lato fisico non si può dedurre da questo controllo.

Un oggetto HTTP 404 o un cubo di voto integralmente uniforme comportano l’esclusione annotata del caso senza rimpiazzo. Altre anomalie tecniche interrompono la preparazione e richiedono diagnosi. Tenere separati ingressi numerici e chiave in privato/riferimenti.json. Nessuna trascrizione, previsione, pubblicazione o trasmissione di materiale.
