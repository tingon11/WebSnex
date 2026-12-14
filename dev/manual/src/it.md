# Manuale di WebSnex

WebSnex acquisisce pagine web a fini probatori: apre un browser forense isolato (Firefox ESR guidato con WebDriver BiDi), fissa le prove che l'operatore sceglie (istantanee, sorgenti, registro di rete, file scaricati), annota ogni operazione in un registro di audit a catena di hash e chiude ogni sessione con un manifest delle impronte, una marca temporale e, se lo vuoi, la firma dell'operatore. I casi si chiudono con un sigillo e i report PDF finali e si archiviano in uno zip verificato.

Questo manuale descrive ogni schermata e ogni impostazione, poi segue passo per passo un'acquisizione completa del sito https://www.bbc.com/.

> Le immagini mostrano un **caso dimostrativo** (DEMO-001/2026, «Operatore Demo», cartella `C:\WebSnex-Demo`): i dati sono inventati e servono solo come esempio. I numeri rossi nelle immagini corrispondono ai numeri tra parentesi nel testo, per esempio (3).

## Indice

1. [Prima apertura: lingua e disclaimer](#1-prima-apertura-lingua-e-disclaimer)
2. [La finestra principale](#2-la-finestra-principale)
3. [La configurazione](#3-la-configurazione)
4. [Esempio completo: acquisizione di www.bbc.com](#4-esempio-completo-acquisizione-di-wwwbbccom)
5. [Che cosa c'è nella cartella del caso](#5-che-cosa-cè-nella-cartella-del-caso)
6. [Che cosa fa WebSnex sulla pagina](#6-che-cosa-fa-websnex-sulla-pagina)
7. [Buone pratiche e problemi frequenti](#7-buone-pratiche-e-problemi-frequenti)

## 1. Prima apertura: lingua e disclaimer

WebSnex è portable: non si installa. Si avvia `WebSnex.exe` (oppure, dai sorgenti, `python gui.py`) dalla sua cartella, anche da una chiavetta USB. Configurazione, componenti scaricati, file temporanei e casi restano nella cartella del programma.

Alla prima apertura WebSnex chiede la lingua. La scelta vale per l'interfaccia e per i report PDF e si può cambiare in qualsiasi momento dalla scheda [[=Generale]] della configurazione.

![Scelta della lingua alla prima apertura]({IMG}/01_lingua.png)

Subito dopo compare il disclaimer, nella lingua scelta. Va letto fino in fondo: con [[terms:1]] (1) il programma parte e la versione accettata viene annotata in `config.json`; con [[terms:2]] (2) il programma si chiude. Se il testo del disclaimer cambia in una versione futura, viene chiesto di nuovo. Il testo resta consultabile dal pulsante [[Disclaimer]] della scheda [[=Generale]].

![Disclaimer]({IMG}/02_disclaimer.png)

## 2. La finestra principale

![La finestra principale]({IMG}/03_principale.png)

La finestra principale ha tre parti: la colonna dei comandi a sinistra, l'area di lavoro al centro e una barra di stato in basso.

**[[=Lavoro]]** (in alto a sinistra):

- (1) [[☰  Casi]]: l'elenco dei casi, con i comandi per aprirli, consultarli, controllarli, sigillarli, archiviarli ed esportarli.
- (2) [[▸  Caso corrente]]: i dati del caso su cui stai lavorando e l'avvio di una nuova sessione nel browser forense.
- (3) [[⚙  Configurazione]]: le schede delle impostazioni (capitolo 3).

**[[=Strumenti]]**:

- (4) [[Salva configurazione]]: scrive le impostazioni in `config.json`. Le impostazioni vengono salvate anche all'avvio di ogni sessione e alla chiusura del programma.
- (5) [[Apri cartella dei casi]]: apre in Esplora risorse la cartella che contiene i casi.
- (6) [[📖  Manuale]]: apre questo manuale in una finestra, con l'indice dei capitoli e la ricerca (Ctrl+F).

**[[=Verifiche]]**:

- (7) [[◷  Confronta l'ora con NTP]]: confronta l'orologio del PC con il server NTP indicato nella scheda [[=Tempo e firma]] e mostra lo scarto.
- (8) [[Aggiorna lo stato dei componenti]]: cerca di nuovo Firefox e gli altri componenti (utile dopo uno scaricamento).

**[[=Stato]]** (9): cinque spie riassumono se tutto è pronto. *GECKO* è la versione di Firefox trovata, *[[=CANALE]]* il canale (ESR è quello consigliato per acquisizioni ripetibili), *[[=RETE]]* l'uscita in rete del browser forense, *[[=ORA]]* lo scarto dell'orologio rispetto a NTP, *[[=DISCO]]* se la cartella dei casi è scrivibile. Verde = a posto, giallo = da guardare, rosso = da correggere.

Nell'intestazione, la casella (10) mostra il numero del caso corrente e a destra (11) lo stato del browser forense (fermo, in avvio, acquisizione in corso, chiusura). La barra in basso (12) riporta l'esito dell'ultima operazione; a destra ci sono il sistema operativo e i riferimenti dell'autore.

Nelle schede della configurazione e nel caso corrente compaiono anche cinque riquadri riassuntivi: caso, operatore, motore (versione di Firefox), uscita in rete e orologio. In giallo quello che manca ancora.

## 3. La configurazione

Premi (3) [[⚙  Configurazione]] e scegli una scheda. Ogni scheda è descritta qui sotto con tutte le sue voci. Nell'esempio di questo manuale la configurazione usata è: logo e intestazione dell'ente, firma del manifest **spenta** (nessun certificato caricato), archivio HAR e filmato **spenti**, il resto come da impostazioni predefinite.

### 3.1 Generale

![Scheda Generale]({IMG}/04_generale.png)

Riquadro **[[=Intestazione dei report]]**: logo e tre righe dell'azienda, dell'ente o del reparto dell'operatore. Compaiono in grande sulla copertina dei report PDF e in piccolo nella testata di ogni pagina.

- (1) La scheda [[=Generale]].
- (2) [[=Logo]]: il percorso del logo. Si sceglie con (3) [[Sfoglia…]] (PNG o JPG; sfondo trasparente consigliato). Il file viene copiato nella cartella `branding` del programma e la sua impronta viene annotata nel report. Nell'esempio è il logo di OSInt Info.
- (4) L'anteprima del logo scelto.
- (5) [[=Riga 1]], (6) [[=Riga 2]], (7) [[=Riga 3]]: le righe dell'intestazione, per esempio ente, reparto e sede. Nell'esempio la riga 1 è «OSInt Info» e le altre restano vuote.
- (8) [[Rimuovi il logo]]: toglie il logo dai report.

Riquadro **[[=I casi]]**: un promemoria su come funzionano i casi (restano aperti finché non li chiudi e sigilli dalla pagina [[=Casi]]).

Riquadro **[[=Lingua]]**:

- (9) La lingua dell'interfaccia e dei report PDF. Il cambio vale subito (la finestra si ricostruisce nella nuova lingua); i report già creati restano nella lingua in cui sono nati. Durante una sessione di acquisizione la lingua non si può cambiare.
- (10) [[Disclaimer]]: rilegge il disclaimer accettato alla prima apertura.

### 3.2 Destinazione

![Scheda Destinazione]({IMG}/05_destinazione.png)

- (1) La scheda [[=Destinazione]].
- (2) [[=Cartella]]: dove nascono i casi. Ogni caso ha la sua cartella con il registro di audit (`audit.jsonl`); dentro, ogni sessione ha una cartella con data e ora, mai riusata. Vuoto = la cartella `cases` accanto al programma.
- (3) [[Sfoglia…]]: sceglie un'altra cartella (per esempio un disco esterno dedicato alle prove).

### 3.3 Percorso di rete

![Scheda Percorso di rete]({IMG}/06_rete.png)

Riquadro **[[=Da dove esci]]**: come il browser forense esce in rete. Il proxy vale solo per il browser forense, non per il resto del PC.

- (1) La scheda [[=Percorso di rete]].
- (2) **[[=Uscita]]**: [[=nessuno]] (diretta), *HTTP*, *SOCKS5* oppure *Tor*. Con *Tor* WebSnex usa il servizio Tor già attivo sul PC (SOCKS5 su 127.0.0.1:9050 se non indichi altro) oppure avvia il Tor scaricato nella scheda [[=Componenti]] e lo ferma a fine sessione.
- (3) [[=Host]] e (4) [[=Porta]] del proxy (per Tor si possono lasciare vuoti).
- (5) [[=SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)]]: con un proxy SOCKS5 anche i nomi dei siti vengono risolti dal proxy, così le richieste DNS non escono dal PC.
- (6) [[=VPN in uso]]: testo libero (per esempio fornitore e città) annotato nel registro di audit. WebSnex non gestisce la VPN: la annota.
- (7) **DNS**: il server DNS. *sistema* usa quello del PC (di solito il router); *Google*, *Cloudflare*, *Quad9* sono server pubblici; *personalizzato* usa gli indirizzi indicati in (8). Il server pubblico vale per il rilievo DNS del sito e per la copia dei pacchetti; senza copia dei pacchetti il browser usa il DNS-over-HTTPS dello stesso fornitore. Con un proxy che risolve i nomi decide il proxy. Il server usato finisce nel registro di audit. Nell'esempio: *Google*.
- (8) [[=DNS personalizzato]]: uno o due indirizzi IP, con la scelta *personalizzato*.

Riquadro **[[=Fotografia della rete]]**: prima di navigare WebSnex fissa nella cartella del caso com'era la rete in quel momento.

- (9) [[=IP pubblico di uscita]]: l'IP con cui il browser esce in Internet, visto dal browser stesso (quindi dietro lo stesso proxy o VPN).
- (10) [[=Servizio IP]]: il servizio che restituisce l'IP pubblico (predefinito `https://api.ipify.org`).
- (11) [[=Indirizzi IP del sito (DNS)]], (12) [[=Intestatario del dominio (whois)]], (13) [[=Strada fino al sito (traceroute)]]: i rilievi sul sito di partenza, salvati nella cartella `network` della sessione con la loro impronta. DNS e traceroute partono dal PC: con un proxy attivo vengono saltati per non rivelare l'IP reale.

Riquadro **[[=Traffico grezzo]]**:

- (14) [[=Copia dei pacchetti del browser forense in formato pcapng]]: oltre al registro HTTP, la copia dei pacchetti del solo browser forense (il traffico degli altri programmi non entra nel file). La cattura la fa pktmon, incluso in Windows, e richiede i diritti di amministratore: all'avvio della sessione Windows chiede la conferma. Nell'esempio è spenta.
- (15) [[=Salva anche le chiavi TLS della sessione]]: con la copia dei pacchetti, le chiavi per rileggere in chiaro il traffico cifrato con Wireshark.

Sotto, una riga indica se la cattura dei pacchetti è disponibile su questo PC.

### 3.4 Prove

![Scheda Prove]({IMG}/07_prove.png)

Riquadro **[[=Che cosa si può fissare]]**: i pulsanti disponibili nella finestra della sessione. Ogni file viene sigillato con l'impronta nel momento in cui nasce.

- (1) La scheda [[=Prove]].
- (2) [[=Istantanea dell'area visibile (PNG)]]: la parte di pagina visibile nella finestra del browser.
- (3) [[=Istantanea della pagina intera (PNG)]]: tutta la pagina, dall'alto in basso.
- (4) [[=Sorgente della pagina così com'è nel browser (DOM)]]: il codice HTML della pagina come l'ha costruito il browser.
- (5) [[=Un'istantanea da sola a ogni pagina caricata]]: un'istantanea automatica a ogni nuova pagina.

Riquadro **[[=Registrazione continua]]**: ciò che viene registrato da solo per tutta la sessione.

- (6) [[=Sorgente e impronta di ogni pagina caricata]].
- (7) [[=File scaricati nella cartella della sessione, con impronta]].
- (8) [[=Registro HTTP: ogni richiesta e risposta, con intestazioni e orari]] (`network/http-log.jsonl`).
- (9) [[=Archivio HAR 1.2, con i contenuti delle risposte]]: nasce alla chiusura dal registro HTTP. **Spento** nell'esempio.
- (10) [[=Filmato della sessione (finestra del browser)]]: riprende solo la finestra del browser forense, anche se coperta da altre finestre. **Spento** nell'esempio.
- (11) [[=Fotogrammi/s]]: fotogrammi al secondo del filmato (da 1 a 30, consigliati 10-15).

### 3.5 Sigilli

![Scheda Sigilli]({IMG}/08_sigilli.png)

- (1) La scheda [[=Sigilli]].
- (2) SHA-256 è sempre calcolato su ogni prova.
- (3) [[=Aggiungi SHA-1]] e (4) [[=Aggiungi MD5]]: impronte aggiuntive per i laboratori che le chiedono ancora (da sole non bastano più).
- (5) [[=Registro di audit a catena di hash]]: ogni riga del registro porta l'impronta della precedente; togliere o cambiare una riga rompe la catena.
- (6) [[=Manifest con le impronte alla chiusura (manifest.json + .sha256)]]: alla chiusura della sessione, l'elenco di tutti i suoi file con l'impronta. Su questo file si appoggiano marca temporale e firma.

### 3.6 Tempo e firma

![Scheda Tempo e firma]({IMG}/09_tempo_firma.png)

Riquadro **[[=Ora certa]]**:

- (1) La scheda [[=Tempo e firma]].
- (2) [[=Confronta l'ora del PC con NTP]]: all'apertura di ogni acquisizione l'orologio del PC viene confrontato con un server NTP e lo scarto finisce nel registro. Gli orari sono sempre scritti in UTC e in ora locale.
- (3) [[=Server NTP]] (predefinito `pool.ntp.org`) e (4) l'esito dell'ultimo confronto.

Riquadro **[[=Marca temporale e firma]]**:

- (5) [[=Marca temporale RFC 3161 sul manifest]]: una TSA (autorità di marcatura temporale) attesta che il manifest esisteva a quell'ora. Nasce `manifest.json.tsr`, verificato subito. Alla TSA viene inviata solo l'impronta del manifest, dal PC e non dal proxy del browser.
- (6) [[=Servizio TSA]]: l'indirizzo della TSA principale (predefinito `https://freetsa.org/tsr`).
- (7) [[=TSA di riserva]]: altre TSA, separate da spazi, provate in ordine se la principale non risponde. Se nessuna risponde, la marca si chiede più tardi dalla pagina [[=Casi]] ([[⏱  Marca temporale mancante]]) e viene ritentata alla chiusura del caso.
- (8) [[=Firma del manifest (CMS / PKCS#7 staccata)]]: firma il manifest con il certificato dell'operatore (`manifest.json.p7s`). **Spenta** nell'esempio: nessun certificato caricato.
- (9) [[=Certificato]]: il file .p12 / .pfx dell'operatore. La password si chiede a ogni sessione e non viene salvata.
- (10) [[Prova la TSA]]: chiede una marca di prova a ogni TSA indicata e mostra quali rispondono.
- (11) [[Prova il certificato…]]: apre il certificato con la sua password e ne mostra titolare, emittente e scadenza.
- (12) L'esito delle prove. Nell'esempio tutte le TSA hanno risposto (✔).

Se la firma è accesa ma all'avvio della sessione il certificato non si apre, WebSnex offre di proseguire **senza firma**: la scelta viene annotata nel registro e i report indicano la sessione come «non firmata per scelta dell'operatore».

### 3.7 Browser

![Scheda Browser]({IMG}/10_browser.png)

Riquadro **[[=Motore Gecko]]**:

- (1) La scheda [[=Browser]].
- (2) **firefox.exe**: il Firefox da usare. Vuoto = il Firefox ESR portable scaricato nella scheda [[=Componenti]]; se manca, quello installato sul PC.
- (3) Versione, build e provenienza del Firefox trovato (verde = ESR).

Riquadro **[[=Profilo isolato]]**: il browser forense non tocca mai il tuo Firefox. Parte con un profilo vuoto, senza cronologia, cookie, estensioni, telemetria o aggiornamenti.

- (4) [[=Profilo]]: [[=usa e getta]] (eliminato alla chiusura) oppure [[=conserva nel caso]] (se servono cookie e cache della sessione).
- (5) [[=Niente cache su disco]].
- (6) [[=Lingue]]: le lingue preferite inviate ai siti (intestazione Accept-Language).
- (7) [[=Larghezza]] e (8) [[=Altezza]] della finestra del browser forense, in pixel.

### 3.8 Componenti

![Scheda Componenti]({IMG}/11_componenti.png)

- (1) La scheda [[=Componenti]].
- (2) **Firefox ESR portable**: versione, cartella, data di scaricamento e impronta SHA-512 del motore del browser forense. Viene scaricato dal sito di Mozilla nella cartella `tools`, confrontato con l'impronta pubblicata da Mozilla ed estratto senza installare nulla. Resta fermo alla versione scaricata.
- (3) [[Scarica / aggiorna]] scarica o aggiorna il componente; [[Rimuovi]] lo toglie; (4) [[Apri cartella tools]] apre la cartella dei componenti.
- (5) **pktmon**: la cattura dei pacchetti inclusa in Windows 10 (2004 e successivi) e Windows 11. Nessun driver da installare.
- (6) **Wireshark** (facoltativo): serve per rileggere le catture pcapng. Viene scaricato, verificato con l'impronta SHA-256 pubblicata ed estratto in `tools` senza installarlo.
- (7) **Tor · Expert Bundle**: serve per l'uscita *Tor* se sul PC Tor non è già attivo. Viene scaricato da dist.torproject.org, verificato ed estratto in `tools/tor`.

![Scheda Componenti, parte bassa]({IMG}/11b_componenti_basso.png)

In fondo alla scheda: lo stato di Tor (1) con i suoi pulsanti (2) e il promemoria (3) **[[=Tutto in una cartella]]**: WebSnex non installa nulla nel sistema e la sua cartella si può copiare su un altro PC o su una chiavetta.

### 3.9 Salvare la configurazione

![Configurazione salvata]({IMG}/12_salvata.png)

Premi (1) [[Salva configurazione]]: la barra in basso (2) conferma il salvataggio.

## 4. Esempio completo: acquisizione di www.bbc.com

Il percorso completo: nuovo caso, sessione nel browser forense su https://www.bbc.com/, istantanea della pagina intera, chiusura e sigillo della sessione, controllo, chiusura e sigillo del caso, archiviazione.

### 4.1 Nuovo caso

![Pagina Casi, ancora vuota]({IMG}/13_casi_vuoto.png)

Apri la pagina [[☰  Casi]] dal menu a sinistra e premi (1) [[＋  Nuovo caso]]. Il filtro (2) mostra tutti i casi, solo quelli aperti, solo i sigillati o l'archivio; (3) indica la cartella dei casi in uso.

WebSnex passa alla pagina [[=Caso corrente]] con i campi vuoti.

![Dati del caso e dell'operatore]({IMG}/14_caso_compilato.png)

Riquadro **[[=Il caso]]**: questi dati identificano il caso, danno il nome alla sua cartella e sono ripetuti nel registro di audit a ogni sessione. Dopo la prima sessione non si modificano più. I campi con * sono obbligatori.

- (1) [[=Numero]] *: numero di procedimento o di fascicolo (nell'esempio DEMO-001/2026).
- (2) [[=Oggetto]] *: di che cosa si tratta.
- (3) [[=Disposto da]]: autorità giudiziaria o committente.
- (4) [[=Incarico]]: atto e data dell'incarico o della delega.
- (5) [[=Parti]]: soggetti interessati.
- (6) [[=Note]]: quesito, riferimenti.

Riquadro **[[=Chi opera]]**: chi siede davanti al browser. Ogni riga del registro porta il suo nome, insieme al nome del PC e all'utente di Windows.

- (7) [[=Operatore]] *: nome e cognome.
- (8) [[=Qualifica]], (9) [[=Matricola]], (10) [[=Ente / studio]], (11) [[=Recapito]].

Poi premi (12) [[＋  Crea il caso con questi dati]]. In alternativa puoi premere subito (13) [[▶  Avvia nuova sessione nel browser]]: il caso nasce con i dati indicati. (14) [[⎙  Report PDF del caso]] crea in qualsiasi momento il report PDF del caso con tutte le sue sessioni.

### 4.2 Il caso è creato

![Caso creato]({IMG}/15_caso_creato.png)

Il caso diventa il caso corrente: il suo numero compare nella casella (2) dell'intestazione e la barra in basso (3) conferma la cartella creata. Il pulsante (1) [[▶  Avvia nuova sessione nel browser]] pulsa: è il passo successivo.

### 4.3 Nuova sessione

![Finestra Nuova sessione]({IMG}/16_nuova_sessione.png)

Premendo [[▶  Avvia nuova sessione nel browser]] WebSnex chiede:

- (1) [[=Luogo]] *: dove si svolge la sessione (nell'esempio «Verona (demo)»).
- (2) [[=Presenti]]: altre persone che assistono (vuoto = nessuno).
- (3) [[=Indirizzo da aprire]] *: la pagina da cui parte il browser forense, qui `https://www.bbc.com/`. Sono accettati solo indirizzi http:// e https:// ben formati.

Tutto finisce nel registro di audit, nel manifest e nel report. Premi (4) [[▶  Apri il browser]] (oppure (5) [[=Annulla]]).

Se la firma del manifest è accesa, a questo punto WebSnex chiede la password del certificato. Se la copia dei pacchetti è accesa, Windows chiede la conferma dei diritti di amministratore per pktmon.

### 4.4 La finestra della sessione e il browser forense

Prima di aprire la pagina WebSnex controlla l'ora con NTP, registra l'IP pubblico di uscita e fa i rilievi sul sito (DNS, whois, traceroute). Poi si aprono due finestre: il browser forense e, accanto, la finestra di controllo della sessione.

![La finestra della sessione]({IMG}/17_sessione_avviata.png)

In alto il caso corrente, ben visibile, con luogo e operatore. Poi:

- (1) Lo stato della sessione: *in corso*, *chiusura…*, *sigillata*.
- (2) [[=Prove fissate]], (3) [[=Richieste HTTP]], (4) [[=Durata]]: i contatori della sessione.
- (5) [[=Indirizzo]] e (6) [[Apri]]: apre un altro indirizzo nel browser forense (anche con Invio). Si può navigare anche direttamente nel browser.
- (7) [[▣  Istantanea visibile]], (8) [[▤  Istantanea pagina intera]], (9) [[‹›  Sorgente della pagina]]: fissano la prova corrispondente della pagina aperta.
- (10) [[✎  Annotazione]] con il testo scritto in (11): un'annotazione dell'operatore nel registro di audit (anche con Invio).
- (12) [[▶  Acquisisci video della pagina]]: acquisisce il video presente nella pagina (file originale se possibile, altrimenti registrazione).
- (13) [[■  Chiudi e sigilla la sessione]] e (14) [[Apri cartella]] (la cartella della sessione).
- (15) [[=Registro di audit]]: le operazioni della sessione, man mano che avvengono. L'interruttore [[=Sempre in primo piano]] tiene la finestra sopra le altre.

![Il browser forense su www.bbc.com]({IMG}/18_browser_bbc.png)

Il browser forense è un normale Firefox, con un profilo isolato. All'apertura il sito mostra la richiesta di consenso ai cookie: l'operatore decide come rispondere, come farebbe un utente qualsiasi (nell'esempio la scelta è «I do not agree»). Ogni pagina caricata viene annotata con il suo sorgente e la sua impronta.

![La pagina pronta per l'acquisizione]({IMG}/18b_browser_bbc_pronto.png)

### 4.5 Istantanea della pagina intera

![Acquisizione della pagina intera in corso]({IMG}/19_pagina_intera_in_corso.png)

Premi (1) [[▤  Istantanea pagina intera]]. Compare l'avviso in rosso (2): la pagina scorre da sola fino in fondo e viene ricomposta in un'unica immagine. Non usare il browser fino al termine. Con le pagine a scorrimento infinito (social network) viene acquisito solo il contenuto già caricato: scorri prima la pagina fin dove serve.

![Istantanea fissata]({IMG}/20_pagina_intera_fatta.png)

A fine acquisizione il contatore (1) aumenta e il registro (2) riporta il file `screenshots/…_pagina.png` con la sua impronta SHA-256.

### 4.6 Chiudere e sigillare la sessione

Premi [[■  Chiudi e sigilla la sessione]]. WebSnex chiude il browser, scrive il manifest con l'impronta di ogni file della sessione, chiede la marca temporale (e la firma, se attiva), verifica tutto e annota la chiusura nel registro.

![Sessione sigillata]({IMG}/21_sessione_sigillata.png)

Lo stato (1) diventa *sigillata*. (2) [[⎙  Report PDF]] crea il report PDF del caso, (3) [[Apri cartella]] apre la cartella della sessione; il registro (4) mostra l'esito della marca temporale e del sigillo. Ora la finestra della sessione si può chiudere.

### 4.7 Controllare e consultare il caso

![Il caso nella pagina Casi]({IMG}/22_casi_aperto.png)

Nella pagina [[=Casi]] seleziona il caso nell'elenco (1): a destra (2) i suoi dettagli. I comandi:

- (3) [[＋  Nuovo caso]].
- (4) [[▶  Apri e continua il caso]]: il caso diventa il caso corrente per aggiungere altre sessioni.
- (5) [[◉  Consulta (sola lettura)]]: sessioni, prove e registri del caso, senza poterli modificare.
- (6) [[Apri cartella]]: la cartella del caso.
- (7) [[⛓  Controlla i registri del caso]]: ricalcola la catena del registro di audit, i manifest di ogni sessione e, se c'è, il sigillo.
- (8) [[Verifica il sigillo]]: per un caso sigillato, ricontrolla ogni file contro `seal.json`.
- (9) [[⏱  Marca temporale mancante]]: chiede la marca per le sessioni chiuse che non l'hanno avuta (TSA non raggiungibile alla chiusura).
- (10) [[▣  Archivia (zip + hash)…]] e (11) [[⇪  Esporta (zip + hash)…]]: per i casi sigillati (paragrafi 4.9 e 6).
- (12) [[✕  Elimina il caso…]]: elimina definitivamente un caso aperto; l'eliminazione resta annotata nel registro dei casi.
- (13) [[⛓  Chiudi e sigilla il caso…]].

![Registri controllati]({IMG}/23_registri_controllati.png)

Dopo (1) [[⛓  Controlla i registri del caso]] la barra (2) mostra l'esito: verde se tutto è integro. Un clic sulla barra apre i dettagli del controllo.

![Consultazione in sola lettura]({IMG}/24_consultazione.png)

[[◉  Consulta (sola lettura)]] apre il caso in una finestra a parte: (1) le sessioni, i dati del caso e il registro di audit; (2) il contenuto della voce scelta, con ora, tipo e file; (3) i dati del file scelto (percorso, dimensione, impronta annotata, evento del registro) e sotto l'anteprima, con l'esito della verifica dell'impronta. (4) [[Apri una copia con il programma predefinito]] apre una copia del file (l'originale non viene toccato); (5) [[⛓  Controlla il registro]] ricalcola la catena del registro di audit.

### 4.8 Chiudere e sigillare il caso

Quando le acquisizioni sono finite, seleziona il caso e premi [[⛓  Chiudi e sigilla il caso…]].

![Conferma del sigillo]({IMG}/25_conferma_sigillo.png)

La finestra di conferma spiega che cosa succede: WebSnex verifica il registro di audit e le impronte di tutte le sessioni, crea nella cartella `reports` i report PDF finali (uno del caso e uno per sessione), scrive `seal.json` con l'impronta di ogni file e annota il sigillo nel registro. Poi i file diventano di sola lettura e il caso non accetta più sessioni. Premi (1) [[=Sigilla il caso]] (oppure (2) [[=Annulla]]).

Con la marca temporale attiva (scheda [[=Tempo e firma]]), WebSnex chiede anche una marca RFC 3161 su `seal.json` (`seal.json.tsr`): la data del sigillo, e con essa report, registro di audit e impronta di ogni file, è certificata dalla TSA e si verifica anche senza rete. Se nessuna TSA risponde, il caso si sigilla comunque e il registro lo annota.

![Caso sigillato]({IMG}/26_caso_sigillato.png)

Il caso compare come *SIGILLATO* nell'elenco (1), con i dettagli (2). Ora sono attivi (3) [[Verifica il sigillo]] e (4) [[▣  Archivia (zip + hash)…]]; la riga di stato (5) riporta l'impronta di `seal.json` e la cartella dei report.

![Verifica del sigillo]({IMG}/27_verifica_sigillo.png)

[[Verifica il sigillo]] ricontrolla ogni file del caso contro `seal.json` e mostra l'esito.

### 4.9 Archiviare il caso

Seleziona il caso sigillato e premi [[▣  Archivia (zip + hash)…]].

![Conferma dell'archiviazione]({IMG}/28_conferma_archivio.png)

Il caso viene verificato (sigillo e impronte), compresso in uno zip, riletto file per file contro `seal.json` e spostato nell'archivio dei casi (`cases\_archivio`) con la sua impronta SHA-256 e una scheda con le informazioni di base. Premi (1) [[=Archivia]].

![Caso archiviato]({IMG}/29_archiviato.png)

La riga di stato (1) riporta lo zip creato e la sua impronta. Il caso sparisce dall'elenco dei casi aperti e sigillati.

![Il filtro Archivio]({IMG}/30_archivio.png)

Con il filtro (1) [[=Archivio]] l'elenco (2) mostra i casi archiviati e (3) i loro dettagli. Da qui: (4) [[◉  Consulta (sola lettura)]] apre una copia estratta dallo zip verificato, (5) [[Verifica lo zip]] ricontrolla l'archivio, (6) [[⇪  Esporta (zip + hash)…]] copia lo zip in una cartella a scelta (per esempio un supporto da consegnare) con la sua impronta e un'attestazione PDF.

L'acquisizione dimostrativa è completa.

## 5. Che cosa c'è nella cartella del caso

```
cases\
  DEMO-001-2026\                    il caso
    case.json                       dati del caso
    audit.jsonl                     registro di audit a catena di hash
    20261213-191521\                una sessione (data e ora di apertura)
      screenshots\                  istantanee (…_visibile.png, …_pagina.png)
      html\                         sorgenti delle pagine (DOM)
      network\                      registro HTTP, DNS, whois, traceroute (pcapng e HAR se attivi)
      downloads\                    file scaricati
      video\                        filmato della sessione, se attivo
      manifest.json                 impronte di tutti i file della sessione
      manifest.json.sha256
      manifest.json.tsr             marca temporale RFC 3161
      manifest.json.p7s             firma dell'operatore, se attiva
      tool-actions.jsonl            azioni di WebSnex nel browser (comandi, script, orari)
    reports\                        report PDF finali (caso e sessioni), con .sha256
    seal.json, .sha256, .tsr        sigillo del caso
  _archivio\DEMO-001-2026\          dopo l'archiviazione: zip, impronta e scheda
  _registro-casi.jsonl              registro di eliminazioni, archiviazioni, esportazioni
```

Ogni riga di `audit.jsonl` contiene ora UTC e locale, sessione, operatore, nome del PC, utente di Windows, una descrizione leggibile dell'operazione e l'impronta della riga precedente. I report PDF riportano dati del caso, operatore, configurazione usata, rilievi di rete, elenco delle prove con le impronte, registro di audit completo, esito di marca temporale e firma.

Lo schema riassume come le prove vengono protette, dall'acquisizione alla verifica di chi riceve il caso:

![Come WebSnex protegge le prove]({IMG}/31_schema_protezione.png)

## 6. Che cosa fa WebSnex sulla pagina

Una prova web regge se si può distinguere ciò che c'era sul sito da ciò che ha fatto lo strumento. WebSnex lo documenta in tre modi: questa sezione elenca tutto ciò che fa; ogni sessione contiene `tool-actions.jsonl`, con ogni comando inviato al browser (ora al millisecondo, scheda, azione, impronta SHA-256 e testo completo di ogni script eseguito nella pagina); nel HAR ogni richiesta dice da dove viene. Il file entra nel manifest della sessione, quindi è firmato e marcato con le altre prove, e il report della sessione lo riassume nel capitolo «Impronta dello strumento».

**Sulla pagina visitata**

| Azione | Quando | Effetto sulla pagina |
|---|---|---|
| Lettura di indirizzo, titolo e scheda in primo piano | a ogni prova e a ogni pagina caricata | nessuno: legge `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Sorgente della pagina | su richiesta e, se attivo, a ogni pagina caricata | nessuno: legge il DOM (`outerHTML`) |
| Istantanea dell'area visibile | su richiesta e, se attivo, a ogni pagina caricata | nessuno: l'immagine la produce il browser, senza script nella pagina |
| Istantanea della pagina intera | su richiesta | **temporaneo**, vedi sotto |
| Apertura di un indirizzo | indirizzo di partenza o indirizzo digitato nella finestra della sessione | navigazione, come un indirizzo digitato dall'utente |
| Acquisizione di un video | su richiesta | **temporaneo**, vedi sotto |

*Pagina intera.* La pagina scorre dall'alto fino in fondo al contenuto già caricato, una schermata alla volta, con 600 ms di attesa e fino a 2,5 s per le immagini visibili. Gli elementi «sticky» diventano statici e quelli «fixed» (barre, chat, banner) vengono nascosti dalla seconda schermata in poi, con stili in linea. Alla fine stili e posizione di scorrimento tornano come prima; il numero di elementi toccati è nel registro di audit e nel report. Lo scorrimento può far caricare al sito altri contenuti (immagini caricate quando diventano visibili, scorrimento infinito): sono richieste vere del sito, provocate dallo scorrimento, e nel HAR hanno `during_tool_action`.

*Video.* WebSnex disegna riquadri numerati sopra i video perché l'operatore scelga quale acquisire, poi li toglie; ricarica la pagina, riporta il video all'inizio, attiva l'audio e lo avvia. La registrazione (MediaRecorder) gira in un mondo JavaScript separato (sandbox), che gli script della pagina non vedono. Se il file originale è raggiungibile, lo scarica fuori dal browser, con lo stesso percorso di rete e i cookie della sessione.

WebSnex non clicca, non compila moduli e non accetta banner: lo fa l'operatore nel browser, come farebbe un utente.

**Che cosa può notare il sito.** Il browser forense è Firefox ESR con un profilo nuovo: nessuna cronologia, nessun cookie precedente, cache disattivata se scelto, lingue preferite e dimensioni della finestra prese dalla configurazione. Firefox guidato con WebDriver espone `navigator.webdriver = true`, come prevede lo standard W3C: un sito può quindi capire che il browser è automatizzato. WebSnex non lo nasconde, perché per nasconderlo dovrebbe alterare il browser.

**Nel HAR** ogni voce ha `_websnex.origin`:

- `page`: richiesta della pagina visitata;
- `websnex`: scheda di servizio di WebSnex per il controllo dell'IP pubblico (aperta in background e poi chiusa, non collegata alle pagine del HAR);
- `browser`: richiesta di Firefox non legata a una scheda.

Inoltre `initiated_by` indica le navigazioni chieste tramite WebSnex (indirizzo dell'operatore, ricaricamento per il video) e `during_tool_action` le richieste partite mentre un'azione di WebSnex modificava la pagina.

**Fuori dal browser** (non nel HAR; annotate in `tool-actions.jsonl` e nel registro di audit):

- NTP verso il server scelto, per il controllo dell'ora (anche all'avvio del programma);
- DNS, whois e traceroute del sito di partenza, se attivi (whois passa da Tor quando si usa Tor);
- controllo dell'uscita Tor con check.torproject.org;
- marca temporale RFC 3161: alla TSA va solo l'impronta del manifest o del sigillo, nessun contenuto;
- download del file video originale, quando si acquisisce un video.

I componenti (Firefox ESR, Tor, Wireshark) si scaricano solo quando l'operatore lo chiede dalla scheda [[=Componenti]].

## 7. Buone pratiche e problemi frequenti

- **Firefox ESR**: per acquisizioni ripetibili scarica Firefox ESR dalla scheda [[=Componenti]]: la versione resta fissa e viene annotata nel registro.
- **Ora del PC**: se la spia *[[=ORA]]* è gialla o rossa, correggi l'orologio di Windows prima di acquisire.
- **Banner e richieste di accesso**: rispondi nel browser forense come farebbe un utente; le scelte fatte restano nel registro HTTP e nei sorgenti.
- **Pagine a scorrimento infinito**: prima dell'istantanea della pagina intera scorri la pagina fin dove serve.
- **TSA non raggiungibile**: la sessione si chiude lo stesso; chiedi la marca più tardi con [[⏱  Marca temporale mancante]].
- **[[=Lingua]]**: si cambia solo con il browser forense chiuso.
- **Esportazione**: per consegnare un caso usa [[⇪  Esporta (zip + hash)…]]: lo zip esce con la sua impronta e un'attestazione PDF.
- **Verifica di un caso ricevuto**: chi riceve lo zip apre la scheda [[=Casi]], preme [[🛡  Verifica un caso ricevuto…]] e sceglie lo zip (tenendo accanto il suo `.sha256` e l'attestazione PDF). Senza rete WebSnex ricontrolla l'impronta dello zip e la confronta con l'attestazione, poi `seal.json`, la catena del registro di audit, l'impronta di ogni file, i manifest delle sessioni con firma e marca temporale RFC 3161, e collega i certificati alle radici fidate di Windows o della cartella `trust` accanto al programma (dove si può aggiungere, per esempio, la radice della TSA). L'esito è verde o rosso, con i dettagli; la revoca dei certificati (CRL/OCSP) non si controlla senza rete.
- **Portabilità**: copia l'intera cartella del programma; i casi seguono la cartella indicata in [[=Destinazione]].
