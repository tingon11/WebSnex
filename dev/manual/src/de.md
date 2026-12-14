# WebSnex-Handbuch

WebSnex sichert Webseiten als Beweismittel. Es öffnet einen isolierten forensischen Browser (Firefox ESR, gesteuert über WebDriver BiDi), sichert die Beweise, die der Bediener auswählt (Bildschirmfotos, Seitenquelltexte, Netzwerkprotokoll, heruntergeladene Dateien), protokolliert jeden Vorgang in einem hashverketteten Audit-Protokoll und schließt jede Sitzung mit einem Manifest der Hashwerte, einem qualifizierten Zeitstempel und, falls gewünscht, der Signatur des Bedieners ab. Fälle werden mit einem Siegel und den endgültigen PDF-Berichten abgeschlossen und in einem geprüften ZIP-Archiv archiviert.

Dieses Handbuch beschreibt jeden Bildschirm und jede Einstellung und folgt dann Schritt für Schritt einer vollständigen Sicherung von https://www.bbc.com/.

> Die Abbildungen zeigen einen **Demofall** (DEMO-001/2026, „Demo-Bediener", Ordner `C:\WebSnex-Demo`): Die Daten sind erfunden und dienen nur als Beispiel. Die roten Zahlen in den Abbildungen entsprechen den Zahlen in Klammern im Text, zum Beispiel (3).

## Inhalt

1. [Erster Start: Sprache und Haftungsausschluss](#1-erster-start-sprache-und-haftungsausschluss)
2. [Das Hauptfenster](#2-das-hauptfenster)
3. [Die Konfiguration](#3-die-konfiguration)
4. [Vollständiges Beispiel: Sicherung von www.bbc.com](#4-vollständiges-beispiel-sicherung-von-wwwbbccom)
5. [Was im Fallordner liegt](#5-was-im-fallordner-liegt)
6. [Was WebSnex auf der Zielseite tut](#6-was-websnex-auf-der-zielseite-tut)
7. [Bewährte Vorgehensweisen und häufige Probleme](#7-bewährte-vorgehensweisen-und-häufige-probleme)

## 1. Erster Start: Sprache und Haftungsausschluss

WebSnex ist portabel: Es wird nicht installiert. Starten Sie `WebSnex.exe` (oder, aus dem Quellcode, `python gui.py`) aus seinem Ordner, auch von einem USB-Stick. Einstellungen, heruntergeladene Komponenten, temporäre Dateien und Fälle bleiben im Programmordner.

Beim ersten Start fragt WebSnex nach der Sprache. Die Wahl gilt für die Oberfläche und die PDF-Berichte und kann jederzeit im Reiter [[=Generale]] der Konfiguration geändert werden.

![Wahl der Sprache beim ersten Start]({IMG}/01_lingua.png)

Danach erscheint der Haftungsausschluss in der gewählten Sprache. Lesen Sie ihn bis zum Ende: Mit [[terms:1]] (1) startet das Programm und die akzeptierte Version wird in `config.json` vermerkt; mit [[terms:2]] (2) wird das Programm beendet. Ändert sich der Text in einer künftigen Version, wird erneut gefragt. Der Text bleibt über die Schaltfläche [[Disclaimer]] im Reiter [[=Generale]] lesbar.

![Haftungsausschluss]({IMG}/02_disclaimer.png)

## 2. Das Hauptfenster

![Das Hauptfenster]({IMG}/03_principale.png)

Das Hauptfenster hat drei Teile: die Befehlsspalte links, den Arbeitsbereich in der Mitte und eine Statusleiste unten.

**[[=Lavoro]]** (oben links):

- (1) [[☰  Casi]]: die Liste der Fälle mit den Befehlen zum Öffnen, Ansehen, Prüfen, Versiegeln, Archivieren und Exportieren.
- (2) [[▸  Caso corrente]]: die Daten des Falls, an dem Sie arbeiten, und der Start einer neuen Sitzung im forensischen Browser.
- (3) [[⚙  Configurazione]]: die Reiter der Einstellungen (Kapitel 3).

**[[=Strumenti]]**:

- (4) [[Salva configurazione]]: schreibt die Einstellungen in `config.json`. Sie werden außerdem beim Start jeder Sitzung und beim Schließen des Programms gespeichert.
- (5) [[Apri cartella dei casi]]: öffnet den Fallordner im Datei-Explorer.
- (6) [[📖  Manuale]]: öffnet dieses Handbuch in einem Fenster, mit Kapitelverzeichnis und Suche (Strg+F).

**[[=Verifiche]]**:

- (7) [[◷  Confronta l'ora con NTP]]: vergleicht die PC-Uhr mit dem im Reiter [[=Tempo e firma]] eingetragenen NTP-Server und zeigt die Abweichung.
- (8) [[Aggiorna lo stato dei componenti]]: sucht Firefox und die übrigen Komponenten erneut (nützlich nach einem Download).

**[[=Stato]]** (9): Fünf Anzeigen zeigen, ob alles bereit ist. *GECKO* ist die gefundene Firefox-Version, *[[=CANALE]]* der Release-Kanal (ESR wird für wiederholbare Sicherungen empfohlen), *[[=RETE]]* der Netzausgang des forensischen Browsers, *[[=ORA]]* die Abweichung der Uhr gegenüber NTP, *[[=DISCO]]* ob der Fallordner beschreibbar ist. Grün = in Ordnung, gelb = prüfen, rot = beheben.

In der Kopfzeile zeigt das Feld (10) die Nummer des aktuellen Falls und rechts (11) den Zustand des forensischen Browsers (angehalten, startet, Sicherung läuft, wird geschlossen). Die untere Leiste (12) zeigt das Ergebnis des letzten Vorgangs; rechts stehen das Betriebssystem und die Angaben des Autors.

In den Reitern der Konfiguration und im aktuellen Fall erscheinen außerdem fünf Übersichtsfelder: Fall, Bediener, Engine (Firefox-Version), Netzausgang und Uhr. Was noch fehlt, ist gelb markiert.

## 3. Die Konfiguration

Drücken Sie (3) [[⚙  Configurazione]] und wählen Sie einen Reiter. Jeder Reiter wird unten mit allen Einträgen beschrieben. Das Beispiel in diesem Handbuch verwendet: Logo und Kopfzeile der Organisation, Manifest-Signatur **aus** (kein Zertifikat geladen), HAR-Archiv und Video **aus**, alles andere in der Standardeinstellung.

### 3.1 Allgemein

![Reiter Allgemein]({IMG}/04_generale.png)

Feld **[[=Intestazione dei report]]**: Logo und drei Zeilen der Firma, Behörde oder Dienststelle des Bedieners. Sie erscheinen groß auf dem Deckblatt der PDF-Berichte und klein in der Kopfzeile jeder Seite.

- (1) Der Reiter [[=Generale]].
- (2) [[=Logo]]: der Pfad des Logos. Er wird mit (3) [[Sfoglia…]] gewählt (PNG oder JPG; transparenter Hintergrund empfohlen). Die Datei wird in den Ordner `branding` des Programms kopiert und ihr Hashwert im Bericht vermerkt. Im Beispiel ist es das Logo von OSInt Info.
- (4) Die Vorschau des gewählten Logos.
- (5) [[=Riga 1]], (6) [[=Riga 2]], (7) [[=Riga 3]]: die Kopfzeilen, zum Beispiel Behörde, Dienststelle und Standort. Im Beispiel lautet Zeile 1 „OSInt Info", die übrigen bleiben leer.
- (8) [[Rimuovi il logo]]: entfernt das Logo aus den Berichten.

Feld **[[=I casi]]**: eine Erinnerung, wie Fälle funktionieren (sie bleiben offen, bis Sie sie auf der Seite [[=Casi]] schließen und versiegeln).

Feld **[[=Lingua]]**:

- (9) Die Sprache der Oberfläche und der PDF-Berichte. Die Änderung gilt sofort (das Fenster wird in der neuen Sprache neu aufgebaut); bereits erstellte Berichte bleiben in ihrer Sprache. Während einer Sicherungssitzung kann die Sprache nicht geändert werden.
- (10) [[Disclaimer]]: zeigt den beim ersten Start akzeptierten Haftungsausschluss erneut an.

### 3.2 Ziel

![Reiter Ziel]({IMG}/05_destinazione.png)

- (1) Der Reiter [[=Destinazione]].
- (2) [[=Cartella]]: wo die Fälle angelegt werden. Jeder Fall hat einen eigenen Ordner mit dem Audit-Protokoll (`audit.jsonl`); darin hat jede Sitzung einen Ordner mit Datum und Uhrzeit, der nie wiederverwendet wird. Leer = der Ordner `cases` neben dem Programm.
- (3) [[Sfoglia…]]: wählt einen anderen Ordner (zum Beispiel eine externe Festplatte nur für Beweismittel).

### 3.3 Netzwerkpfad

![Reiter Netzwerkpfad]({IMG}/06_rete.png)

Feld **[[=Da dove esci]]**: wie der forensische Browser ins Netz gelangt. Der Proxy gilt nur für den forensischen Browser, nicht für den Rest des PCs.

- (1) Der Reiter [[=Percorso di rete]].
- (2) **[[=Uscita]]**: [[=nessuno]] (direkt), *HTTP*, *SOCKS5* oder *Tor*. Mit *Tor* nutzt WebSnex den bereits auf dem PC laufenden Tor-Dienst (SOCKS5 auf 127.0.0.1:9050, sofern nichts anderes angegeben) oder startet das im Reiter [[=Componenti]] heruntergeladene Tor und beendet es am Ende der Sitzung.
- (3) [[=Host]] und (4) [[=Porta]] des Proxys (bei Tor können sie leer bleiben).
- (5) [[=SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)]]: Mit einem SOCKS5-Proxy löst der Proxy auch die Namen der Websites auf, sodass keine DNS-Anfragen den PC verlassen.
- (6) [[=VPN in uso]]: freier Text (zum Beispiel Anbieter und Stadt), der im Audit-Protokoll vermerkt wird. WebSnex verwaltet das VPN nicht, es vermerkt es nur.
- (7) **DNS**: der DNS-Server. *System* nutzt den des PCs (meist den Router); *Google*, *Cloudflare*, *Quad9* sind öffentliche Server; *benutzerdefiniert* nutzt die in (8) angegebenen Adressen. Der öffentliche Server gilt für die DNS-Erhebung der Website und für die Paketkopie; ohne Paketkopie nutzt der Browser DNS-over-HTTPS desselben Anbieters. Bei einem Proxy, der Namen auflöst, entscheidet der Proxy. Der verwendete Server wird im Audit-Protokoll vermerkt. Im Beispiel: *Google*.
- (8) [[=DNS personalizzato]]: eine oder zwei IP-Adressen, bei der Wahl *benutzerdefiniert*.

Feld **[[=Fotografia della rete]]**: Vor dem Surfen hält WebSnex im Fallordner fest, wie das Netz in diesem Moment aussah.

- (9) [[=IP pubblico di uscita]]: die IP, mit der der Browser ins Internet geht, vom Browser selbst gesehen (also hinter demselben Proxy oder VPN).
- (10) [[=Servizio IP]]: der Dienst, der die öffentliche IP zurückgibt (Standard `https://api.ipify.org`).
- (11) [[=Indirizzi IP del sito (DNS)]], (12) [[=Intestatario del dominio (whois)]], (13) [[=Strada fino al sito (traceroute)]]: die Erhebungen zur Startseite, mit Hashwert im Ordner `network` der Sitzung gespeichert. DNS und Traceroute gehen vom PC aus: Bei aktivem Proxy werden sie übersprungen, um die echte IP nicht preiszugeben.

Feld **[[=Traffico grezzo]]**:

- (14) [[=Copia dei pacchetti del browser forense in formato pcapng]]: zusätzlich zum HTTP-Protokoll eine Kopie der Pakete nur des forensischen Browsers (der Verkehr anderer Programme gelangt nie in die Datei). Die Aufzeichnung erfolgt mit pktmon, das in Windows enthalten ist, und erfordert Administratorrechte: Beim Start der Sitzung fragt Windows nach einer Bestätigung. Im Beispiel aus.
- (15) [[=Salva anche le chiavi TLS della sessione]]: mit der Paketkopie die Schlüssel, um den verschlüsselten Verkehr mit Wireshark im Klartext zu lesen.

Darunter zeigt eine Zeile an, ob die Paketaufzeichnung auf diesem PC verfügbar ist.

### 3.4 Beweismittel

![Reiter Beweismittel]({IMG}/07_prove.png)

Feld **[[=Che cosa si può fissare]]**: die Schaltflächen im Sitzungsfenster. Jede Datei wird in dem Moment, in dem sie entsteht, mit ihrem Hashwert versiegelt.

- (1) Der Reiter [[=Prove]].
- (2) [[=Istantanea dell'area visibile (PNG)]]: der im Browserfenster sichtbare Teil der Seite.
- (3) [[=Istantanea della pagina intera (PNG)]]: die ganze Seite von oben bis unten.
- (4) [[=Sorgente della pagina così com'è nel browser (DOM)]]: der HTML-Code der Seite, wie der Browser ihn aufgebaut hat.
- (5) [[=Un'istantanea da sola a ogni pagina caricata]]: ein automatisches Bildschirmfoto jeder neuen Seite.

Feld **[[=Registrazione continua]]**: was während der ganzen Sitzung selbsttätig aufgezeichnet wird.

- (6) [[=Sorgente e impronta di ogni pagina caricata]].
- (7) [[=File scaricati nella cartella della sessione, con impronta]].
- (8) [[=Registro HTTP: ogni richiesta e risposta, con intestazioni e orari]] (`network/http-log.jsonl`).
- (9) [[=Archivio HAR 1.2, con i contenuti delle risposte]]: entsteht beim Schließen aus dem HTTP-Protokoll. Im Beispiel **aus**.
- (10) [[=Filmato della sessione (finestra del browser)]]: nimmt nur das Fenster des forensischen Browsers auf, auch wenn es von anderen Fenstern verdeckt ist. Im Beispiel **aus**.
- (11) [[=Fotogrammi/s]]: Bilder pro Sekunde des Videos (1 bis 30, empfohlen 10-15).

### 3.5 Siegel

![Reiter Siegel]({IMG}/08_sigilli.png)

- (1) Der Reiter [[=Sigilli]].
- (2) SHA-256 wird für jedes Beweismittel immer berechnet.
- (3) [[=Aggiungi SHA-1]] und (4) [[=Aggiungi MD5]]: zusätzliche Hashwerte für Labore, die sie noch verlangen (allein reichen sie nicht mehr aus).
- (5) [[=Registro di audit a catena di hash]]: Jede Zeile des Protokolls trägt den Hashwert der vorherigen; wer eine Zeile entfernt oder ändert, bricht die Kette.
- (6) [[=Manifest con le impronte alla chiusura (manifest.json + .sha256)]]: beim Schließen der Sitzung die Liste aller ihrer Dateien mit Hashwert. Zeitstempel und Signatur beziehen sich auf diese Datei.

### 3.6 Zeit und Signatur

![Reiter Zeit und Signatur]({IMG}/09_tempo_firma.png)

Feld **[[=Ora certa]]**:

- (1) Der Reiter [[=Tempo e firma]].
- (2) [[=Confronta l'ora del PC con NTP]]: Beim Öffnen jeder Sicherung wird die PC-Uhr mit einem NTP-Server verglichen und die Abweichung protokolliert. Zeiten werden immer in UTC und in Ortszeit geschrieben.
- (3) [[=Server NTP]] (Standard `pool.ntp.org`) und (4) das Ergebnis des letzten Vergleichs.

Feld **[[=Marca temporale e firma]]**:

- (5) [[=Marca temporale RFC 3161 sul manifest]]: Eine TSA (Zeitstempeldienst) bestätigt, dass das Manifest zu diesem Zeitpunkt existierte. Es entsteht `manifest.json.tsr`, das sofort geprüft wird. An die TSA wird nur der Hashwert des Manifests gesendet, vom PC aus und nicht über den Proxy des Browsers.
- (6) [[=Servizio TSA]]: die Adresse der Haupt-TSA (Standard `https://freetsa.org/tsr`).
- (7) [[=TSA di riserva]]: weitere TSAs, durch Leerzeichen getrennt, die der Reihe nach versucht werden, wenn die Haupt-TSA nicht antwortet. Antwortet keine, kann der Zeitstempel später auf der Seite [[=Casi]] angefordert werden ([[⏱  Marca temporale mancante]]); beim Schließen des Falls wird es erneut versucht.
- (8) [[=Firma del manifest (CMS / PKCS#7 staccata)]]: signiert das Manifest mit dem Zertifikat des Bedieners (`manifest.json.p7s`). Im Beispiel **aus**: kein Zertifikat geladen.
- (9) [[=Certificato]]: die .p12- / .pfx-Datei des Bedieners. Das Kennwort wird bei jeder Sitzung abgefragt und nie gespeichert.
- (10) [[Prova la TSA]]: fordert bei jeder angegebenen TSA einen Test-Zeitstempel an und zeigt, welche antworten.
- (11) [[Prova il certificato…]]: öffnet das Zertifikat mit seinem Kennwort und zeigt Inhaber, Aussteller und Ablaufdatum.
- (12) Das Ergebnis der Tests. Im Beispiel haben alle TSAs geantwortet (✔).

Ist die Signatur eingeschaltet, lässt sich das Zertifikat beim Start der Sitzung aber nicht öffnen, bietet WebSnex an, **ohne Signatur** fortzufahren: Die Wahl wird protokolliert und die Berichte kennzeichnen die Sitzung als „auf Wunsch des Bedieners nicht signiert".

### 3.7 Browser

![Reiter Browser]({IMG}/10_browser.png)

Feld **[[=Motore Gecko]]**:

- (1) Der Reiter [[=Browser]].
- (2) **firefox.exe**: das zu verwendende Firefox. Leer = das im Reiter [[=Componenti]] heruntergeladene portable Firefox ESR; fehlt es, das auf dem PC installierte.
- (3) Version, Build und Herkunft des gefundenen Firefox (grün = ESR).

Feld **[[=Profilo isolato]]**: Der forensische Browser berührt nie Ihr eigenes Firefox. Er startet mit einem leeren Profil, ohne Verlauf, Cookies, Erweiterungen, Telemetrie oder Updates.

- (4) [[=Profilo]]: [[=usa e getta]] (wird beim Schließen gelöscht) oder [[=conserva nel caso]] (wenn Cookies und Cache der Sitzung gebraucht werden).
- (5) [[=Niente cache su disco]].
- (6) [[=Lingue]]: die bevorzugten Sprachen, die an die Websites gesendet werden (Header Accept-Language).
- (7) [[=Larghezza]] und (8) [[=Altezza]] des Fensters des forensischen Browsers, in Pixeln.

### 3.8 Komponenten

![Reiter Komponenten]({IMG}/11_componenti.png)

- (1) Der Reiter [[=Componenti]].
- (2) **Portables Firefox ESR**: Version, Ordner, Download-Datum und SHA-512-Hashwert der Engine des forensischen Browsers. Es wird von Mozilla in den Ordner `tools` heruntergeladen, mit dem von Mozilla veröffentlichten Hashwert verglichen und ohne Installation entpackt. Es bleibt auf der heruntergeladenen Version.
- (3) [[Scarica / aggiorna]] lädt die Komponente herunter oder aktualisiert sie; [[Rimuovi]] entfernt sie; (4) [[Apri cartella tools]] öffnet den Komponentenordner.
- (5) **pktmon**: die in Windows 10 (ab 2004) und Windows 11 enthaltene Paketaufzeichnung. Kein Treiber zu installieren.
- (6) **Wireshark** (optional): dient zum Lesen der pcapng-Aufzeichnungen. Es wird heruntergeladen, mit dem veröffentlichten SHA-256-Hashwert geprüft und ohne Installation nach `tools` entpackt.
- (7) **Tor · Expert Bundle**: wird für den Ausgang *Tor* benötigt, wenn Tor nicht bereits auf dem PC läuft. Es wird von dist.torproject.org heruntergeladen, geprüft und nach `tools/tor` entpackt.

![Reiter Komponenten, unterer Teil]({IMG}/11b_componenti_basso.png)

Unten im Reiter: der Status von Tor (1) mit seinen Schaltflächen (2) und der Hinweis (3) **[[=Tutto in una cartella]]**: WebSnex installiert nichts im System, und sein Ordner kann auf einen anderen PC oder einen USB-Stick kopiert werden.

### 3.9 Die Konfiguration speichern

![Konfiguration gespeichert]({IMG}/12_salvata.png)

Drücken Sie (1) [[Salva configurazione]]: Die untere Leiste (2) bestätigt das Speichern.

## 4. Vollständiges Beispiel: Sicherung von www.bbc.com

Der ganze Ablauf: neuer Fall, Sitzung im forensischen Browser auf https://www.bbc.com/, Bildschirmfoto der ganzen Seite, Schließen und Versiegeln der Sitzung, Prüfen, Schließen und Versiegeln des Falls, Archivieren.

### 4.1 Neuer Fall

![Seite Fälle, noch leer]({IMG}/13_casi_vuoto.png)

Öffnen Sie über das Menü links die Seite [[☰  Casi]] und drücken Sie (1) [[＋  Nuovo caso]]. Der Filter (2) zeigt alle Fälle, nur die offenen, nur die versiegelten oder das Archiv; (3) zeigt den verwendeten Fallordner.

WebSnex wechselt zur Seite [[=Caso corrente]] mit leeren Feldern.

![Daten des Falls und des Bedieners]({IMG}/14_caso_compilato.png)

Feld **[[=Il caso]]**: Diese Daten kennzeichnen den Fall, geben seinem Ordner den Namen und werden bei jeder Sitzung im Audit-Protokoll wiederholt. Nach der ersten Sitzung können sie nicht mehr geändert werden. Mit * gekennzeichnete Felder sind Pflicht.

- (1) [[=Numero]] *: Verfahrens- oder Aktenzeichen (im Beispiel DEMO-001/2026).
- (2) [[=Oggetto]] *: worum es geht.
- (3) [[=Disposto da]]: Justizbehörde oder Auftraggeber.
- (4) [[=Incarico]]: Akt und Datum des Auftrags oder der Beauftragung.
- (5) [[=Parti]]: beteiligte Personen.
- (6) [[=Note]]: Fragestellung, Verweise.

Feld **[[=Chi opera]]**: die Person am Browser. Jede Zeile des Protokolls trägt ihren Namen, zusammen mit dem PC-Namen und dem Windows-Benutzer.

- (7) [[=Operatore]] *: Vor- und Nachname.
- (8) [[=Qualifica]], (9) [[=Matricola]], (10) [[=Ente / studio]], (11) [[=Recapito]].

Drücken Sie dann (12) [[＋  Crea il caso con questi dati]]. Alternativ können Sie sofort (13) [[▶  Avvia nuova sessione nel browser]] drücken: Der Fall wird mit den eingegebenen Daten angelegt. (14) [[⎙  Report PDF del caso]] erstellt jederzeit den PDF-Bericht des Falls mit allen Sitzungen.

### 4.2 Der Fall ist angelegt

![Fall angelegt]({IMG}/15_caso_creato.png)

Der Fall wird zum aktuellen Fall: Seine Nummer erscheint im Feld (2) der Kopfzeile, und die untere Leiste (3) bestätigt den angelegten Ordner. Die Schaltfläche (1) [[▶  Avvia nuova sessione nel browser]] pulsiert: Das ist der nächste Schritt.

### 4.3 Neue Sitzung

![Fenster Neue Sitzung]({IMG}/16_nuova_sessione.png)

Nach [[▶  Avvia nuova sessione nel browser]] fragt WebSnex nach:

- (1) [[=Luogo]] *: wo die Sitzung stattfindet (im Beispiel „Verona (Demo)").
- (2) [[=Presenti]]: weitere anwesende Personen (leer = niemand).
- (3) [[=Indirizzo da aprire]] *: die Seite, mit der der forensische Browser startet, hier `https://www.bbc.com/`. Es werden nur korrekt gebildete Adressen mit http:// und https:// akzeptiert.

Alles wird im Audit-Protokoll, im Manifest und im Bericht festgehalten. Drücken Sie (4) [[▶  Apri il browser]] (oder (5) [[=Annulla]]).

Ist die Manifest-Signatur eingeschaltet, fragt WebSnex jetzt nach dem Kennwort des Zertifikats. Ist die Paketkopie eingeschaltet, fragt Windows nach der Bestätigung der Administratorrechte für pktmon.

### 4.4 Das Sitzungsfenster und der forensische Browser

Bevor die Seite geöffnet wird, prüft WebSnex die Zeit mit NTP, vermerkt die öffentliche Ausgangs-IP und erhebt Daten zur Website (DNS, whois, Traceroute). Dann öffnen sich zwei Fenster: der forensische Browser und daneben das Steuerfenster der Sitzung.

![Das Sitzungsfenster]({IMG}/17_sessione_avviata.png)

Oben steht gut sichtbar der aktuelle Fall mit Ort und Bediener. Darunter:

- (1) Der Zustand der Sitzung: *läuft*, *wird geschlossen…*, *versiegelt*.
- (2) [[=Prove fissate]], (3) [[=Richieste HTTP]], (4) [[=Durata]]: die Zähler der Sitzung.
- (5) [[=Indirizzo]] und (6) [[Apri]]: öffnen eine andere Adresse im forensischen Browser (auch mit der Eingabetaste). Man kann auch direkt im Browser surfen.
- (7) [[▣  Istantanea visibile]], (8) [[▤  Istantanea pagina intera]], (9) [[‹›  Sorgente della pagina]]: sichern das entsprechende Beweismittel der geöffneten Seite.
- (10) [[✎  Annotazione]] mit dem in (11) geschriebenen Text: eine Notiz des Bedieners im Audit-Protokoll (auch mit der Eingabetaste).
- (12) [[▶  Acquisisci video della pagina]]: sichert das Video auf der Seite (Originaldatei, wenn möglich, sonst eine Aufnahme).
- (13) [[■  Chiudi e sigilla la sessione]] und (14) [[Apri cartella]] (der Sitzungsordner).
- (15) [[=Registro di audit]]: die Vorgänge der Sitzung, während sie geschehen. Der Schalter [[=Sempre in primo piano]] hält das Fenster über den anderen.

![Der forensische Browser auf www.bbc.com]({IMG}/18_browser_bbc.png)

Der forensische Browser ist ein normales Firefox mit einem isolierten Profil. Beim Öffnen zeigt die Website die Cookie-Einwilligung: Der Bediener entscheidet, wie jeder andere Nutzer auch, wie er antwortet (im Beispiel „I do not agree"). Jede geladene Seite wird mit ihrem Quelltext und Hashwert vermerkt.

![Die Seite ist bereit zur Sicherung]({IMG}/18b_browser_bbc_pronto.png)

### 4.5 Bildschirmfoto der ganzen Seite

![Sicherung der ganzen Seite läuft]({IMG}/19_pagina_intera_in_corso.png)

Drücken Sie (1) [[▤  Istantanea pagina intera]]. Der rote Hinweis (2) erscheint: Die Seite scrollt selbsttätig bis zum Ende und wird zu einem einzigen Bild zusammengesetzt. Benutzen Sie den Browser nicht, bis der Vorgang beendet ist. Bei endlos scrollenden Seiten (soziale Netzwerke) wird nur der bereits geladene Inhalt gesichert: Scrollen Sie die Seite vorher so weit wie nötig.

![Bildschirmfoto gesichert]({IMG}/20_pagina_intera_fatta.png)

Am Ende steigt der Zähler (1) und das Protokoll (2) zeigt die Datei `screenshots/…_pagina.png` mit ihrem SHA-256-Hashwert.

### 4.6 Die Sitzung schließen und versiegeln

Drücken Sie [[■  Chiudi e sigilla la sessione]]. WebSnex schließt den Browser, schreibt das Manifest mit dem Hashwert jeder Datei der Sitzung, fordert den Zeitstempel (und die Signatur, falls eingeschaltet) an, prüft alles und vermerkt das Schließen im Protokoll.

![Sitzung versiegelt]({IMG}/21_sessione_sigillata.png)

Der Zustand (1) wird *versiegelt*. (2) [[⎙  Report PDF]] erstellt den PDF-Bericht des Falls, (3) [[Apri cartella]] öffnet den Sitzungsordner; das Protokoll (4) zeigt das Ergebnis des Zeitstempels und des Siegels. Das Sitzungsfenster kann jetzt geschlossen werden.

### 4.7 Den Fall prüfen und ansehen

![Der Fall auf der Seite Fälle]({IMG}/22_casi_aperto.png)

Wählen Sie auf der Seite [[=Casi]] den Fall in der Liste (1): rechts (2) seine Details. Die Befehle:

- (3) [[＋  Nuovo caso]].
- (4) [[▶  Apri e continua il caso]]: Der Fall wird zum aktuellen Fall, um weitere Sitzungen hinzuzufügen.
- (5) [[◉  Consulta (sola lettura)]]: Sitzungen, Beweismittel und Protokolle des Falls, ohne sie ändern zu können.
- (6) [[Apri cartella]]: der Fallordner.
- (7) [[⛓  Controlla i registri del caso]]: berechnet die Kette des Audit-Protokolls, die Manifeste aller Sitzungen und, falls vorhanden, das Siegel neu.
- (8) [[Verifica il sigillo]]: prüft bei einem versiegelten Fall jede Datei erneut gegen `seal.json`.
- (9) [[⏱  Marca temporale mancante]]: fordert den Zeitstempel für geschlossene Sitzungen an, die keinen erhalten haben (TSA beim Schließen nicht erreichbar).
- (10) [[▣  Archivia (zip + hash)…]] und (11) [[⇪  Esporta (zip + hash)…]]: für versiegelte Fälle (Abschnitte 4.9 und 6).
- (12) [[✕  Elimina il caso…]]: löscht einen offenen Fall endgültig; das Löschen bleibt im Fallregister vermerkt.
- (13) [[⛓  Chiudi e sigilla il caso…]].

![Protokolle geprüft]({IMG}/23_registri_controllati.png)

Nach (1) [[⛓  Controlla i registri del caso]] zeigt die Leiste (2) das Ergebnis: grün, wenn alles unversehrt ist. Ein Klick auf die Leiste öffnet die Einzelheiten der Prüfung.

![Ansicht nur lesend]({IMG}/24_consultazione.png)

[[◉  Consulta (sola lettura)]] öffnet den Fall in einem eigenen Fenster: (1) die Sitzungen, die Falldaten und das Audit-Protokoll; (2) der Inhalt des gewählten Eintrags mit Uhrzeit, Art und Datei; (3) die Angaben zur gewählten Datei (Pfad, Größe, vermerkter Hashwert, Protokolleintrag) und darunter die Vorschau mit dem Ergebnis der Hashprüfung. (4) [[Apri una copia con il programma predefinito]] öffnet eine Kopie der Datei (das Original bleibt unberührt); (5) [[⛓  Controlla il registro]] berechnet die Kette des Audit-Protokolls neu.

### 4.8 Den Fall schließen und versiegeln

Wenn die Sicherungen abgeschlossen sind, wählen Sie den Fall und drücken Sie [[⛓  Chiudi e sigilla il caso…]].

![Bestätigung des Siegels]({IMG}/25_conferma_sigillo.png)

Das Bestätigungsfenster erklärt, was geschieht: WebSnex prüft das Audit-Protokoll und die Hashwerte aller Sitzungen, erstellt im Ordner `reports` die endgültigen PDF-Berichte (einen für den Fall und einen je Sitzung), schreibt `seal.json` mit dem Hashwert jeder Datei und vermerkt das Siegel im Protokoll. Danach sind die Dateien schreibgeschützt und der Fall nimmt keine Sitzungen mehr an. Drücken Sie (1) [[=Sigilla il caso]] (oder (2) [[=Annulla]] zum Abbrechen).

Mit aktiviertem Zeitstempel (Reiter [[=Tempo e firma]]) fordert WebSnex auch einen RFC-3161-Zeitstempel für `seal.json` an (`seal.json.tsr`): Das Datum der Versiegelung und damit Berichte, Audit-Protokoll und Hashwert jeder Datei werden von der TSA bestätigt und lassen sich auch ohne Netzwerk prüfen. Antwortet keine TSA, wird der Fall trotzdem versiegelt und das Protokoll vermerkt es.

![Fall versiegelt]({IMG}/26_caso_sigillato.png)

Der Fall erscheint in der Liste (1) als *VERSIEGELT*, mit seinen Details (2). Jetzt sind (3) [[Verifica il sigillo]] und (4) [[▣  Archivia (zip + hash)…]] aktiv; die Statuszeile (5) zeigt den Hashwert von `seal.json` und den Berichtsordner.

![Prüfung des Siegels]({IMG}/27_verifica_sigillo.png)

[[Verifica il sigillo]] prüft jede Datei des Falls erneut gegen `seal.json` und zeigt das Ergebnis.

### 4.9 Den Fall archivieren

Wählen Sie den versiegelten Fall und drücken Sie [[▣  Archivia (zip + hash)…]].

![Bestätigung der Archivierung]({IMG}/28_conferma_archivio.png)

Der Fall wird geprüft (Siegel und Hashwerte), in ein ZIP gepackt, Datei für Datei gegen `seal.json` zurückgelesen und mit seinem SHA-256-Hashwert und einem Datenblatt mit den Grundangaben ins Fallarchiv (`cases\_archivio`) verschoben. Drücken Sie (1) [[=Archivia]].

![Fall archiviert]({IMG}/29_archiviato.png)

Die Statuszeile (1) zeigt das erstellte ZIP und seinen Hashwert. Der Fall verschwindet aus der Liste der offenen und versiegelten Fälle.

![Der Filter Archiv]({IMG}/30_archivio.png)

Mit dem Filter (1) [[=Archivio]] zeigt die Liste (2) die archivierten Fälle und (3) ihre Details. Von hier aus: (4) [[◉  Consulta (sola lettura)]] öffnet eine aus dem geprüften ZIP entpackte Kopie, (5) [[Verifica lo zip]] prüft das Archiv erneut, (6) [[⇪  Esporta (zip + hash)…]] kopiert das ZIP in einen Ordner Ihrer Wahl (zum Beispiel auf einen zu übergebenden Datenträger) mit Hashwert und einer PDF-Bescheinigung.

Die Demo-Sicherung ist abgeschlossen.

## 5. Was im Fallordner liegt

```
cases\
  DEMO-001-2026\                    der Fall
    case.json                       Falldaten
    audit.jsonl                     hashverkettetes Audit-Protokoll
    20261213-191521\                eine Sitzung (Datum und Uhrzeit der Eröffnung)
      screenshots\                  Bildschirmfotos (…_visibile.png, …_pagina.png)
      html\                         Quelltexte der Seiten (DOM)
      network\                      HTTP-Protokoll, DNS, whois, Traceroute (pcapng und HAR, falls aktiv)
      downloads\                    heruntergeladene Dateien
      video\                        Video der Sitzung, falls aktiv
      manifest.json                 Hashwerte aller Dateien der Sitzung
      manifest.json.sha256
      manifest.json.tsr             Zeitstempel RFC 3161
      manifest.json.p7s             Signatur des Bedieners, falls aktiv
      tool-actions.jsonl            Aktionen von WebSnex im Browser (Befehle, Skripte, Zeiten)
    reports\                        endgültige PDF-Berichte (Fall und Sitzungen), mit .sha256
    seal.json, .sha256, .tsr        Siegel des Falls
  _archivio\DEMO-001-2026\          nach der Archivierung: ZIP, Hashwert und Datenblatt
  _registro-casi.jsonl              Register der Löschungen, Archivierungen, Exporte
```

Jede Zeile von `audit.jsonl` enthält UTC- und Ortszeit, Sitzung, Bediener, PC-Namen, Windows-Benutzer, eine lesbare Beschreibung des Vorgangs und den Hashwert der vorherigen Zeile. Die PDF-Berichte enthalten Falldaten, Bediener, verwendete Konfiguration, Netzwerkerhebungen, die Liste der Beweismittel mit Hashwerten, das vollständige Audit-Protokoll sowie das Ergebnis von Zeitstempel und Signatur.

Das Schema fasst zusammen, wie die Beweise geschützt werden, von der Erfassung bis zur Prüfung durch den Empfänger des Falls:

![Wie WebSnex die Beweise schützt]({IMG}/31_schema_protezione.png)

## 6. Was WebSnex auf der Zielseite tut

Ein Web-Beweis hält, wenn sich unterscheiden lässt, was auf der Website war und was das Werkzeug getan hat. WebSnex dokumentiert das auf drei Arten: Dieser Abschnitt listet alles auf, was es tut; jede Sitzung enthält `tool-actions.jsonl` mit jedem an den Browser gesendeten Befehl (Zeit auf die Millisekunde, Tab, Aktion, SHA-256-Hash und vollständiger Text jedes in der Seite ausgeführten Skripts); im HAR sagt jede Anfrage, woher sie kommt. Die Datei steht im Sitzungsmanifest, ist also mit den übrigen Beweisen signiert und mit Zeitstempel versehen, und der Sitzungsbericht fasst sie im Kapitel „Fußabdruck des Werkzeugs“ zusammen.

**Auf der besuchten Seite**

| Aktion | Wann | Wirkung auf die Seite |
|---|---|---|
| Lesen von Adresse, Titel und Tab im Vordergrund | bei jeder Sicherung und jedem Seitenaufruf | keine: liest `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Quelltext der Seite | auf Anforderung und, falls aktiv, bei jedem Seitenaufruf | keine: liest das DOM (`outerHTML`) |
| Bildschirmfoto des sichtbaren Bereichs | auf Anforderung und, falls aktiv, bei jedem Seitenaufruf | keine: der Browser erzeugt das Bild, kein Skript in der Seite |
| Bildschirmfoto der ganzen Seite | auf Anforderung | **vorübergehend**, siehe unten |
| Öffnen einer Adresse | Startadresse oder im Sitzungsfenster eingegebene Adresse | Navigation, wie eine vom Benutzer eingegebene Adresse |
| Videoerfassung | auf Anforderung | **vorübergehend**, siehe unten |

*Ganze Seite.* Die Seite scrollt von oben bis zum Ende des bereits geladenen Inhalts, einen Bildschirm nach dem anderen, mit 600 ms Wartezeit und bis zu 2,5 s für sichtbare Bilder. „Sticky“-Elemente werden statisch, „fixed“-Elemente (Leisten, Chats, Banner) werden ab dem zweiten Bildschirm mit Inline-Stilen ausgeblendet. Am Ende werden Stile und Scrollposition wiederhergestellt; die Zahl der berührten Elemente steht im Audit-Protokoll und im Bericht. Das Scrollen kann die Website weitere Inhalte laden lassen (Bilder, die beim Sichtbarwerden geladen werden, endloses Scrollen): Das sind echte Anfragen der Website, ausgelöst durch das Scrollen, und im HAR tragen sie `during_tool_action`.

*Video.* WebSnex zeichnet nummerierte Rahmen über die Videos, damit der Bediener wählt, welches erfasst wird, und entfernt sie danach; es lädt die Seite neu, setzt das Video an den Anfang, schaltet den Ton ein und startet es. Die Aufnahme (MediaRecorder) läuft in einer getrennten JavaScript-Welt (Sandbox), die die Skripte der Seite nicht sehen. Ist die Originaldatei erreichbar, wird sie außerhalb des Browsers über denselben Netzwerkpfad und mit den Cookies der Sitzung heruntergeladen.

WebSnex klickt nicht, füllt keine Formulare aus und akzeptiert keine Banner: Das tut der Bediener im Browser, wie ein Benutzer.

**Was die Website bemerken kann.** Der forensische Browser ist Firefox ESR mit einem neuen Profil: kein Verlauf, keine früheren Cookies, Cache abgeschaltet, falls gewählt, bevorzugte Sprachen und Fenstergröße aus der Konfiguration. Ein über WebDriver gesteuerter Firefox meldet `navigator.webdriver = true`, wie es der W3C-Standard verlangt: Eine Website kann also erkennen, dass der Browser automatisiert ist. WebSnex verbirgt das nicht, weil es dafür den Browser verändern müsste.

**Im HAR** hat jeder Eintrag `_websnex.origin`:

- `page`: Anfrage der besuchten Seite;
- `websnex`: Diensttab von WebSnex für die Prüfung der öffentlichen IP (im Hintergrund geöffnet und danach geschlossen, nicht mit den Seiten des HAR verknüpft);
- `browser`: Anfrage von Firefox, die zu keinem Tab gehört.

Außerdem kennzeichnet `initiated_by` die über WebSnex angeforderten Navigationen (Adresse des Bedieners, Neuladen für das Video) und `during_tool_action` die Anfragen, die gestartet wurden, während eine WebSnex-Aktion die Seite veränderte.

**Außerhalb des Browsers** (nicht im HAR; in `tool-actions.jsonl` und im Audit-Protokoll festgehalten):

- NTP an den gewählten Server für die Zeitprüfung (auch beim Programmstart);
- DNS, whois und traceroute der Startseite, falls aktiv (whois läuft über Tor, wenn Tor verwendet wird);
- Prüfung des Tor-Ausgangs mit check.torproject.org;
- RFC-3161-Zeitstempel: an die TSA geht nur der Hash des Manifests oder des Siegels, kein Inhalt;
- Download der originalen Videodatei bei einer Videoerfassung.

Die Komponenten (Firefox ESR, Tor, Wireshark) werden nur heruntergeladen, wenn der Bediener es im Tab [[=Componenti]] verlangt.

## 7. Bewährte Vorgehensweisen und häufige Probleme

- **Firefox ESR**: Für wiederholbare Sicherungen laden Sie Firefox ESR im Reiter [[=Componenti]] herunter: Die Version bleibt fest und wird protokolliert.
- **PC-Zeit**: Ist die Anzeige *[[=ORA]]* gelb oder rot, korrigieren Sie die Windows-Uhr vor der Sicherung.
- **Banner und Anmeldeaufforderungen**: Antworten Sie im forensischen Browser wie ein Nutzer; die getroffenen Entscheidungen bleiben im HTTP-Protokoll und in den Quelltexten erhalten.
- **Endlos scrollende Seiten**: Scrollen Sie die Seite vor dem Bildschirmfoto der ganzen Seite so weit wie nötig.
- **TSA nicht erreichbar**: Die Sitzung wird trotzdem geschlossen; fordern Sie den Zeitstempel später mit [[⏱  Marca temporale mancante]] an.
- **[[=Lingua]]**: Sie lässt sich nur bei geschlossenem forensischem Browser ändern.
- **Export**: Um einen Fall zu übergeben, verwenden Sie [[⇪  Esporta (zip + hash)…]]: Das ZIP erhält seinen Hashwert und eine PDF-Bescheinigung.
- **Prüfung eines empfangenen Falls**: Der Empfänger öffnet den Reiter [[=Casi]], drückt [[🛡  Verifica un caso ricevuto…]] und wählt das ZIP (mit seiner `.sha256` und der PDF-Bescheinigung daneben). Ohne Netzwerk prüft WebSnex den Hashwert des ZIP und vergleicht ihn mit der Bescheinigung, dann `seal.json`, die Kette des Audit-Protokolls, den Hashwert jeder Datei, die Sitzungsmanifeste mit Signatur und RFC-3161-Zeitstempel, und verknüpft die Zertifikate mit den vertrauenswürdigen Windows-Stammzertifikaten oder mit dem Ordner `trust` neben dem Programm (in den man zum Beispiel das Stammzertifikat der TSA legen kann). Das Ergebnis ist grün oder rot, mit Details; der Widerruf von Zertifikaten (CRL/OCSP) lässt sich ohne Netzwerk nicht prüfen.
- **Portabilität**: Kopieren Sie den ganzen Programmordner; die Fälle folgen dem in [[=Destinazione]] eingestellten Ordner.
