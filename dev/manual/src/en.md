# WebSnex Manual

WebSnex captures web pages as evidence. It opens an isolated forensic browser (Firefox ESR driven through WebDriver BiDi), captures the evidence the operator chooses (screenshots, page sources, network log, downloaded files), records every operation in a hash-chained audit log and closes every session with a manifest of hashes, a trusted timestamp and, if you want, the operator's signature. Cases are closed with a seal and final PDF reports, and archived in a verified zip.

This manual describes every screen and every setting, then follows a complete capture of https://www.bbc.com/ step by step.

> The pictures show a **demo case** (DEMO-001/2026, "Demo Operator", folder `C:\WebSnex-Demo`): the data are made up and are only an example. The red numbers in the pictures match the numbers in brackets in the text, for example (3).

## Contents

1. [First start: language and disclaimer](#1-first-start-language-and-disclaimer)
2. [The main window](#2-the-main-window)
3. [The configuration](#3-the-configuration)
4. [Complete example: capturing www.bbc.com](#4-complete-example-capturing-wwwbbccom)
5. [What is in the case folder](#5-what-is-in-the-case-folder)
6. [What WebSnex does on the target page](#6-what-websnex-does-on-the-target-page)
7. [Good practice and common problems](#7-good-practice-and-common-problems)

## 1. First start: language and disclaimer

WebSnex is portable: it is not installed. Start `WebSnex.exe` (or, from source, `python gui.py`) from its folder, even from a USB stick. Settings, downloaded components, temporary files and cases stay in the program folder.

On the first start WebSnex asks for the language. The choice applies to the interface and to the PDF reports, and can be changed at any time in the [[=Generale]] tab of the configuration.

![Choosing the language on the first start]({IMG}/01_lingua.png)

Then the disclaimer appears in the chosen language. Read it to the end: with [[terms:1]] (1) the program starts and the accepted version is recorded in `config.json`; with [[terms:2]] (2) the program closes. If the disclaimer text changes in a future version, you are asked again. The text can be read again with the [[Disclaimer]] button in the [[=Generale]] tab.

![Disclaimer]({IMG}/02_disclaimer.png)

## 2. The main window

![The main window]({IMG}/03_principale.png)

The main window has three parts: the command column on the left, the work area in the middle and a status bar at the bottom.

**[[=Lavoro]]** (top left):

- (1) [[☰  Casi]]: the list of cases, with the commands to open, view, check, seal, archive and export them.
- (2) [[▸  Caso corrente]]: the details of the case you are working on, and the start of a new session in the forensic browser.
- (3) [[⚙  Configurazione]]: the settings tabs (chapter 3).

**[[=Strumenti]]**:

- (4) [[Salva configurazione]]: writes the settings to `config.json`. Settings are also saved when every session starts and when the program closes.
- (5) [[Apri cartella dei casi]]: opens the cases folder in File Explorer.
- (6) [[📖  Manuale]]: opens this manual in a window, with the chapter index and search (Ctrl+F).

**[[=Verifiche]]**:

- (7) [[◷  Confronta l'ora con NTP]]: compares the PC clock with the NTP server set in the [[=Tempo e firma]] tab and shows the offset.
- (8) [[Aggiorna lo stato dei componenti]]: looks again for Firefox and the other components (useful after a download).

**[[=Stato]]** (9): five lights tell you whether everything is ready. *GECKO* is the Firefox version found, *[[=CANALE]]* its release channel (ESR is recommended for repeatable captures), *[[=RETE]]* the forensic browser's network exit, *[[=ORA]]* the clock offset from NTP, *[[=DISCO]]* whether the cases folder is writable. Green = fine, yellow = check it, red = fix it.

In the header, box (10) shows the number of the current case and, on the right, (11) the state of the forensic browser (stopped, starting, capture in progress, closing). The bottom bar (12) shows the result of the last operation; on the right are the operating system and the author's details.

The configuration tabs and the current case also show five summary boxes: case, operator, engine (Firefox version), network exit and clock. Whatever is still missing is shown in yellow.

## 3. The configuration

Press (3) [[⚙  Configurazione]] and choose a tab. Every tab is described below with all its items. The example in this manual uses: the organisation's logo and header, manifest signature **off** (no certificate loaded), HAR archive and video **off**, everything else at the default settings.

### 3.1 General

![General tab]({IMG}/04_generale.png)

**[[=Intestazione dei report]]** box: the logo and three lines of the operator's company, agency or unit. They appear large on the cover of the PDF reports and small in the header of every page.

- (1) The [[=Generale]] tab.
- (2) [[=Logo]]: the path of the logo. Choose it with (3) [[Sfoglia…]] (PNG or JPG; a transparent background is recommended). The file is copied into the program's `branding` folder and its hash is recorded in the report. In the example it is the OSInt Info logo.
- (4) The preview of the chosen logo.
- (5) [[=Riga 1]], (6) [[=Riga 2]], (7) [[=Riga 3]]: the header lines, for example organisation, unit and office. In the example line 1 is "OSInt Info" and the others are empty.
- (8) [[Rimuovi il logo]]: removes the logo from the reports.

**[[=I casi]]** box: a reminder of how cases work (they stay open until you close and seal them from the [[=Casi]] page).

**[[=Lingua]]** box:

- (9) The language of the interface and of the PDF reports. The change applies at once (the window is rebuilt in the new language); reports already created stay in their language. The language cannot be changed during a capture session.
- (10) [[Disclaimer]]: shows again the disclaimer accepted on the first start.

### 3.2 Destination

![Destination tab]({IMG}/05_destinazione.png)

- (1) The [[=Destinazione]] tab.
- (2) [[=Cartella]]: where cases are created. Every case has its own folder with the audit log (`audit.jsonl`); inside, every session has a folder named with date and time, never reused. Empty = the `cases` folder next to the program.
- (3) [[Sfoglia…]]: chooses another folder (for example an external disk reserved for evidence).

### 3.3 Network path

![Network path tab]({IMG}/06_rete.png)

**[[=Da dove esci]]** box: how the forensic browser reaches the network. The proxy applies only to the forensic browser, not to the rest of the PC.

- (1) The [[=Percorso di rete]] tab.
- (2) **[[=Uscita]]**: [[=nessuno]] (direct), *HTTP*, *SOCKS5* or *Tor*. With *Tor* WebSnex uses the Tor service already running on the PC (SOCKS5 on 127.0.0.1:9050 unless you set otherwise) or starts the Tor downloaded in the [[=Componenti]] tab and stops it at the end of the session.
- (3) [[=Host]] and (4) [[=Porta]] of the proxy (they can stay empty for Tor).
- (5) [[=SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)]]: with a SOCKS5 proxy the site names are resolved by the proxy too, so DNS queries do not leave the PC.
- (6) [[=VPN in uso]]: free text (for example provider and city) recorded in the audit log. WebSnex does not manage the VPN: it records it.
- (7) **DNS**: the DNS server. *system* uses the PC's one (usually the router); *Google*, *Cloudflare*, *Quad9* are public servers; *custom* uses the addresses entered in (8). The public server applies to the site's DNS survey and to the packet copy; without packet copy the browser uses the same provider's DNS-over-HTTPS. With a proxy that resolves names, the proxy decides. The server used goes into the audit log. In the example: *Google*.
- (8) [[=DNS personalizzato]]: one or two IP addresses, with the *custom* choice.

**[[=Fotografia della rete]]** box: before browsing, WebSnex records in the case folder what the network looked like at that moment.

- (9) [[=IP pubblico di uscita]]: the IP with which the browser goes out to the Internet, as seen by the browser itself (so behind the same proxy or VPN).
- (10) [[=Servizio IP]]: the service that returns the public IP (default `https://api.ipify.org`).
- (11) [[=Indirizzi IP del sito (DNS)]], (12) [[=Intestatario del dominio (whois)]], (13) [[=Strada fino al sito (traceroute)]]: the surveys of the starting site, saved in the session's `network` folder with their hashes. DNS and traceroute start from the PC: with a proxy active they are skipped so as not to reveal the real IP.

**[[=Traffico grezzo]]** box:

- (14) [[=Copia dei pacchetti del browser forense in formato pcapng]]: in addition to the HTTP log, a copy of the packets of the forensic browser only (other programs' traffic never enters the file). The capture is made by pktmon, included in Windows, and needs administrator rights: when the session starts Windows asks for confirmation. Off in the example.
- (15) [[=Salva anche le chiavi TLS della sessione]]: with the packet copy, the keys to read the encrypted traffic in clear with Wireshark.

Below, a line says whether packet capture is available on this PC.

### 3.4 Evidence

![Evidence tab]({IMG}/07_prove.png)

**[[=Che cosa si può fissare]]** box: the buttons available in the session window. Every file is sealed with its hash the moment it is created.

- (1) The [[=Prove]] tab.
- (2) [[=Istantanea dell'area visibile (PNG)]]: the part of the page visible in the browser window.
- (3) [[=Istantanea della pagina intera (PNG)]]: the whole page, from top to bottom.
- (4) [[=Sorgente della pagina così com'è nel browser (DOM)]]: the HTML code of the page as built by the browser.
- (5) [[=Un'istantanea da sola a ogni pagina caricata]]: an automatic screenshot of every new page.

**[[=Registrazione continua]]** box: what is recorded by itself for the whole session.

- (6) [[=Sorgente e impronta di ogni pagina caricata]].
- (7) [[=File scaricati nella cartella della sessione, con impronta]].
- (8) [[=Registro HTTP: ogni richiesta e risposta, con intestazioni e orari]] (`network/http-log.jsonl`).
- (9) [[=Archivio HAR 1.2, con i contenuti delle risposte]]: created at closing from the HTTP log. **Off** in the example.
- (10) [[=Filmato della sessione (finestra del browser)]]: records only the forensic browser window, even when covered by other windows. **Off** in the example.
- (11) [[=Fotogrammi/s]]: frames per second of the video (1 to 30, 10-15 recommended).

### 3.5 Seals

![Seals tab]({IMG}/08_sigilli.png)

- (1) The [[=Sigilli]] tab.
- (2) SHA-256 is always computed on every piece of evidence.
- (3) [[=Aggiungi SHA-1]] and (4) [[=Aggiungi MD5]]: additional hashes for laboratories that still ask for them (on their own they are no longer enough).
- (5) [[=Registro di audit a catena di hash]]: every line of the log carries the hash of the previous one; removing or changing a line breaks the chain.
- (6) [[=Manifest con le impronte alla chiusura (manifest.json + .sha256)]]: when the session closes, the list of all its files with their hashes. Timestamp and signature are applied to this file.

### 3.6 Time and signature

![Time and signature tab]({IMG}/09_tempo_firma.png)

**[[=Ora certa]]** box:

- (1) The [[=Tempo e firma]] tab.
- (2) [[=Confronta l'ora del PC con NTP]]: when every capture opens, the PC clock is compared with an NTP server and the offset goes into the log. Times are always written in UTC and in local time.
- (3) [[=Server NTP]] (default `pool.ntp.org`) and (4) the result of the last comparison.

**[[=Marca temporale e firma]]** box:

- (5) [[=Marca temporale RFC 3161 sul manifest]]: a TSA (time-stamping authority) certifies that the manifest existed at that time. The file `manifest.json.tsr` is created and verified at once. Only the hash of the manifest is sent to the TSA, from the PC and not through the browser's proxy.
- (6) [[=Servizio TSA]]: the address of the main TSA (default `https://freetsa.org/tsr`).
- (7) [[=TSA di riserva]]: other TSAs, separated by spaces, tried in order if the main one does not answer. If none answers, the timestamp can be requested later from the [[=Casi]] page ([[⏱  Marca temporale mancante]]) and is retried when the case is closed.
- (8) [[=Firma del manifest (CMS / PKCS#7 staccata)]]: signs the manifest with the operator's certificate (`manifest.json.p7s`). **Off** in the example: no certificate loaded.
- (9) [[=Certificato]]: the operator's .p12 / .pfx file. The password is asked at every session and is never saved.
- (10) [[Prova la TSA]]: requests a test timestamp from every TSA listed and shows which ones answer.
- (11) [[Prova il certificato…]]: opens the certificate with its password and shows holder, issuer and expiry.
- (12) The result of the tests. In the example every TSA answered (✔).

If the signature is on but the certificate cannot be opened when the session starts, WebSnex offers to go on **without signature**: the choice is recorded in the log and the reports mark the session as "not signed by the operator's choice".

### 3.7 Browser

![Browser tab]({IMG}/10_browser.png)

**[[=Motore Gecko]]** box:

- (1) The [[=Browser]] tab.
- (2) **firefox.exe**: the Firefox to use. Empty = the portable Firefox ESR downloaded in the [[=Componenti]] tab; if missing, the one installed on the PC.
- (3) Version, build and origin of the Firefox found (green = ESR).

**[[=Profilo isolato]]** box: the forensic browser never touches your own Firefox. It starts with an empty profile, without history, cookies, extensions, telemetry or updates.

- (4) [[=Profilo]]: [[=usa e getta]] (deleted at closing) or [[=conserva nel caso]] (if the session's cookies and cache are needed).
- (5) [[=Niente cache su disco]].
- (6) [[=Lingue]]: the preferred languages sent to the sites (Accept-Language header).
- (7) [[=Larghezza]] and (8) [[=Altezza]] of the forensic browser window, in pixels.

### 3.8 Components

![Components tab]({IMG}/11_componenti.png)

- (1) The [[=Componenti]] tab.
- (2) **Portable Firefox ESR**: version, folder, download date and SHA-512 hash of the forensic browser engine. It is downloaded from Mozilla into the `tools` folder, checked against the hash published by Mozilla and extracted without installing anything. It stays at the downloaded version.
- (3) [[Scarica / aggiorna]] downloads or updates the component; [[Rimuovi]] removes it; (4) [[Apri cartella tools]] opens the components folder.
- (5) **pktmon**: the packet capture included in Windows 10 (2004 and later) and Windows 11. No driver to install.
- (6) **Wireshark** (optional): used to read the pcapng captures. It is downloaded, checked against the published SHA-256 hash and extracted into `tools` without installing it.
- (7) **Tor · Expert Bundle**: needed for the *Tor* exit if Tor is not already running on the PC. It is downloaded from dist.torproject.org, checked and extracted into `tools/tor`.

![Components tab, lower part]({IMG}/11b_componenti_basso.png)

At the bottom of the tab: the Tor status (1) with its buttons (2) and the reminder (3) **[[=Tutto in una cartella]]**: WebSnex installs nothing in the system and its folder can be copied to another PC or to a USB stick.

### 3.9 Saving the configuration

![Configuration saved]({IMG}/12_salvata.png)

Press (1) [[Salva configurazione]]: the bottom bar (2) confirms the save.

## 4. Complete example: capturing www.bbc.com

The whole path: new case, session in the forensic browser on https://www.bbc.com/, full-page screenshot, closing and sealing the session, checking, closing and sealing the case, archiving.

### 4.1 New case

![Cases page, still empty]({IMG}/13_casi_vuoto.png)

Open the [[☰  Casi]] page from the menu on the left and press (1) [[＋  Nuovo caso]]. Filter (2) shows all cases, only the open ones, only the sealed ones or the archive; (3) shows the cases folder in use.

WebSnex switches to the [[=Caso corrente]] page with empty fields.

![Case and operator details]({IMG}/14_caso_compilato.png)

**[[=Il caso]]** box: these details identify the case, name its folder and are repeated in the audit log at every session. After the first session they can no longer be changed. Fields marked * are required.

- (1) [[=Numero]] *: case or file number (in the example DEMO-001/2026).
- (2) [[=Oggetto]] *: what it is about.
- (3) [[=Disposto da]]: judicial authority or client.
- (4) [[=Incarico]]: deed and date of the assignment or delegation.
- (5) [[=Parti]]: parties involved.
- (6) [[=Note]]: question, references.

**[[=Chi opera]]** box: the person sitting at the browser. Every line of the log carries their name, together with the PC name and the Windows user.

- (7) [[=Operatore]] *: first and last name.
- (8) [[=Qualifica]], (9) [[=Matricola]], (10) [[=Ente / studio]], (11) [[=Recapito]].

Then press (12) [[＋  Crea il caso con questi dati]]. Alternatively you can press (13) [[▶  Avvia nuova sessione nel browser]] straight away: the case is created with the details entered. (14) [[⎙  Report PDF del caso]] creates the case PDF report, with all its sessions, at any time.

### 4.2 The case is created

![Case created]({IMG}/15_caso_creato.png)

The case becomes the current case: its number appears in the header box (2) and the bottom bar (3) confirms the folder created. Button (1) [[▶  Avvia nuova sessione nel browser]] pulses: it is the next step.

### 4.3 New session

![New session window]({IMG}/16_nuova_sessione.png)

When you press [[▶  Avvia nuova sessione nel browser]] WebSnex asks for:

- (1) [[=Luogo]] *: where the session takes place (in the example "Verona (demo)").
- (2) [[=Presenti]]: other people attending (empty = nobody).
- (3) [[=Indirizzo da aprire]] *: the page the forensic browser starts from, here `https://www.bbc.com/`. Only well-formed http:// and https:// addresses are accepted.

Everything goes into the audit log, the manifest and the report. Press (4) [[▶  Apri il browser]] (or (5) [[=Annulla]]).

If the manifest signature is on, WebSnex now asks for the certificate password. If packet copy is on, Windows asks to confirm administrator rights for pktmon.

### 4.4 The session window and the forensic browser

Before opening the page WebSnex checks the time with NTP, records the public exit IP and surveys the site (DNS, whois, traceroute). Then two windows open: the forensic browser and, beside it, the session control window.

![The session window]({IMG}/17_sessione_avviata.png)

At the top, the current case, clearly visible, with place and operator. Then:

- (1) The session state: *in progress*, *closing…*, *sealed*.
- (2) [[=Prove fissate]], (3) [[=Richieste HTTP]], (4) [[=Durata]]: the session counters.
- (5) [[=Indirizzo]] and (6) [[Apri]]: open another address in the forensic browser (Enter works too). You can also browse directly in the browser.
- (7) [[▣  Istantanea visibile]], (8) [[▤  Istantanea pagina intera]], (9) [[‹›  Sorgente della pagina]]: capture the corresponding evidence of the open page.
- (10) [[✎  Annotazione]] with the text written in (11): an operator note in the audit log (Enter works too).
- (12) [[▶  Acquisisci video della pagina]]: captures the video in the page (original file when possible, otherwise a recording).
- (13) [[■  Chiudi e sigilla la sessione]] and (14) [[Apri cartella]] (the session folder).
- (15) [[=Registro di audit]]: the session's operations as they happen. The [[=Sempre in primo piano]] switch keeps the window above the others.

![The forensic browser on www.bbc.com]({IMG}/18_browser_bbc.png)

The forensic browser is a normal Firefox with an isolated profile. On opening, the site shows the cookie consent request: the operator decides how to answer, as any user would (in the example the choice is "I do not agree"). Every page loaded is recorded with its source and hash.

![The page ready for capture]({IMG}/18b_browser_bbc_pronto.png)

### 4.5 Full-page screenshot

![Full-page capture in progress]({IMG}/19_pagina_intera_in_corso.png)

Press (1) [[▤  Istantanea pagina intera]]. The red warning (2) appears: the page scrolls by itself to the bottom and is put together into a single image. Do not use the browser until it is finished. With infinitely scrolling pages (social networks) only the content already loaded is captured: first scroll the page as far as needed.

![Screenshot captured]({IMG}/20_pagina_intera_fatta.png)

When the capture ends the counter (1) goes up and the log (2) shows the file `screenshots/…_pagina.png` with its SHA-256 hash.

### 4.6 Closing and sealing the session

Press [[■  Chiudi e sigilla la sessione]]. WebSnex closes the browser, writes the manifest with the hash of every file of the session, requests the timestamp (and the signature, if on), verifies everything and records the closing in the log.

![Session sealed]({IMG}/21_sessione_sigillata.png)

The state (1) becomes *sealed*. (2) [[⎙  Report PDF]] creates the case PDF report, (3) [[Apri cartella]] opens the session folder; the log (4) shows the result of the timestamp and of the seal. The session window can now be closed.

### 4.7 Checking and viewing the case

![The case in the Cases page]({IMG}/22_casi_aperto.png)

In the [[=Casi]] page select the case in the list (1): on the right (2) its details. The commands:

- (3) [[＋  Nuovo caso]].
- (4) [[▶  Apri e continua il caso]]: the case becomes the current case, to add more sessions.
- (5) [[◉  Consulta (sola lettura)]]: sessions, evidence and logs of the case, without being able to change them.
- (6) [[Apri cartella]]: the case folder.
- (7) [[⛓  Controlla i registri del caso]]: recomputes the audit log chain, the manifest of every session and, if present, the seal.
- (8) [[Verifica il sigillo]]: for a sealed case, checks every file again against `seal.json`.
- (9) [[⏱  Marca temporale mancante]]: requests the timestamp for closed sessions that did not get one (TSA unreachable at closing).
- (10) [[▣  Archivia (zip + hash)…]] and (11) [[⇪  Esporta (zip + hash)…]]: for sealed cases (sections 4.9 and 6).
- (12) [[✕  Elimina il caso…]]: permanently deletes an open case; the deletion stays recorded in the case register.
- (13) [[⛓  Chiudi e sigilla il caso…]].

![Logs checked]({IMG}/23_registri_controllati.png)

After (1) [[⛓  Controlla i registri del caso]] the bar (2) shows the result: green if everything is intact. A click on the bar opens the details of the check.

![Read-only view]({IMG}/24_consultazione.png)

[[◉  Consulta (sola lettura)]] opens the case in a separate window: (1) the sessions, the case details and the audit log; (2) the content of the chosen item, with time, type and file; (3) the details of the chosen file (path, size, recorded hash, log event) and below it the preview, with the result of the hash check. (4) [[Apri una copia con il programma predefinito]] opens a copy of the file (the original is never touched); (5) [[⛓  Controlla il registro]] recomputes the audit log chain.

### 4.8 Closing and sealing the case

When the captures are finished, select the case and press [[⛓  Chiudi e sigilla il caso…]].

![Seal confirmation]({IMG}/25_conferma_sigillo.png)

The confirmation window explains what happens: WebSnex verifies the audit log and the hashes of all sessions, creates the final PDF reports in the `reports` folder (one for the case and one per session), writes `seal.json` with the hash of every file and records the seal in the log. Then the files become read-only and the case no longer accepts sessions. Press (1) [[=Sigilla il caso]] (or (2) [[=Annulla]] to cancel).

With the timestamp turned on ([[=Tempo e firma]] tab), WebSnex also requests an RFC 3161 timestamp on `seal.json` (`seal.json.tsr`): the seal date, and with it the reports, the audit log and the hash of every file, is certified by the TSA and can be verified without network. If no TSA answers, the case is sealed anyway and the log records it.

![Case sealed]({IMG}/26_caso_sigillato.png)

The case appears as *SEALED* in the list (1), with its details (2). Now (3) [[Verifica il sigillo]] and (4) [[▣  Archivia (zip + hash)…]] are active; the status line (5) shows the hash of `seal.json` and the reports folder.

![Seal verification]({IMG}/27_verifica_sigillo.png)

[[Verifica il sigillo]] checks every file of the case against `seal.json` again and shows the result.

### 4.9 Archiving the case

Select the sealed case and press [[▣  Archivia (zip + hash)…]].

![Archive confirmation]({IMG}/28_conferma_archivio.png)

The case is verified (seal and hashes), compressed into a zip, read back file by file against `seal.json` and moved into the case archive (`cases\_archivio`) with its SHA-256 hash and a card with the basic information. Press (1) [[=Archivia]].

![Case archived]({IMG}/29_archiviato.png)

The status line (1) shows the zip created and its hash. The case disappears from the list of open and sealed cases.

![The Archive filter]({IMG}/30_archivio.png)

With filter (1) [[=Archivio]] the list (2) shows the archived cases and (3) their details. From here: (4) [[◉  Consulta (sola lettura)]] opens a copy extracted from the verified zip, (5) [[Verifica lo zip]] checks the archive again, (6) [[⇪  Esporta (zip + hash)…]] copies the zip to a folder of your choice (for example a medium to hand over) with its hash and a PDF attestation.

The demo capture is complete.

## 5. What is in the case folder

```
cases\
  DEMO-001-2026\                    the case
    case.json                       case details
    audit.jsonl                     hash-chained audit log
    20261213-191521\                a session (opening date and time)
      screenshots\                  screenshots (…_visibile.png, …_pagina.png)
      html\                         page sources (DOM)
      network\                      HTTP log, DNS, whois, traceroute (pcapng and HAR when on)
      downloads\                    downloaded files
      video\                        session video, when on
      manifest.json                 hashes of all session files
      manifest.json.sha256
      manifest.json.tsr             RFC 3161 timestamp
      manifest.json.p7s             operator signature, when on
      tool-actions.jsonl            WebSnex actions in the browser (commands, scripts, times)
    reports\                        final PDF reports (case and sessions), with .sha256
    seal.json, .sha256, .tsr        case seal
  _archivio\DEMO-001-2026\          after archiving: zip, hash and card
  _registro-casi.jsonl              register of deletions, archivings, exports
```

Every line of `audit.jsonl` holds UTC and local time, session, operator, PC name, Windows user, a readable description of the operation and the hash of the previous line. The PDF reports contain the case details, operator, configuration used, network surveys, the list of evidence with hashes, the full audit log and the result of timestamp and signature.

The diagram sums up how the evidence is protected, from acquisition to verification by whoever receives the case:

![How WebSnex protects the evidence]({IMG}/31_schema_protezione.png)

## 6. What WebSnex does on the target page

Web evidence holds up when what was on the site can be told apart from what the tool did. WebSnex documents this in three ways: this section lists everything it does; every session contains `tool-actions.jsonl`, with every command sent to the browser (time to the millisecond, tab, action, SHA-256 hash and full text of every script run in the page); in the HAR every request says where it came from. The file goes into the session manifest, so it is signed and timestamped with the other evidence, and the session report summarises it in the "Tool footprint" chapter.

**On the visited page**

| Action | When | Effect on the page |
|---|---|---|
| Reading address, title and foreground tab | at every capture and every page load | none: reads `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Page source | on request and, if on, at every page load | none: reads the DOM (`outerHTML`) |
| Screenshot of the visible area | on request and, if on, at every page load | none: the browser renders the image, no script in the page |
| Full-page screenshot | on request | **temporary**, see below |
| Opening an address | start address or an address typed in the session window | navigation, like an address typed by the user |
| Video capture | on request | **temporary**, see below |

*Full page.* The page scrolls from the top to the end of the content already loaded, one screen at a time, waiting 600 ms and up to 2.5 s for visible images. "Sticky" elements become static and "fixed" ones (bars, chats, banners) are hidden from the second screen on, with inline styles. At the end styles and scroll position return as they were; the number of elements touched is in the audit log and the report. Scrolling can make the site load more content (images loaded when they become visible, infinite scroll): these are real requests of the site, triggered by the scrolling, and in the HAR they carry `during_tool_action`.

*Video.* WebSnex draws numbered boxes over the videos so the operator can choose which one to capture, then removes them; it reloads the page, rewinds the video to the start, unmutes it and starts it. The recording (MediaRecorder) runs in a separate JavaScript world (sandbox) that the page's scripts cannot see. If the original file is reachable, it is downloaded outside the browser, over the same network path and with the session cookies.

WebSnex does not click, fill in forms or accept banners: the operator does that in the browser, as a user would.

**What the site can notice.** The forensic browser is Firefox ESR with a fresh profile: no history, no earlier cookies, cache disabled if chosen, preferred languages and window size taken from the configuration. Firefox driven through WebDriver exposes `navigator.webdriver = true`, as the W3C standard requires: a site can therefore tell that the browser is automated. WebSnex does not hide it, because hiding it would mean altering the browser.

**In the HAR** every entry has `_websnex.origin`:

- `page`: request of the visited page;
- `websnex`: WebSnex service tab for the public IP check (opened in the background, then closed, not linked to the HAR pages);
- `browser`: Firefox request not tied to a tab.

In addition `initiated_by` marks navigations requested through WebSnex (operator address, reload for the video) and `during_tool_action` the requests started while a WebSnex action was changing the page.

**Outside the browser** (not in the HAR; recorded in `tool-actions.jsonl` and in the audit log):

- NTP to the chosen server, for the clock check (also when the program starts);
- DNS, whois and traceroute of the start site, if on (whois goes through Tor when Tor is used);
- Tor exit check with check.torproject.org;
- RFC 3161 timestamp: only the hash of the manifest or seal goes to the TSA, no content;
- download of the original video file, when a video is captured.

Components (Firefox ESR, Tor, Wireshark) are downloaded only when the operator asks for them in the [[=Componenti]] tab.

## 7. Good practice and common problems

- **Firefox ESR**: for repeatable captures download Firefox ESR from the [[=Componenti]] tab: the version stays fixed and is recorded in the log.
- **PC time**: if the *[[=ORA]]* light is yellow or red, correct the Windows clock before capturing.
- **Banners and sign-in requests**: answer in the forensic browser as a user would; the choices made remain in the HTTP log and in the sources.
- **Infinitely scrolling pages**: before the full-page screenshot, scroll the page as far as needed.
- **TSA unreachable**: the session closes anyway; request the timestamp later with [[⏱  Marca temporale mancante]].
- **[[=Lingua]]**: it can be changed only with the forensic browser closed.
- **Export**: to hand over a case use [[⇪  Esporta (zip + hash)…]]: the zip comes with its hash and a PDF attestation.
- **Verifying a received case**: the recipient opens the [[=Casi]] tab, presses [[🛡  Verifica un caso ricevuto…]] and picks the zip (keeping its `.sha256` and the PDF attestation next to it). Without network, WebSnex rechecks the zip hash and compares it with the attestation, then `seal.json`, the audit log chain, the hash of every file, the session manifests with signature and RFC 3161 timestamp, and chains the certificates to the Windows trusted roots or to the `trust` folder next to the program (where you can add, for example, the TSA root). The result is green or red, with the details; certificate revocation (CRL/OCSP) cannot be checked without network.
- **Portability**: copy the whole program folder; cases follow the folder set in [[=Destinazione]].
