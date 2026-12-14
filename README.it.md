# WebSnex

[English](README.md) · **Italiano**

Acquisizione forense di pagine web con un browser Gecko (Firefox ESR) isolato.
Python + CustomTkinter, tema scuro, finestra senza barra.

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python gui.py

## Lingue

Interfaccia e report PDF in italiano, inglese, tedesco, francese, spagnolo, olandese, polacco, greco e albanese.
Alla prima apertura WebSnex chiede la lingua e mostra il disclaimer, da leggere fino in fondo e accettare prima
di usare il programma; la lingua si cambia poi nella scheda Generale. I testi sono in `websnex/i18n_strings.py`
(chiave = testo italiano), il disclaimer in `websnex/terms.py`.

## Come funziona

1. **Pannello di configurazione** (finestra principale): caso e operatore, cartella di destinazione,
   percorso di rete (diretto, proxy HTTP/SOCKS5, Tor), tipi di prova, impronte, ora e firma, browser, componenti.
2. **Avvia nuova sessione nel browser** (scheda Caso corrente): parte Firefox con un profilo isolato in una finestra a parte, guidato con
   WebDriver BiDi (integrato in Firefox, senza geckodriver). Accanto si apre la finestra della sessione:
   istantanee, sorgente della pagina, annotazioni.
3. **Chiudi e sigilla**: registro di rete chiuso, manifest con l'hash di ogni file, sigillo nel registro di audit.
4. **Scheda Casi** della finestra principale: elenco dei casi aperti e sigillati. Da qui si apre un nuovo caso,
   si riprende un caso aperto per aggiungere sessioni, si consulta un caso in sola lettura (sessioni, istantanee,
   sorgenti, video, registro di audit, report) e lo si chiude.
5. **Chiudi e sigilla il caso**: verifica della catena del registro e dei manifest di ogni sessione, report PDF
   finali in `reports/` (uno del caso con tutte le sessioni e uno per sessione), `seal.json` con l'impronta di
   ogni file del caso, riga "caso sigillato" nel registro di audit con l'impronta di `seal.json`, file di sola
   lettura. Un caso sigillato non accetta piu' sessioni ne' scritture nel registro; "Verifica il sigillo" rifa'
   tutti i conti.
6. **Elimina / archivia / esporta** (scheda Casi): un caso aperto si puo' eliminare (con conferma); un caso
   sigillato si archivia: verifica del sigillo, zip riletto file per file contro `seal.json`, impronta SHA-256
   dello zip e scheda `archivio.json` in `cases/_archivio/<caso>/`, poi il caso esce dall'elenco. Dal filtro
   "Archivio" un caso archiviato si consulta in sola lettura (estratto in `work/consultazione-archivio`) e si
   esporta (zip + .sha256). Eliminazioni, archiviazioni ed esportazioni sono annotate, a catena di hash, in
   `cases/_registro-casi.jsonl`.
7. **Elimina una sessione** (dalla consultazione del caso, «Elimina questa sessione…», solo casi aperti): la cartella della sessione viene cancellata, ma le
   righe gia' scritte in `audit.jsonl` restano; in coda si aggiunge l'evento `sessione_eliminata` con operatore,
   ora, motivo, impronta del manifest e l'elenco dei file eliminati con il loro SHA-256. La catena di hash resta
   integra; verifica, sigillo, report e consultazione mostrano la sessione come "eliminata".
8. **Controllo dei registri**: nella pagina Casi «Controlla i registri del caso» ricalcola la catena del registro
   di audit, i manifest di ogni sessione (con marca temporale e firma) e, se c'e', il sigillo; l'esito compare su
   fondo verde (tutto integro) o rosso (problemi), con i dettagli a un clic. Nella consultazione, sul registro di
   audit, «Controlla il registro» ricalcola la sola catena di hash.
9. **Menu di sinistra**: Casi, Caso corrente e Configurazione (le schede) sono pagine; «Manuale» apre il
   visualizzatore del manuale (`docs/manual/<lingua>/MANUAL.md`, in 9 lingue con screenshot annotati, indice e
   ricerca).

Nella scheda **Generale** si indicano il logo e le tre righe di intestazione dell'ente dell'operatore: vanno
sulla copertina dei report e, in piccolo, nella testata di ogni pagina (con il numero di pagina).

