# Prova privata su una sola famiglia di griglie PHerc0172

Piano registrato il 28 dicembre 2026 dopo la ricognizione delle geometrie, prima di acquisire TAC o pile di queste nuove posizioni. Confrontare esclusivamente il verso che riproduce l’ordine numerico della pila pubblicata. L’ordine della pila non certifica la faccia fisica del papiro o la presenza di scrittura.

## Domanda e limiti

Sui ritagli di un’unica famiglia di griglie originali non ancora normalizzate, un metodo locale può stabilire se rendere la pila nel verso della normale colonna × riga in coordinate XYZ oppure in quello opposto? Non fornire al metodo le coordinate globali, il nome originale, la geometria completa, il centro del rotolo o la griglia già normalizzata. La domanda riguarda un flusso di lavoro in cui questi dati esterni mancano. La ricerca di dati reali è mirata alla varietà delle parametrizzazioni. Non si stima quanto frequentemente si osservino nell’archivio.

Questo gruppo usa solo PHerc0172, scansione 20241024131838 a 7,91 µm. Ogni griglia originale è del tipo tifxyz-flattened nel catalogo, in mesh/intermediate/tifxyz_flattened, con suffisso flatboi nella stessa serie di nomi di avvolgimenti wNNN. Il processo di origine è surface_tracing. In seguito il curatore ha pubblicato per le stesse superfici anche una griglia registrata con pila di 33 strati. In tutti i casi il flusso orient-segment ha gli stessi parametri di ribaltamento automatico e di convenzione degli assi. La ricognizione ha identificato 43 numeri di avvolgimento disponibili nelle condizioni richieste. Di questi erano disponibili le geometrie complete delle due versioni per 11, incluse tre con parità della parametrizzazione prevalentemente concorde e otto prevalentemente opposta. Queste valutazioni esplorative hanno preceduto la scelta delle nuove posizioni. Le soglie che ne derivano sono dichiarate più sotto.

## Separazione

La TAC ha forma ZYX 21000 × 6700 × 9100 e blocchi di livello zero 128³. La quota esclusiva massima è floor(21000 × 2/3) − 128 = 13872. L’intera scatola dichiarata di ciascuna griglia è sotto la guardia, come lo sono tutti i blocchi della TAC, le celle interpolate e l’intero ingombro potenziale di ogni tessera di controllo. Ammesse sentinelle solo esterne ai punti e ai relativi vicini di interpolazione. Per le tessere 128² con raggio 16 si usa l’intervallo conservativo [floor(min − 16) − 1, floor(max + 16) + 3) su ogni asse dei vertici di supporto validi.

Sono bloccati tutti i 28 cubi di TAC e i 28 ingombri delle tessere dei due precedenti studi che hanno acquisito dati locali su questa scansione. Sono comprese le esclusioni. Si considerano i registri orientamento e riserve, verificando copertura delle 56 chiavi di acquisizione. Il parallelepipedo degli otto blocchi di ogni nuovo caso e ciascun ingombro di tessera devono essere disgiunti dai corrispondenti ingombri di qualunque caso precedente, di entrambi i tipi. Nessuna chiave di TAC o di pila è condivisa tra casi. All’interno dello stesso caso i nove cubi di voto si sovrappongono per costruzione.

## Selezione geometrica

Sono state verificate le disponibilità dei settori di direzione delle colonne prima del piano. Si scelgono sei coppie di avvolgimenti appartenenti ai due gruppi osservati in ricognizione. Il piano usa soltanto la geometria delle griglie, senza segnali TAC, riferimenti di intensità o risultati dei programmi. Per la direzione planare si considera la somma sulle sei righe dei vettori dall’estremo sinistro all’estremo destro della sottogriglia. L’angolo usa atan2(Y, X) in gradi nella sezione della TAC. I settori sono intervalli di 45 gradi numerati da 0 a 7 a partire da −180. Richiedere modulo della somma XY almeno 180 voxel.

| Coppia | Settore | Primo avvolgimento | Secondo avvolgimento | Angolo iniziale in gradi |
| --- | ---: | ---: | ---: | ---: |
| 1 | 2 | 88 | 80 | −82 |
| 2 | 2 | 92 | 84 | −80 |
| 3 | 0 | 95 | 52 | −165 |
| 4 | 6 | 95 | 64 | 113 |
| 5 | 7 | 92 | 72 | 159 |
| 6 | 0 | 88 | 56 | −152 |

Tutte le finestre sono sottogriglie native contigue di 6 × 6 vertici. Sono vietati ribaltamenti, trasposizioni o ricampionamenti dei vertici di ingresso. Le coordinate globali sono traslate di un’origine intera. Le righe e colonne iniziali sono multipli di tre. I lati devono essere compresi fra 12 e 28 voxel, i moduli dei prodotti vettoriali centrali fra 100 e 700, il coseno minimo tra normali centrali e media normalizzata almeno 0,94. Formare nove centri dei cubi nelle celle interne 1, 2, 3 di entrambi gli assi, con origine floor(centro) − 63. Richiedere origini distinte, copertura entro otto blocchi nativi allineati 128³ e non più di quattro tessere di controllo. Lungo i 17 strati di ciascuno dei 10.000 pixel devono essere disponibili tutti gli otto vicini trilineari all’interno di almeno uno dei nove cubi del caso.

