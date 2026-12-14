# Handleiding WebSnex

WebSnex legt webpagina's vast als bewijs. Het opent een geïsoleerde forensische browser (Firefox ESR, aangestuurd via WebDriver BiDi), legt de bewijsstukken vast die de operator kiest (schermafbeeldingen, broncode van pagina's, netwerklogboek, gedownloade bestanden), noteert elke handeling in een auditlogboek dat met hashes aan elkaar is geketend, en sluit elke sessie af met een manifest van de vingerafdrukken, een gekwalificeerd tijdstempel en desgewenst de handtekening van de operator. Zaken worden afgesloten met een verzegeling en de definitieve pdf-rapporten, en gearchiveerd in een gecontroleerde zip.

Deze handleiding beschrijft elk scherm en elke instelling en volgt daarna stap voor stap een volledige vastlegging van de website https://www.bbc.com/.

> De afbeeldingen tonen een **demozaak** (DEMO-001/2026, "Demo-operator", map `C:\WebSnex-Demo`): de gegevens zijn verzonnen en dienen alleen als voorbeeld. De rode nummers in de afbeeldingen komen overeen met de nummers tussen haakjes in de tekst, bijvoorbeeld (3).

## Inhoud

1. [Eerste start: taal en disclaimer](#1-eerste-start-taal-en-disclaimer)
2. [Het hoofdvenster](#2-het-hoofdvenster)
3. [De configuratie](#3-de-configuratie)
4. [Volledig voorbeeld: vastlegging van www.bbc.com](#4-volledig-voorbeeld-vastlegging-van-wwwbbccom)
5. [Wat de zaakmap bevat](#5-wat-de-zaakmap-bevat)
6. [Wat WebSnex op de doelpagina doet](#6-wat-websnex-op-de-doelpagina-doet)
7. [Goede praktijken en veelvoorkomende problemen](#7-goede-praktijken-en-veelvoorkomende-problemen)

## 1. Eerste start: taal en disclaimer

WebSnex is draagbaar: er wordt niets geïnstalleerd. Start `WebSnex.exe` (of, vanuit de broncode, `python gui.py`) vanuit de eigen map, ook vanaf een USB-stick. Configuratie, gedownloade onderdelen, tijdelijke bestanden en zaken blijven in de programmamap.

Bij de eerste start vraagt WebSnex de taal. De keuze geldt voor de interface en voor de pdf-rapporten en kan altijd worden gewijzigd op het tabblad Algemeen van de configuratie.

![Taalkeuze bij de eerste start](../img/nl/01_lingua.png)

Daarna verschijnt de disclaimer in de gekozen taal. Lees hem helemaal: met «Ik accepteer» (1) start het programma en wordt de geaccepteerde versie in `config.json` genoteerd; met «Ik weiger» (2) wordt het programma afgesloten. Als de tekst in een toekomstige versie verandert, wordt het opnieuw gevraagd. De tekst is later terug te lezen met de knop «Disclaimer» op het tabblad Algemeen.

![Disclaimer](../img/nl/02_disclaimer.png)

## 2. Het hoofdvenster

![Het hoofdvenster](../img/nl/03_principale.png)

Het hoofdvenster heeft drie delen: de kolom met bedieningselementen links, het werkgebied in het midden en een statusbalk onderaan.

**Werk** (linksboven):

- (1) «Zaken»: de lijst van zaken, met de knoppen om ze te openen, in te zien, te controleren, te verzegelen, te archiveren en te exporteren.
- (2) «Huidige zaak»: de gegevens van de huidige zaak en het starten van een nieuwe sessie in de forensische browser.
- (3) «Instellingen»: de tabbladen met instellingen (hoofdstuk 3).

**Hulpmiddelen**:

- (4) «Instellingen opslaan»: schrijft de instellingen naar `config.json`. Ze worden ook opgeslagen bij het starten van elke sessie en bij het afsluiten van het programma.
- (5) «Map met zaken openen»: opent de map van de zaken in Verkenner.
- (6) «Handleiding»: opent deze handleiding in een venster, met de inhoudsopgave en zoeken (Ctrl+F).

**Controles**:

- (7) «Tijd vergelijken met NTP»: vergelijkt de klok van de pc met de NTP-server uit het tabblad Tijd en handtekening en toont het verschil.
- (8) «Status van onderdelen bijwerken»: zoekt opnieuw naar Firefox en de andere onderdelen (handig na een download).

**Status** (9): vijf indicatoren tonen of alles klaar is. *GECKO* is de gevonden Firefox-versie, *KANAAL* het releasekanaal (ESR wordt aanbevolen voor reproduceerbare vastleggingen), *NETWERK* de netwerkuitgang van de forensische browser, *TIJD* het verschil van de klok ten opzichte van NTP, *SCHIJF* of de map van de zaken beschrijfbaar is. Groen = in orde, geel = controleren, rood = herstellen.

In de kop toont het vak (10) het nummer van de huidige zaak en rechts (11) de toestand van de forensische browser (gestopt, wordt gestart, vastlegging bezig, wordt gesloten). De balk onderaan (12) toont het resultaat van de laatste handeling; rechts staan het besturingssysteem en de contactgegevens van de auteur.

De configuratietabbladen en de huidige zaak tonen ook vijf overzichtskaders: zaak, operator, engine (Firefox-versie), netwerkuitgang en klok. Wat nog ontbreekt, staat in het geel.

## 3. De configuratie

Klik op (3) «Instellingen» en kies een tabblad. Hieronder wordt elk tabblad met al zijn onderdelen beschreven. Het voorbeeld in deze handleiding gebruikt: logo en kop van de organisatie, handtekening van het manifest **uitgeschakeld** (geen certificaat geladen), HAR-archief en video **uitgeschakeld**, al het andere volgens de standaardinstellingen.

### 3.1 Algemeen

![Tabblad Algemeen](../img/nl/04_generale.png)

Kader **Kop van de rapporten**: het logo en drie regels van het bedrijf, de instantie of de afdeling van de operator. Ze verschijnen groot op het voorblad van de pdf-rapporten en klein in de kop van elke pagina.

- (1) Het tabblad Algemeen.
- (2) Logo: het pad van het logo. Kies het met (3) «Bladeren…» (PNG of JPG; transparante achtergrond aanbevolen). Het bestand wordt gekopieerd naar de map `branding` van het programma en de vingerafdruk wordt in het rapport genoteerd. In het voorbeeld is dat het logo van OSInt Info.
- (4) Het voorbeeld van het gekozen logo.
- (5) Regel 1, (6) Regel 2, (7) Regel 3: de regels van de kop, bijvoorbeeld instantie, afdeling en vestiging. In het voorbeeld is regel 1 "OSInt Info" en blijven de andere leeg.
- (8) «Logo verwijderen»: haalt het logo uit de rapporten.

Kader **De zaken**: een herinnering aan hoe zaken werken (ze blijven open tot u ze sluit en verzegelt vanaf de pagina Zaken).

Kader **Taal**:

- (9) De taal van de interface en van de pdf-rapporten. De wijziging geldt meteen (het venster wordt in de nieuwe taal opnieuw opgebouwd); al gemaakte rapporten houden hun taal. Tijdens een vastleggingssessie kan de taal niet worden gewijzigd.
- (10) «Disclaimer»: toont opnieuw de disclaimer die bij de eerste start is geaccepteerd.

### 3.2 Bestemming

![Tabblad Bestemming](../img/nl/05_destinazione.png)

- (1) Het tabblad Bestemming.
- (2) Map: waar de zaken worden aangemaakt. Elke zaak heeft een eigen map met het auditlogboek (`audit.jsonl`); daarin heeft elke sessie een map met datum en tijd die nooit opnieuw wordt gebruikt. Leeg = de map `cases` naast het programma.
- (3) «Bladeren…»: kiest een andere locatie (bijvoorbeeld een externe schijf speciaal voor bewijs).

### 3.3 Netwerkpad

![Tabblad Netwerkpad](../img/nl/06_rete.png)

Kader **Waarlangs u naar buiten gaat**: hoe de forensische browser het netwerk op gaat. De proxy geldt alleen voor de forensische browser, niet voor de rest van de pc.

- (1) Het tabblad Netwerkpad.
- (2) **Uitgang**: geen (rechtstreeks), *HTTP*, *SOCKS5* of *Tor*. Met *Tor* gebruikt WebSnex de Tor-dienst die al op de pc draait (SOCKS5 op 127.0.0.1:9050 tenzij anders opgegeven) of start het de Tor die op het tabblad Onderdelen is gedownload en stopt het die aan het einde van de sessie.
- (3) Host en (4) Poort van de proxy (mogen leeg blijven bij Tor).
- (5) SOCKS5: namen worden door de proxy opgezocht (geen DNS-lek): met een SOCKS5-proxy worden ook de namen van de sites door de proxy omgezet, zodat geen enkele DNS-vraag de pc verlaat.
- (6) Gebruikte VPN: vrije tekst (bijvoorbeeld aanbieder en stad) die in het auditlogboek wordt genoteerd. WebSnex beheert de VPN niet: het legt hem vast.
- (7) **DNS**: de DNS-server. systeem gebruikt die van de pc (meestal de router); *Google*, *Cloudflare*, *Quad9* zijn openbare servers; eigen gebruikt de adressen die in (8) zijn ingevuld. De openbare server geldt voor de DNS-opname van de site en voor de pakketkopie; zonder pakketkopie gebruikt de browser DNS-over-HTTPS van dezelfde aanbieder. Met een proxy die de namen omzet, beslist de proxy. De gebruikte server wordt in het auditlogboek genoteerd. In het voorbeeld: *Google*.
- (8) Eigen DNS: een of twee IP-adressen, bij de keuze eigen.

Kader **Momentopname van het netwerk**: vóór het surfen legt WebSnex de toestand van het netwerk op dat moment in de zaak vast.

- (9) Publiek uitgaand IP-adres: het IP-adres waarmee de browser het internet op gaat, gezien door de browser zelf (dus achter dezelfde proxy of VPN).
- (10) IP-dienst: de dienst die het openbare IP-adres teruggeeft (standaard `https://api.ipify.org`).
- (11) IP-adressen van de site (DNS), (12) Houder van het domein (whois), (13) Route naar de site (traceroute): de opnames over de startsite, met vingerafdruk opgeslagen in de map `network` van de sessie. DNS en traceroute vertrekken vanaf de pc: met een actieve proxy worden ze overgeslagen om het echte IP-adres niet prijs te geven.

Kader **Ruw verkeer**:

- (14) Kopie van de pakketten van de forensische browser in pcapng-formaat: naast het HTTP-logboek een kopie van de pakketten van alleen de forensische browser (verkeer van andere programma's komt nooit in het bestand). De opname gebeurt met pktmon, dat in Windows zit, en vereist beheerdersrechten: bij het starten van de sessie vraagt Windows om bevestiging. Uitgeschakeld in het voorbeeld.
- (15) Ook de TLS-sleutels van de sessie opslaan: samen met de pakketkopie de sleutels om het versleutelde verkeer met Wireshark leesbaar te maken.

Daaronder staat of pakketopname op deze pc beschikbaar is.

### 3.4 Bewijs

![Tabblad Bewijs](../img/nl/07_prove.png)

Kader **Wat kan worden vastgelegd**: de knoppen die in het sessievenster beschikbaar zijn. Elk bestand wordt met zijn vingerafdruk verzegeld op het moment dat het ontstaat.

- (1) Het tabblad Bewijs.
- (2) Schermafbeelding van het zichtbare gebied (PNG): het deel van de pagina dat in het browservenster zichtbaar is.
- (3) Schermafbeelding van de hele pagina (PNG): de hele pagina, van boven tot onder.
- (4) Paginabroncode zoals die in de browser is (DOM): de HTML-code van de pagina zoals de browser die heeft opgebouwd.
- (5) Een automatische schermafbeelding bij elke geladen pagina: een automatische schermafbeelding van elke nieuwe pagina.

Kader **Doorlopende registratie**: wat tijdens de hele sessie automatisch wordt vastgelegd.

- (6) Broncode en hash van elke geladen pagina.
- (7) Gedownloade bestanden in de sessiemap, met hash.
- (8) HTTP-logboek: elk verzoek en antwoord, met headers en tijden (`network/http-log.jsonl`).
- (9) HAR 1.2-archief, met de antwoordinhoud: wordt bij het sluiten gemaakt uit het HTTP-logboek. **Uitgeschakeld** in het voorbeeld.
- (10) Film van de sessie (browservenster): filmt alleen het venster van de forensische browser, ook als het door andere vensters wordt bedekt. **Uitgeschakeld** in het voorbeeld.
- (11) Beelden/s: beelden per seconde van de video (1 tot 30, 10-15 aanbevolen).

### 3.5 Zegels

![Tabblad Zegels](../img/nl/08_sigilli.png)

- (1) Het tabblad Zegels.
- (2) SHA-256 wordt altijd over elk bewijsstuk berekend.
- (3) SHA-1 toevoegen en (4) MD5 toevoegen: extra vingerafdrukken voor laboratoria die ze nog vragen (op zichzelf volstaan ze niet meer).
- (5) Met hashes geketend auditlogboek: elke regel van het logboek bevat de vingerafdruk van de vorige; een regel verwijderen of wijzigen breekt de keten.
- (6) Manifest met hashes bij het sluiten (manifest.json + .sha256): bij het sluiten van de sessie de lijst van al haar bestanden met vingerafdruk. Tijdstempel en handtekening gelden voor dit bestand.

### 3.6 Tijd en handtekening

![Tabblad Tijd en handtekening](../img/nl/09_tempo_firma.png)

Kader **Betrouwbare tijd**:

- (1) Het tabblad Tijd en handtekening.
- (2) Klok van de pc vergelijken met NTP: bij het openen van elke vastlegging wordt de klok van de pc vergeleken met een NTP-server en wordt het verschil genoteerd. Tijden worden altijd in UTC en in lokale tijd geschreven.
- (3) NTP-server (standaard `pool.ntp.org`) en (4) het resultaat van de laatste vergelijking.

Kader **Tijdstempel en handtekening**:

- (5) RFC 3161-tijdstempel op het manifest: een TSA (tijdstempeldienst) bevestigt dat het manifest op dat tijdstip bestond. Het bestand `manifest.json.tsr` wordt gemaakt en meteen gecontroleerd. Alleen de vingerafdruk van het manifest gaat naar de TSA, vanaf de pc en niet via de proxy van de browser.
- (6) TSA-dienst: het adres van de hoofd-TSA (standaard `https://freetsa.org/tsr`).
- (7) Reserve-TSA: andere TSA's, gescheiden door spaties, die op volgorde worden geprobeerd als de hoofd-TSA niet antwoordt. Als geen enkele antwoordt, kan het tijdstempel later worden aangevraagd vanaf de pagina Zaken («Ontbrekende tijdstempel») en wordt het bij het sluiten van de zaak opnieuw geprobeerd.
- (8) Handtekening van het manifest (losse CMS / PKCS#7): ondertekent het manifest met het certificaat van de operator (`manifest.json.p7s`). **Uitgeschakeld** in het voorbeeld: er is geen certificaat geladen.
- (9) Certificaat: het .p12- / .pfx-bestand van de operator. Het wachtwoord wordt bij elke sessie gevraagd en nooit opgeslagen.
- (10) «TSA testen»: vraagt een testtijdstempel aan elke opgegeven TSA en toont welke antwoorden.
- (11) «Certificaat testen…»: opent het certificaat met het wachtwoord en toont houder, uitgever en vervaldatum.
- (12) Het resultaat van de tests. In het voorbeeld hebben alle TSA's geantwoord (✔).

Als de handtekening is ingeschakeld maar het certificaat bij het starten van de sessie niet opengaat, biedt WebSnex aan **zonder handtekening** verder te gaan: de keuze wordt genoteerd en de rapporten vermelden de sessie als "niet ondertekend op keuze van de operator".

### 3.7 Browser

![Tabblad Browser](../img/nl/10_browser.png)

Kader **Gecko-engine**:

- (1) Het tabblad Browser.
- (2) **firefox.exe**: de Firefox die wordt gebruikt. Leeg = de draagbare Firefox ESR die op het tabblad Onderdelen is gedownload; anders de op de pc geïnstalleerde.
- (3) Versie, build en herkomst van de gevonden Firefox (groen = ESR).

Kader **Geïsoleerd profiel**: de forensische browser raakt uw eigen Firefox nooit aan. Hij start met een leeg profiel, zonder geschiedenis, cookies, extensies, telemetrie of updates.

- (4) Profiel: wegwerp (bij het sluiten verwijderd) of bewaren in de zaak (als cookies en cache van de sessie nodig zijn).
- (5) Geen schijfcache.
- (6) Talen: de voorkeurstalen die naar de sites worden gestuurd (header Accept-Language).
- (7) Breedte en (8) Hoogte van het venster van de forensische browser, in pixels.

### 3.8 Onderdelen

![Tabblad Onderdelen](../img/nl/11_componenti.png)

- (1) Het tabblad Onderdelen.
- (2) **Draagbare Firefox ESR**: versie, map, downloaddatum en SHA-512-vingerafdruk van de engine van de forensische browser. Hij wordt van Mozilla gedownload naar de map `tools`, vergeleken met de vingerafdruk die Mozilla publiceert en uitgepakt zonder iets te installeren. Hij blijft op de gedownloade versie.
- (3) «Downloaden / bijwerken» downloadt of werkt het onderdeel bij; «Verwijderen» verwijdert het; (4) «Map tools openen» opent de map met onderdelen.
- (5) **pktmon**: de pakketopname die in Windows 10 (2004 en later) en Windows 11 zit. Geen stuurprogramma's te installeren.
- (6) **Wireshark** (optioneel): om de pcapng-opnames te lezen. Wordt gedownload, gecontroleerd met de gepubliceerde SHA-256-vingerafdruk en zonder installatie uitgepakt in `tools`.
- (7) **Tor · Expert Bundle**: nodig voor de uitgang *Tor* als Tor nog niet op de pc draait. Wordt gedownload van dist.torproject.org, gecontroleerd en uitgepakt in `tools/tor`.

![Tabblad Onderdelen, onderste deel](../img/nl/11b_componenti_basso.png)

Onderaan het tabblad: de toestand van Tor (1) met de knoppen (2) en de herinnering (3) **Alles in één map**: WebSnex installeert niets in het systeem en de map kan naar een andere pc of een USB-stick worden gekopieerd.

### 3.9 De configuratie opslaan

![Configuratie opgeslagen](../img/nl/12_salvata.png)

Klik op (1) «Instellingen opslaan»: de balk onderaan (2) bevestigt het opslaan.

## 4. Volledig voorbeeld: vastlegging van www.bbc.com

Het volledige traject: nieuwe zaak, sessie in de forensische browser op https://www.bbc.com/, schermafbeelding van de hele pagina, sluiten en verzegelen van de sessie, controle, sluiten en verzegelen van de zaak, archivering.

### 4.1 Nieuwe zaak

![Pagina Zaken, nog leeg](../img/nl/13_casi_vuoto.png)

Open de pagina «Zaken» vanuit het menu links en klik op (1) «Nieuwe zaak». Het filter (2) toont alle zaken, alleen de open zaken, alleen de verzegelde of het archief; (3) toont de gebruikte map.

WebSnex gaat naar de pagina Huidige zaak met lege velden.

![Gegevens van de zaak en de operator](../img/nl/14_caso_compilato.png)

Kader **De zaak**: deze gegevens identificeren de zaak, geven de map haar naam en worden bij elke sessie in het auditlogboek herhaald. Na de eerste sessie kunnen ze niet meer worden gewijzigd. Velden met * zijn verplicht.

- (1) Nummer *: nummer van de procedure of het dossier (in het voorbeeld DEMO-001/2026).
- (2) Onderwerp *: waar het om gaat.
- (3) Bevolen door: gerechtelijke autoriteit of opdrachtgever.
- (4) Opdracht: akte en datum van de opdracht of de machtiging.
- (5) Partijen: betrokken personen.
- (6) Opmerkingen: gestelde vraag, verwijzingen.

Kader **Wie werkt**: de persoon die achter de browser zit. Elke regel van het logboek draagt de naam, samen met de naam van de pc en de Windows-gebruiker.

- (7) Operator *: voor- en achternaam.
- (8) Functie, (9) Personeelsnummer, (10) Instantie / kantoor, (11) Contact.

Klik daarna op (12) «Zaak met deze gegevens aanmaken». U kunt ook meteen op (13) «Nieuwe sessie in de browser starten» klikken: de zaak wordt aangemaakt met de ingevulde gegevens. (14) «PDF-rapport van de zaak» maakt op elk moment het pdf-rapport van de zaak met al haar sessies.

### 4.2 De zaak is aangemaakt

![Zaak aangemaakt](../img/nl/15_caso_creato.png)

De zaak wordt de huidige zaak: het nummer verschijnt in het vak (2) van de kop en de balk onderaan (3) bevestigt de aangemaakte map. De knop (1) «Nieuwe sessie in de browser starten» knippert: dat is de volgende stap.

### 4.3 Nieuwe sessie

![Venster Nieuwe sessie](../img/nl/16_nuova_sessione.png)

Bij een klik op «Nieuwe sessie in de browser starten» vraagt WebSnex:

- (1) Plaats *: waar de sessie plaatsvindt (in het voorbeeld "Verona (demo)").
- (2) Aanwezigen: andere aanwezigen (leeg = niemand).
- (3) Te openen adres *: de pagina waarmee de forensische browser start, hier `https://www.bbc.com/`. Alleen correcte http://- en https://-adressen worden geaccepteerd.

Alles wordt genoteerd in het auditlogboek, het manifest en het rapport. Klik op (4) «Browser openen» (of (5) Annuleren).

Als de handtekening van het manifest is ingeschakeld, vraagt WebSnex nu het wachtwoord van het certificaat. Als de pakketkopie is ingeschakeld, vraagt Windows om de beheerdersrechten voor pktmon te bevestigen.

### 4.4 Het sessievenster en de forensische browser

Voordat de pagina wordt geopend, controleert WebSnex de tijd met NTP, noteert het het openbare uitgangs-IP en maakt het de opnames over de site (DNS, whois, traceroute). Daarna gaan twee vensters open: de forensische browser en ernaast het bedieningsvenster van de sessie.

![Het sessievenster](../img/nl/17_sessione_avviata.png)

Bovenaan de huidige zaak, goed zichtbaar, met plaats en operator. Daarna:

- (1) De toestand van de sessie: *bezig*, wordt gesloten, *verzegeld*.
- (2) Vastgelegd bewijs, (3) HTTP-verzoeken, (4) Duur: de tellers van de sessie.
- (5) Adres en (6) «Openen»: openen een ander adres in de forensische browser (ook met Enter). U kunt ook rechtstreeks in de browser surfen.
- (7) «Zichtbare momentopname», (8) «Momentopname hele pagina», (9) «Paginabroncode»: leggen het betreffende bewijsstuk van de geopende pagina vast.
- (10) «Notitie» met de tekst uit (11): een notitie van de operator in het auditlogboek (ook met Enter).
- (12) «Video van de pagina vastleggen»: legt de video op de pagina vast (het originele bestand als dat kan, anders een opname).
- (13) «Sessie sluiten en verzegelen» en (14) «Map openen» (de map van de sessie).
- (15) Auditlogboek: de handelingen van de sessie terwijl ze gebeuren. De schakelaar Altijd op voorgrond houdt het venster boven de andere.

![De forensische browser op www.bbc.com](../img/nl/18_browser_bbc.png)

De forensische browser is een gewone Firefox met een geïsoleerd profiel. Bij het openen toont de site het verzoek om toestemming voor cookies: de operator beslist hoe te antwoorden, zoals elke gebruiker zou doen (in het voorbeeld wordt "I do not agree" gekozen). Elke geladen pagina wordt met broncode en vingerafdruk genoteerd.

![De pagina klaar voor de vastlegging](../img/nl/18b_browser_bbc_pronto.png)

### 4.5 Schermafbeelding van de hele pagina

![Vastlegging van de hele pagina bezig](../img/nl/19_pagina_intera_in_corso.png)

Klik op (1) «Momentopname hele pagina». De rode melding (2) verschijnt: de pagina scrolt vanzelf naar beneden en wordt tot één afbeelding samengevoegd. Gebruik de browser pas als het klaar is. Bij pagina's met oneindig scrollen (sociale media) wordt alleen de al geladen inhoud vastgelegd: scrol de pagina eerst zo ver als nodig.

![Schermafbeelding vastgelegd](../img/nl/20_pagina_intera_fatta.png)

Aan het einde stijgt de teller (1) en vermeldt het logboek (2) het bestand `screenshots/…_pagina.png` met zijn SHA-256-vingerafdruk.

### 4.6 De sessie sluiten en verzegelen

Klik op «Sessie sluiten en verzegelen». WebSnex sluit de browser, schrijft het manifest met de vingerafdruk van elk bestand van de sessie, vraagt het tijdstempel aan (en de handtekening, als die is ingeschakeld), controleert alles en noteert het sluiten in het logboek.

![Sessie verzegeld](../img/nl/21_sessione_sigillata.png)

De toestand (1) wordt *verzegeld*. (2) «PDF-rapport» maakt het pdf-rapport van de zaak, (3) «Map openen» opent de map van de sessie; het logboek (4) toont het resultaat van tijdstempel en verzegeling. Het sessievenster kan nu worden gesloten.

### 4.7 De zaak controleren en inzien

![De zaak op de pagina Zaken](../img/nl/22_casi_aperto.png)

Selecteer op de pagina Zaken de zaak in de lijst (1): rechts (2) de details. De knoppen:

- (3) «Nieuwe zaak».
- (4) «Zaak openen en voortzetten»: de zaak wordt de huidige zaak om sessies toe te voegen.
- (5) «Inzien (alleen-lezen)»: sessies, bewijsstukken en logboeken van de zaak, zonder ze te kunnen wijzigen.
- (6) «Map openen»: de map van de zaak.
- (7) «Logboeken van de zaak controleren»: herberekent de keten van het auditlogboek, de manifesten van elke sessie en, als die er is, de verzegeling.
- (8) «Zegel controleren»: bij een verzegelde zaak controleert het elk bestand opnieuw tegen `seal.json`.
- (9) «Ontbrekende tijdstempel»: vraagt het tijdstempel aan voor gesloten sessies die het niet kregen (TSA onbereikbaar bij het sluiten).
- (10) «Archiveren (zip + hash)…» en (11) «Exporteren (zip + hash)…»: voor verzegelde zaken (paragrafen 4.9 en 6).
- (12) «Zaak verwijderen…»: verwijdert een open zaak definitief; het verwijderen blijft genoteerd in het zakenregister.
- (13) «Zaak sluiten en verzegelen…».

![Logboeken gecontroleerd](../img/nl/23_registri_controllati.png)

Na (1) «Logboeken van de zaak controleren» toont de balk (2) het resultaat: groen als alles intact is. Een klik op de balk opent de details van de controle.

![Inzage alleen-lezen](../img/nl/24_consultazione.png)

«Inzien (alleen-lezen)» opent de zaak in een apart venster: (1) de sessies, de gegevens van de zaak en het auditlogboek; (2) de inhoud van het gekozen onderdeel, met tijd, soort en bestand; (3) de gegevens van het gekozen bestand (pad, grootte, genoteerde vingerafdruk, gebeurtenis in het logboek) en daaronder het voorbeeld met het resultaat van de controle van de vingerafdruk. (4) «Een kopie openen met het standaardprogramma» opent een kopie van het bestand (het origineel wordt nooit gewijzigd); (5) «Logboek controleren» herberekent de keten van het auditlogboek.

### 4.8 De zaak sluiten en verzegelen

Als de vastleggingen klaar zijn, selecteert u de zaak en klikt u op «Zaak sluiten en verzegelen…».

![Bevestiging van de verzegeling](../img/nl/25_conferma_sigillo.png)

Het bevestigingsvenster legt uit wat er gebeurt: WebSnex controleert het auditlogboek en de vingerafdrukken van alle sessies, maakt in de map `reports` de definitieve pdf-rapporten (een voor de zaak en een per sessie), schrijft `seal.json` met de vingerafdruk van elk bestand en noteert de verzegeling in het logboek. Daarna worden de bestanden alleen-lezen en accepteert de zaak geen sessies meer. Klik op (1) Zaak verzegelen (of (2) Annuleren om te annuleren).

Met het tijdstempel ingeschakeld (tabblad Tijd en handtekening) vraagt WebSnex ook een RFC 3161-tijdstempel op `seal.json` aan (`seal.json.tsr`): de datum van de verzegeling, en daarmee de rapporten, het auditlogboek en de vingerafdruk van elk bestand, wordt door de TSA gecertificeerd en is ook zonder netwerk te controleren. Als geen TSA antwoordt, wordt de zaak toch verzegeld en vermeldt het logboek dat.

![Zaak verzegeld](../img/nl/26_caso_sigillato.png)

De zaak staat als VERZEGELD in de lijst (1), met de details (2). De knoppen (3) «Zegel controleren» en (4) «Archiveren (zip + hash)…» zijn nu actief; de statusregel (5) toont de vingerafdruk van `seal.json` en de map met rapporten.

![Controle van de verzegeling](../img/nl/27_verifica_sigillo.png)

«Zegel controleren» controleert elk bestand van de zaak opnieuw tegen `seal.json` en toont het resultaat.

### 4.9 De zaak archiveren

Selecteer de verzegelde zaak en klik op «Archiveren (zip + hash)…».

![Bevestiging van de archivering](../img/nl/28_conferma_archivio.png)

De zaak wordt gecontroleerd (verzegeling en vingerafdrukken), in een zip gecomprimeerd, bestand voor bestand opnieuw gelezen tegen `seal.json` en verplaatst naar het zakenarchief (`cases\_archivio`) met haar SHA-256-vingerafdruk en een fiche met de basisgegevens. Klik op (1) Archiveren.

![Zaak gearchiveerd](../img/nl/29_archiviato.png)

De statusregel (1) toont de gemaakte zip en de vingerafdruk. De zaak verdwijnt uit de lijst van open en verzegelde zaken.

![Het filter Archief](../img/nl/30_archivio.png)

Met het filter (1) Archief toont de lijst (2) de gearchiveerde zaken en (3) hun details. Van hieruit: (4) «Inzien (alleen-lezen)» opent een kopie uitgepakt uit de gecontroleerde zip, (5) «Zip controleren» controleert het archief opnieuw, (6) «Exporteren (zip + hash)…» kopieert de zip naar een map naar keuze (bijvoorbeeld een drager om af te geven) met de vingerafdruk en een pdf-verklaring.

De demovastlegging is klaar.

## 5. Wat de zaakmap bevat

```
cases\
  DEMO-001-2026\                    de zaak
    case.json                       gegevens van de zaak
    audit.jsonl                     met hashes geketend auditlogboek
    20261213-191521\                een sessie (datum en tijd van openen)
      screenshots\                  schermafbeeldingen (…_visibile.png, …_pagina.png)
      html\                         broncode van de pagina's (DOM)
      network\                      HTTP-logboek, DNS, whois, traceroute (pcapng en HAR indien ingeschakeld)
      downloads\                    gedownloade bestanden
      video\                        video van de sessie, indien ingeschakeld
      manifest.json                 vingerafdrukken van alle bestanden van de sessie
      manifest.json.sha256
      manifest.json.tsr             tijdstempel RFC 3161
      manifest.json.p7s             handtekening van de operator, indien ingeschakeld
      tool-actions.jsonl            acties van WebSnex in de browser (opdrachten, scripts, tijden)
    reports\                        definitieve pdf-rapporten (zaak en sessies), met .sha256
    seal.json, .sha256, .tsr        verzegeling van de zaak
  _archivio\DEMO-001-2026\          na archivering: zip, vingerafdruk en fiche
  _registro-casi.jsonl              register van verwijderingen, archiveringen, exports
```

Elke regel van `audit.jsonl` bevat de UTC- en lokale tijd, de sessie, de operator, de naam van de pc, de Windows-gebruiker, een leesbare beschrijving van de handeling en de vingerafdruk van de vorige regel. De pdf-rapporten bevatten de gegevens van de zaak, de operator, de gebruikte configuratie, de netwerkopnames, de lijst van bewijsstukken met vingerafdrukken, het volledige auditlogboek en het resultaat van tijdstempel en handtekening.

Het schema vat samen hoe het bewijs wordt beschermd, van de acquisitie tot de controle door wie de zaak ontvangt:

![Hoe WebSnex het bewijs beschermt](../img/nl/31_schema_protezione.png)

## 6. Wat WebSnex op de doelpagina doet

Webbewijs houdt stand als te onderscheiden is wat op de site stond en wat het programma deed. WebSnex legt dat op drie manieren vast: deze paragraaf somt alles op wat het doet; elke sessie bevat `tool-actions.jsonl`, met elke opdracht aan de browser (tijd tot op de milliseconde, tabblad, actie, SHA-256-hash en volledige tekst van elk script dat in de pagina is uitgevoerd); in de HAR zegt elk verzoek waar het vandaan komt. Het bestand komt in het sessiemanifest, wordt dus samen met het overige bewijs ondertekend en van een tijdstempel voorzien, en het sessierapport vat het samen in het hoofdstuk „Voetafdruk van het programma”.

**Op de bezochte pagina**

| Actie | Wanneer | Effect op de pagina |
|---|---|---|
| Lezen van adres, titel en tabblad op de voorgrond | bij elke vastlegging en elke paginalading | geen: leest `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Broncode van de pagina | op verzoek en, indien ingeschakeld, bij elke paginalading | geen: leest de DOM (`outerHTML`) |
| Schermafbeelding van het zichtbare deel | op verzoek en, indien ingeschakeld, bij elke paginalading | geen: de browser maakt de afbeelding, geen script in de pagina |
| Schermafbeelding van de hele pagina | op verzoek | **tijdelijk**, zie hieronder |
| Openen van een adres | startadres of een adres getypt in het sessievenster | navigatie, zoals een door de gebruiker getypt adres |
| Video-opname | op verzoek | **tijdelijk**, zie hieronder |

*Hele pagina.* De pagina scrolt van boven tot het einde van de al geladen inhoud, één scherm tegelijk, met 600 ms wachttijd en tot 2,5 s voor zichtbare afbeeldingen. „Sticky”-elementen worden statisch en „fixed”-elementen (balken, chats, banners) worden vanaf het tweede scherm verborgen, met inline-stijlen. Aan het eind worden stijlen en scrollpositie hersteld; het aantal aangeraakte elementen staat in het auditlogboek en in het rapport. Scrollen kan de site meer inhoud laten laden (afbeeldingen die laden zodra ze zichtbaar worden, oneindig scrollen): dat zijn echte verzoeken van de site, veroorzaakt door het scrollen, en in de HAR dragen ze `during_tool_action`.

*Video.* WebSnex tekent genummerde kaders over de video's zodat de operator kiest welke wordt opgenomen, en haalt ze daarna weg; het laadt de pagina opnieuw, zet de video naar het begin, zet het geluid aan en start hem. De opname (MediaRecorder) draait in een aparte JavaScript-wereld (sandbox) die de scripts van de pagina niet zien. Is het originele bestand bereikbaar, dan wordt het buiten de browser gedownload, via hetzelfde netwerkpad en met de cookies van de sessie.

WebSnex klikt niet, vult geen formulieren in en accepteert geen banners: dat doet de operator in de browser, zoals een gebruiker.

**Wat de site kan merken.** De forensische browser is Firefox ESR met een nieuw profiel: geen geschiedenis, geen eerdere cookies, cache uitgeschakeld indien gekozen, voorkeurstalen en venstergrootte uit de configuratie. Firefox die via WebDriver wordt bestuurd meldt `navigator.webdriver = true`, zoals de W3C-standaard voorschrijft: een site kan dus zien dat de browser geautomatiseerd is. WebSnex verbergt dat niet, omdat het daarvoor de browser zou moeten wijzigen.

**In de HAR** heeft elke regel `_websnex.origin`:

- `page`: verzoek van de bezochte pagina;
- `websnex`: diensttabblad van WebSnex voor de controle van het openbare IP (op de achtergrond geopend en daarna gesloten, niet gekoppeld aan de pagina's van de HAR);
- `browser`: verzoek van Firefox dat niet bij een tabblad hoort.

Daarnaast markeert `initiated_by` de navigaties die via WebSnex zijn aangevraagd (adres van de operator, opnieuw laden voor de video) en `during_tool_action` de verzoeken die startten terwijl een WebSnex-actie de pagina wijzigde.

**Buiten de browser** (niet in de HAR; vastgelegd in `tool-actions.jsonl` en in het auditlogboek):

- NTP naar de gekozen server, voor de tijdcontrole (ook bij het starten van het programma);
- DNS, whois en traceroute van de startsite, indien ingeschakeld (whois gaat via Tor als Tor wordt gebruikt);
- controle van de Tor-uitgang met check.torproject.org;
- RFC 3161-tijdstempel: naar de TSA gaat alleen de hash van het manifest of het zegel, geen inhoud;
- download van het originele videobestand, bij een video-opname.

De componenten (Firefox ESR, Tor, Wireshark) worden alleen gedownload als de operator erom vraagt in het tabblad Onderdelen.

## 7. Goede praktijken en veelvoorkomende problemen

- **Firefox ESR**: download voor reproduceerbare vastleggingen Firefox ESR op het tabblad Onderdelen: de versie blijft vast en wordt in het logboek genoteerd.
- **Tijd van de pc**: als de indicator *TIJD* geel of rood is, corrigeer dan de Windows-klok voordat u vastlegt.
- **Banners en aanmeldverzoeken**: antwoord in de forensische browser zoals een gebruiker zou doen; de gemaakte keuzes blijven in het HTTP-logboek en in de broncode.
- **Pagina's met oneindig scrollen**: scrol vóór de schermafbeelding van de hele pagina zo ver als nodig.
- **TSA onbereikbaar**: de sessie wordt toch gesloten; vraag het tijdstempel later aan met «Ontbrekende tijdstempel».
- **Taal**: kan alleen worden gewijzigd als de forensische browser gesloten is.
- **Export**: gebruik om een zaak af te geven «Exporteren (zip + hash)…»: de zip gaat vergezeld van zijn vingerafdruk en een pdf-verklaring.
- **Controle van een ontvangen zaak**: de ontvanger opent het tabblad Zaken, drukt op «Ontvangen zaak controleren…» en kiest de zip (met de `.sha256` en de pdf-verklaring ernaast). Zonder netwerk controleert WebSnex de vingerafdruk van de zip en vergelijkt die met de verklaring, daarna `seal.json`, de keten van het auditlogboek, de vingerafdruk van elk bestand, de sessiemanifesten met handtekening en RFC 3161-tijdstempel, en koppelt de certificaten aan de vertrouwde basiscertificaten van Windows of aan de map `trust` naast het programma (waar u bijvoorbeeld het basiscertificaat van de TSA kunt toevoegen). Het resultaat is groen of rood, met details; de intrekking van certificaten (CRL/OCSP) kan zonder netwerk niet worden gecontroleerd.
- **Draagbaarheid**: kopieer de hele programmamap; de zaken volgen de locatie die bij Bestemming is opgegeven.