## Cartelle (programma portable: tutto sta qui dentro)

    config.json              configurazione (non va nel repository)
    tools/firefox/           Firefox ESR scaricato dalla scheda Componenti (verificato con SHA-512 di Mozilla)
    tools/wireshark/         Wireshark estratto dal pacchetto ufficiale (facoltativo: per rileggere le catture)
    work/                    temporanei: profili usa e getta, download
    cases/<caso>/            un caso
        audit.jsonl          registro di audit: ogni operazione, a catena di hash (riprende a ogni sessione)
        case.json            dati del caso, dell'operatore e dell'ambiente
        <AAAAMMGG-HHMMSS>/   una sessione: screenshots/, html/, downloads/, network/, manifest.json(.sha256,
                             .tsr marca temporale, .p7s firma)
        reports/             report del caso in PDF e HTML: intermedi ("Report PDF del caso") e finali (sigillo)
        seal.json(.sha256)   sigillo del caso: impronta di ogni file, ultima impronta del registro di audit
    branding/                logo dell'ente per i report
    work/consultazione/      copie dei file aperte dalla consultazione con un altro programma

## Codice

    websnex/acquisition.py   la sessione di acquisizione
    websnex/bidi.py          client WebDriver BiDi
    websnex/custody.py       registro di audit a catena di hash, hash dei file, verifica
    websnex/cases.py         elenco dei casi, nuovo caso, contenuto delle sessioni, sigillo del caso e sua verifica
    websnex/firefox.py       ricerca di Firefox, profilo isolato, avvio
    websnex/netcheck.py      DNS, whois, traceroute del sito
    websnex/report.py        report del caso; il PDF lo stampa il Firefox portable senza finestra
    websnex/relay.py         relay locale: il browser esce solo da qui, da porte riservate (DNS compreso)
    websnex/capture.py       copia dei pacchetti del solo browser: pktmon di Windows sulla scheda di uscita,
                             ripulito sulle connessioni del relay (richiede la conferma dell'amministratore)
    websnex/tools.py         componenti di terze parti in tools/
    websnex/pki.py           marca temporale RFC 3161 e firma CMS del manifest, con le loro verifiche
    websnex/har.py           archivio HAR 1.2 della sessione, costruito dal registro HTTP e dai contenuti
    websnex/screenrec.py     filmato della sessione: finestra del browser, Motion-JPEG in AVI scritto in Python
    websnex/gui/             interfaccia (app.py pannello, session.py finestra della sessione,
                             cases.py gestore dei casi e consultazione in sola lettura)
    dev/make_logo.py         rigenera logo e icona (carattere Panchang)
    dev/manual/              testi, screenshot e annotazioni del manuale
    dev/build.py             eseguibile Windows x64 in un solo file e zip con impronta SHA-256

## Marca temporale e firma del manifest (scheda "Tempo e firma")

Alla chiusura di ogni sessione, dopo `manifest.json`:

- **Marca temporale RFC 3161**: l'impronta SHA-256 del manifest va al servizio TSA indicato (predefinito
  `https://freetsa.org/tsr`); la risposta è salvata in `manifest.json.tsr`, verificata subito (impronta, nonce,
  firma della TSA, uso "timeStamping" del certificato) e annotata nel registro di audit (`marca_temporale`).
  La richiesta parte dal PC, non dal proxy del browser, e contiene solo l'impronta.
- **Firma CMS/PKCS#7 staccata**: `manifest.json.p7s`, con il certificato `.p12`/`.pfx` dell'operatore. La password
  si chiede all'apertura della sessione (il certificato viene controllato subito) e non viene salvata; la chiave
  resta in memoria solo fino alla firma. Firma verificata e annotata nel registro (`firma_manifest`).

Entrambe compaiono nei report (riepilogo, sezione della sessione con verifica alla data del report) e vengono
ricontrollate alla chiusura del caso e da "Verifica il sigillo". Si verificano anche senza WebSnex:

    openssl ts -verify -data manifest.json -in manifest.json.tsr -CAfile radice-tsa.pem
    openssl cms -verify -binary -inform DER -in manifest.json.p7s -content manifest.json -CAfile radice.pem -purpose any

Librerie: `cryptography` (Apache-2.0 / BSD-3-Clause) e `asn1crypto` (MIT).

## Che cosa fa WebSnex sulla pagina (impronta dello strumento)