Si procede nell’ordine delle coppie e dei membri in tabella. Privilegiare minor distanza assoluta dall’angolo desiderato, a fasce di due gradi, poi maggior coerenza delle normali a passi di un milionesimo, poi riga e colonna crescenti. Sul secondo membro usare come angolo desiderato l’angolo effettivo del primo. Usare il primo candidato che supera i controlli. La geometria ha consentito le 12 posizioni elencate nella selezione. Numerazione anonima da 001 a 012 secondo l’ordinamento delle impronte SHA-256 definito da choose_pairs.py. La tabella di associazione resta separata.

## Corrispondenza e riferimento

Come in orientamenti-nuovi, campionare ai centri di 100 × 100 sottocelle con passo 1/20. Si parte dal centro di cella della griglia registrata più vicino al centro del ritaglio, entro 24 voxel. Usare cinque passi di correzione locale con le tangenti della griglia registrata. Scartare celle non valide, errori di almeno tre voxel, coseni fra le normali di modulo non superiore a 0,94, variazioni del segno del prodotto scalare e copertura inferiore al 65% di pixel distinti sulla pila di controllo. Controllare dapprima a passo 12 pixel, poi tutti i punti. Richiedere sui 10.000 punti coseno minimo della normale nativa con la media normalizzata maggiore di 0,90. Non imporre un segno di parità. Verificare anche la copertura di ±8,5 voxel dai pixel registrati lungo entrambe le normali.

Il programma da valutare riceve soltanto le TAC in formato NPY uint8 ZYX e le griglie in formato tifxyz con scala 0,05, unità di scansione 1 e origine locale 0. Si usano nove voti e 17 strati con le soglie pubbliche di cinque voti e 80%. Chi esegue il programma congela e comunica l’impronta delle previsioni **prima** che si acquisiscano i contenuti delle pile di riferimento. Prima di tale passaggio si ammettono solo richieste HEAD per il preventivo delle dimensioni della pila, senza corpi di risposta. Si usano risorse pubbliche anonime via HTTPS e si controlla il totale delle nuove letture. I risultati di voto non entrano nella ricostruzione delle risposte.

Dopo il blocco delle previsioni eseguire i due controlli seguenti su ciascun caso.

1. Ricostruire dalla TAC la superficie registrata e confrontarla con la pila pubblicata su 10.000 punti, usando ogni volta il centro del pixel pubblicato più vicino. Richiedere correlazione centrale almeno 0,90. A distanze 1, 2, 4 e 6 le correlazioni tra le differenze osservate e quelle ricostruite devono avere tutte lo stesso segno e modulo almeno 0,50. Trasferire il fattore di orientamento della pila dalla griglia registrata alla griglia nativa tramite la parità fra le normali su tutti i punti. Mantenere la normale nativa se il verso coincide con l’indice di strato crescente.
2. Ricostruire direttamente dalla TAC lungo la normale nativa 17 strati equispaziati da −8 a +8. Confrontarli con i 17 strati pubblicati da 8 a 24 inclusi nei due ordini, togliendo la media lungo la profondità per ciascun pixel prima di calcolare la correlazione globale. L’ordine migliore deve coincidere con il primo controllo, raggiungere correlazione almeno 0,50 e superare l’ordine alternativo di almeno 0,10. Ripetere il controllo per entrambe le riflessioni dei reticoli per verificare l’inversione dei segni. Queste riflessioni non fanno parte degli ingressi del programma.

Escludere senza sostituzione le posizioni con un oggetto HTTP 404, griglia incompatibile, cubo di voto costante o controllo numerico fallito. Ogni altra anomalia tecnica richiede diagnosi. Non cambiare le posizioni. Conservare il conteggio di tutti i casi pianificati, gli esclusi con motivo e le mancate decisioni. I due controlli usano la medesima TAC e la medesima fonte esterna di ordine.

## Indizi da confrontare

Le regole sono fissate prima di aprire le nuove intensità. Per tutte le regole il risultato positivo è keep, il negativo reverse. L’assenza di un segno è un’astensione. Mostrare le due costanti, la regola del solo tipo di griglia e la miglior accuratezza teorica quando si impone una decisione unica per famiglia e per settore. Esporre anche le prestazioni di entrambi i segni di ogni componente cartesiana delle tangenti medie di colonna e di riga e del loro prodotto vettoriale locale. Queste sono regole disponibili su input anonimo. Riportare come controlli anche la direzione verso il centro convenzionale XY del volume nelle coordinate originali e il verso di Z crescente o decrescente al crescere della riga. Sono euristiche geometriche.

Le seguenti regole dispongono di informazioni aggiuntive rispetto al metodo valutato. Tutte sono motivate dal lavoro di ricognizione e dall’ordine storico delle pile già pubblicate. La soglia del nome predice keep per gli avvolgimenti inferiori a 88, reverse altrimenti. La regola della griglia completa predice keep per la mediana positiva della differenza X lungo le colonne degli archi validi. La regola che conosce la griglia registrata usa il segno opposto alla parità della corrispondenza, assumendo il verso standard delle pile osservato nella ricerca precedente. Non usare nessuno di questi indizi per definire le etichette finali. La loro efficacia in questo gruppo specifico va dichiarata esplicitamente. Una soglia perfetta ricavata da questa ricognizione non dimostra applicabilità su un’altra famiglia.

## Riservatezza

La procedura non usa previsioni o codice di voto. Le coordinate e la chiave restano in privato. Nessuna immagine della TAC viene resa o esportata per lettura. Nessuna comunicazione a terzi. Il materiale Vesuvius Challenge è soggetto alle condizioni dei titolari, qui CC BY-NC 4.0.