Ogni sessione scrive `tool-actions.jsonl`: ogni comando WebDriver BiDi inviato al browser forense, con l'ora al
millisecondo, la scheda, l'azione di WebSnex che l'ha chiesto e, per gli script eseguiti nella pagina, l'impronta
SHA-256 e il testo completo. Il file entra nel manifest della sessione (firmato e marcato) ed è riassunto nel report
della sessione («Impronta dello strumento»).

- **Sola lettura** (la pagina non cambia): indirizzo e titolo, scheda in primo piano (`document.visibilityState`,
  `document.hasFocus()`), sorgente (`outerHTML`). Le istantanee dell'area visibile le rende il browser, senza script
  nella pagina.
- **Modifiche temporanee, poi ripristinate**: l'istantanea della pagina intera fa scorrere la pagina una schermata
  alla volta, rende statici gli elementi `sticky` e nasconde i `fixed` dopo la prima schermata (stili in linea),
  poi ripristina stili e posizione; i conteggi vanno nel registro di audit. L'acquisizione video disegna i riquadri
  di scelta (poi li toglie), ricarica la pagina, riporta il video all'inizio, attiva l'audio, lo avvia e lo registra
  in un sandbox JavaScript separato.
- **Navigazione**: solo l'indirizzo di partenza e quelli digitati dall'operatore. WebSnex non clicca, non compila
  moduli e non accetta banner.
- **Rilevabile**: Firefox guidato con WebDriver espone `navigator.webdriver = true` (standard W3C); il profilo è
  nuovo, con le lingue e la finestra della configurazione. WebSnex non lo nasconde.
- **HAR**: ogni voce ha `_websnex.origin` (`page`, `websnex` per la scheda di servizio dell'IP pubblico, `browser`
  per le richieste di Firefox senza scheda), più `initiated_by` per le navigazioni chieste tramite WebSnex e
  `during_tool_action` per le richieste partite mentre un'azione di WebSnex modificava la pagina (per esempio le
  immagini caricate dallo scorrimento della pagina intera).
- **Fuori dal browser** (non nel HAR, annotate nel registro): NTP, DNS/whois/traceroute del sito di partenza,
  controllo dell'uscita Tor, marche temporali RFC 3161 (solo l'impronta), download del file video originale.

Dettagli nella sezione 6 del manuale.

## Licenza

Copyright (C) 2026 Andrea Cumini - [www.osintinfo.net](https://www.osintinfo.net)

WebSnex è software libero distribuito con la [GNU General Public License versione 3](LICENSE), con i termini
aggiuntivi di attribuzione previsti dalla sezione 7 e descritti in [NOTICE](NOTICE): ogni copia e ogni
versione modificata deve conservare l'attribuzione all'autore, nei file e nell'interfaccia, e le versioni
modificate devono dichiarare di derivare da WebSnex con il link a questo repository.

## Archivio HAR e filmato della sessione (scheda "Prove")

- **Archivio HAR 1.2** (`network/session.har`): costruito alla chiusura da `network/http-log.jsonl` (eventi
  WebDriver BiDi: richieste, risposte, intestazioni, cookie, orari) e da `network/http-bodies.jsonl`, i contenuti
  delle risposte che Firefox conserva durante la sessione (`network.addDataCollector`, fino a 10 MB ciascuno,
  audio e video esclusi). Le due fonti e il HAR hanno ognuno la sua impronta nel registro (`registro_contenuti`,
  `har`) e finiscono nel manifest. Il HAR si apre negli strumenti per sviluppatori di Firefox o Chrome.
- **Filmato della sessione** (`video/filmato-sessione-01.avi`, ...): la finestra del browser forense ripresa per
  tutta la sessione ai fotogrammi/s indicati (1-30). Windows rende solo quella finestra (PrintWindow), anche se
  coperta; se la scheda video restituisce immagini nere si passa alla copia dello schermo e il registro lo
  annota. Codifica Motion-JPEG con Pillow in un AVI scritto da WebSnex: niente ffmpeg né codificatori GPL o
  brevettati. I fotogrammi uguali al precedente non occupano spazio. Una striscia sotto l'immagine riporta caso,
  sessione, ora e titolo della finestra; `video/filmato-sessione-fotogrammi.csv` dà l'ora UTC di ogni immagine
  nuova. Ogni file ha la sua impronta (`filmato_sessione`, `filmato_fotogrammi`); il report mostra sei fotogrammi
  campione. Si apre con VLC, MPC-HC o il Lettore multimediale di Windows.
