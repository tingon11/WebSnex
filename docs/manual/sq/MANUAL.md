# Manuali i WebSnex

WebSnex i merr faqet e internetit si prova. Hap një shfletues forenzik të izoluar (Firefox ESR i drejtuar përmes WebDriver BiDi), fikson provat që zgjedh operatori (pamje ekrani, kodin burimor të faqeve, regjistrin e rrjetit, skedarët e shkarkuar), shënon çdo veprim në një regjistër auditimi të lidhur me zinxhir hash-esh dhe mbyll çdo seancë me një manifest gjurmësh, një vulë kohore të kualifikuar dhe, nëse dëshironi, nënshkrimin e operatorit. Çështjet mbyllen me një vulë dhe raportet PDF përfundimtare dhe arkivohen në një zip të verifikuar.

Ky manual përshkruan çdo ekran dhe çdo cilësim, pastaj ndjek hap pas hapi një marrje të plotë të faqes https://www.bbc.com/.

> Imazhet tregojnë një **çështje demonstruese** (DEMO-001/2026, "Operator Demo", dosja `C:\WebSnex-Demo`): të dhënat janë të sajuara dhe shërbejnë vetëm si shembull. Numrat e kuq në imazhe përputhen me numrat në kllapa në tekst, për shembull (3).

## Përmbajtja

1. [Nisja e parë: gjuha dhe mohimi i përgjegjësisë](#1-nisja-e-parë-gjuha-dhe-mohimi-i-përgjegjësisë)
2. [Dritarja kryesore](#2-dritarja-kryesore)
3. [Konfigurimi](#3-konfigurimi)
4. [Shembull i plotë: marrja e www.bbc.com](#4-shembull-i-plotë-marrja-e-wwwbbccom)
5. [Çfarë përmban dosja e çështjes](#5-çfarë-përmban-dosja-e-çështjes)
6. [Çfarë bën WebSnex në faqe](#6-çfarë-bën-websnex-në-faqe)
7. [Praktika të mira dhe probleme të shpeshta](#7-praktika-të-mira-dhe-probleme-të-shpeshta)

## 1. Nisja e parë: gjuha dhe mohimi i përgjegjësisë

WebSnex është portativ: nuk instalohet. Nisni `WebSnex.exe` (ose, nga kodi burimor, `python gui.py`) nga dosja e tij, edhe nga një USB. Konfigurimi, komponentët e shkarkuar, skedarët e përkohshëm dhe çështjet mbeten në dosjen e programit.

Në nisjen e parë, WebSnex pyet për gjuhën. Zgjedhja vlen për ndërfaqen dhe për raportet PDF dhe mund të ndryshohet në çdo kohë te skeda Të përgjithshme e konfigurimit.

![Zgjedhja e gjuhës në nisjen e parë](../img/sq/01_lingua.png)

Pastaj shfaqet mohimi i përgjegjësisë në gjuhën e zgjedhur. Lexojeni deri në fund: me «Pranoj» (1) programi niset dhe versioni i pranuar shënohet në `config.json`; me «Refuzoj» (2) programi mbyllet. Nëse teksti ndryshon në një version të ardhshëm, do t'ju pyesë përsëri. Teksti mund të lexohet sërish me butonin «Mohim përgjegjësie» te skeda Të përgjithshme.

![Mohimi i përgjegjësisë](../img/sq/02_disclaimer.png)

## 2. Dritarja kryesore

![Dritarja kryesore](../img/sq/03_principale.png)

Dritarja kryesore ka tri pjesë: kolonën e komandave majtas, zonën e punës në qendër dhe një shirit gjendjeje poshtë.

**Puna** (lart majtas):

- (1) «Çështjet»: lista e çështjeve, me komandat për t'i hapur, shqyrtuar, kontrolluar, vulosur, arkivuar dhe eksportuar.
- (2) «Çështja aktuale»: të dhënat e çështjes aktuale dhe nisja e një seance të re në shfletuesin forenzik.
- (3) «Konfigurimi»: skedat e cilësimeve (kapitulli 3).

**Mjetet**:

- (4) «Ruaj konfigurimin»: shkruan cilësimet në `config.json`. Ato ruhen gjithashtu në nisjen e çdo seance dhe në mbylljen e programit.
- (5) «Hap dosjen e çështjeve»: hap dosjen e çështjeve në Eksploruesin e skedarëve.
- (6) «Manuali»: hap këtë manual në një dritare, me listën e kapitujve dhe kërkimin (Ctrl+F).

**Verifikimet**:

- (7) «Krahaso orën me NTP»: krahason orën e kompjuterit me serverin NTP të skedës Ora dhe nënshkrimi dhe tregon diferencën.
- (8) «Përditëso gjendjen e komponentëve»: kërkon sërish Firefox-in dhe komponentët e tjerë (e dobishme pas një shkarkimi).

**Gjendja** (9): pesë tregues tregojnë nëse gjithçka është gati. *GECKO* është versioni i Firefox-it i gjetur, *KANALI* kanali i tij i shpërndarjes (për marrje të përsëritshme rekomandohet ESR), *RRJETI* dalja në rrjet e shfletuesit forenzik, *ORA* diferenca e orës ndaj NTP, *DISKU* nëse dosja e çështjeve është e shkrueshme. E gjelbër = në rregull, e verdhë = për t'u kontrolluar, e kuqe = për t'u korrigjuar.

Në krye, kutia (10) tregon numrin e çështjes aktuale dhe djathtas (11) gjendjen e shfletuesit forenzik (i ndalur, po niset, marrje në vazhdim, po mbyllet). Shiriti poshtë (12) tregon rezultatin e veprimit të fundit; djathtas janë sistemi operativ dhe kontaktet e autorit.

Skedat e konfigurimit dhe çështja aktuale tregojnë gjithashtu pesë korniza përmbledhëse: çështja, operatori, motori (versioni i Firefox-it), dalja në rrjet dhe ora. Ajo që mungon ende shfaqet me të verdhë.

## 3. Konfigurimi

Shtypni (3) «Konfigurimi» dhe zgjidhni një skedë. Më poshtë përshkruhet çdo skedë me të gjithë elementet e saj. Shembulli i këtij manuali përdor: logon dhe kokën e organizatës, nënshkrimin e manifestit **të çaktivizuar** (pa certifikatë të ngarkuar), arkivin HAR dhe videon **të çaktivizuara**, gjithçka tjetër sipas cilësimeve të paracaktuara.

### 3.1 Të përgjithshme

![Skeda Të përgjithshme](../img/sq/04_generale.png)

Korniza **Koka e raporteve**: logoja dhe tri rreshta të kompanisë, institucionit ose njësisë së operatorit. Ato shfaqen të mëdha në kopertinën e raporteve PDF dhe të vogla në kokën e çdo faqeje.

- (1) Skeda Të përgjithshme.
- (2) Logoja: shtegu i logos. Zgjidhet me (3) «Shfleto…» (PNG ose JPG; rekomandohet sfond transparent). Skedari kopjohet në dosjen `branding` të programit dhe gjurma e tij shënohet në raport. Në shembull është logoja e OSInt Info.
- (4) Pamja paraprake e logos së zgjedhur.
- (5) Rreshti 1, (6) Rreshti 2, (7) Rreshti 3: rreshtat e kokës, për shembull institucioni, njësia dhe selia. Në shembull rreshti 1 është "OSInt Info" dhe të tjerët mbeten bosh.
- (8) «Hiq logon»: heq logon nga raportet.

Korniza **Çështjet**: një kujtesë se si funksionojnë çështjet (mbeten të hapura derisa t'i mbyllni dhe t'i vulosni nga faqja Çështjet).

Korniza **Gjuha**:

- (9) Gjuha e ndërfaqes dhe e raporteve PDF. Ndryshimi vlen menjëherë (dritarja rindërtohet në gjuhën e re); raportet e krijuara më parë ruajnë gjuhën e tyre. Gjatë një seance marrjeje gjuha nuk mund të ndryshohet.
- (10) «Mohim përgjegjësie»: shfaq sërish mohimin e përgjegjësisë të pranuar në nisjen e parë.

### 3.2 Destinacioni

![Skeda Destinacioni](../img/sq/05_destinazione.png)

- (1) Skeda Destinacioni.
- (2) Dosja: ku krijohen çështjet. Çdo çështje ka dosjen e vet me regjistrin e auditimit (`audit.jsonl`); brenda, çdo seancë ka një dosje me datë dhe orë që nuk ripërdoret kurrë. Bosh = dosja `cases` pranë programit.
- (3) «Shfleto…»: zgjedh një vend tjetër (për shembull një disk të jashtëm të caktuar për provat).

### 3.3 Shtegu i rrjetit

![Skeda Shtegu i rrjetit](../img/sq/06_rete.png)

Korniza **Nga del**: si del në rrjet shfletuesi forenzik. Proxy vlen vetëm për shfletuesin forenzik, jo për pjesën tjetër të kompjuterit.

- (1) Skeda Shtegu i rrjetit.
- (2) **Dalja**: asnjë (drejtpërdrejt), *HTTP*, *SOCKS5* ose *Tor*. Me *Tor*, WebSnex përdor shërbimin Tor që punon tashmë në kompjuter (SOCKS5 në 127.0.0.1:9050 nëse nuk tregohet ndryshe) ose nis Tor-in e shkarkuar te skeda Komponentët dhe e ndal në fund të seancës.
- (3) Host dhe (4) Porta e proxy-t (me Tor mund të mbeten bosh).
- (5) SOCKS5: emrat i zgjidh proxy (pa rrjedhje DNS): me një proxy SOCKS5, edhe emrat e faqeve i zgjidh proxy-ja, kështu që asnjë pyetje DNS nuk del nga kompjuteri.
- (6) VPN në përdorim: tekst i lirë (për shembull ofruesi dhe qyteti) që shënohet në regjistrin e auditimit. WebSnex nuk e menaxhon VPN-në: e regjistron.
- (7) **DNS**: serveri DNS. sistemi përdor atë të kompjuterit (zakonisht ruterin); *Google*, *Cloudflare*, *Quad9* janë serverë publikë; i personalizuar përdor adresat e shkruara në (8). Serveri publik vlen për regjistrimin DNS të faqes dhe për kopjen e paketave; pa kopje paketash, shfletuesi përdor DNS-over-HTTPS të të njëjtit ofrues. Me një proxy që zgjidh emrat, vendos proxy-ja. Serveri i përdorur shënohet në regjistrin e auditimit. Në shembull: *Google*.
- (8) DNS i personalizuar: një ose dy adresa IP, me zgjedhjen i personalizuar.

Korniza **Fotografia e rrjetit**: para shfletimit, WebSnex fikson në çështje gjendjen e rrjetit në atë çast.

- (9) IP publike e daljes: IP-ja me të cilën shfletuesi del në internet, e parë nga vetë shfletuesi (pra pas të njëjtit proxy ose VPN).
- (10) Shërbimi IP: shërbimi që kthen IP-në publike (si parazgjedhje `https://api.ipify.org`).
- (11) Adresat IP të faqes (DNS), (12) Mbajtësi i domenit (whois), (13) Rruga deri te faqja (traceroute): regjistrimet për faqen e nisjes, të ruajtura me gjurmë në dosjen `network` të seancës. DNS dhe traceroute nisen nga kompjuteri: me proxy aktiv anashkalohen për të mos zbuluar IP-në e vërtetë.

Korniza **Trafiku i papërpunuar**:

- (14) Kopja e paketave të shfletuesit forenzik në formatin pcapng: përveç regjistrit HTTP, një kopje e paketave vetëm të shfletuesit forenzik (trafiku i programeve të tjera nuk hyn kurrë në skedar). Kapja bëhet me pktmon, i përfshirë në Windows, dhe kërkon të drejta administratori: në nisjen e seancës Windows kërkon konfirmim. E çaktivizuar në shembull.
- (15) Ruaj edhe çelësat TLS të sesionit: bashkë me kopjen e paketave, çelësat për të lexuar trafikun e enkriptuar me Wireshark.

Poshtë, një rresht tregon nëse kapja e paketave është e disponueshme në këtë kompjuter.

### 3.4 Provat

![Skeda Provat](../img/sq/07_prove.png)

Korniza **Çfarë mund të fiksohet**: butonat e disponueshëm në dritaren e seancës. Çdo skedar vuloset me gjurmën e vet në çastin kur krijohet.

- (1) Skeda Provat.
- (2) Pamje e zonës së dukshme (PNG): pjesa e faqes e dukshme në dritaren e shfletuesit.
- (3) Pamje e faqes së plotë (PNG): e gjithë faqja, nga lart poshtë.
- (4) Kodi burimor i faqes ashtu siç është në shfletues (DOM): kodi HTML i faqes ashtu siç e ka ndërtuar shfletuesi.
- (5) Një pamje automatike në çdo faqe të ngarkuar: një pamje automatike e çdo faqeje të re.

Korniza **Regjistrim i vazhdueshëm**: çfarë regjistrohet automatikisht gjatë gjithë seancës.

- (6) Kodi burimor dhe gjurma e çdo faqeje të ngarkuar.
- (7) Skedarët e shkarkuar në dosjen e sesionit, me gjurmë.
- (8) Regjistri HTTP: çdo kërkesë dhe përgjigje, me kokat dhe oraret (`network/http-log.jsonl`).
- (9) Arkiv HAR 1.2, me përmbajtjet e përgjigjeve: krijohet në mbyllje nga regjistri HTTP. **I çaktivizuar** në shembull.
- (10) Filmimi i sesionit (dritarja e shfletuesit): filmon vetëm dritaren e shfletuesit forenzik, edhe kur mbulohet nga dritare të tjera. **I çaktivizuar** në shembull.
- (11) Kuadro/s: kuadro në sekondë të videos (nga 1 në 30, rekomandohen 10-15).

### 3.5 Vulat

![Skeda Vulat](../img/sq/08_sigilli.png)

- (1) Skeda Vulat.
- (2) SHA-256 llogaritet gjithmonë për çdo provë.
- (3) Shto SHA-1 dhe (4) Shto MD5: gjurmë shtesë për laboratorët që i kërkojnë ende (vetëm ato nuk mjaftojnë më).
- (5) Regjistër auditimi me zinxhir hash-esh: çdo rresht i regjistrit mban gjurmën e rreshtit të mëparshëm; fshirja ose ndryshimi i një rreshti e këput zinxhirin.
- (6) Manifest me gjurmët në mbyllje (manifest.json + .sha256): në mbylljen e seancës, lista e të gjithë skedarëve të saj me gjurmët. Vula kohore dhe nënshkrimi zbatohen mbi këtë skedar.

### 3.6 Koha dhe nënshkrimi

![Skeda Koha dhe nënshkrimi](../img/sq/09_tempo_firma.png)

Korniza **Ora e sigurt**:

- (1) Skeda Ora dhe nënshkrimi.
- (2) Krahaso orën e kompjuterit me NTP: në hapjen e çdo marrjeje, ora e kompjuterit krahasohet me një server NTP dhe diferenca shënohet. Oraret shkruhen gjithmonë në UTC dhe në orën lokale.
- (3) Serveri NTP (si parazgjedhje `pool.ntp.org`) dhe (4) rezultati i krahasimit të fundit.

Korniza **Vula kohore dhe nënshkrimi**:

- (5) Vulë kohore RFC 3161 mbi manifestin: një TSA (autoritet i vulës kohore) vërteton se manifesti ekzistonte në atë orë. Krijohet skedari `manifest.json.tsr` dhe verifikohet menjëherë. Te TSA dërgohet vetëm gjurma e manifestit, nga kompjuteri dhe jo përmes proxy-t të shfletuesit.
- (6) Shërbimi TSA: adresa e TSA-së kryesore (si parazgjedhje `https://freetsa.org/tsr`).
- (7) TSA rezervë: TSA të tjera, të ndara me hapësira, që provohen me radhë nëse kryesorja nuk përgjigjet. Nëse asnjë nuk përgjigjet, vula mund të kërkohet më vonë nga faqja Çështjet («Vulë kohore që mungon») dhe riprovohet në mbylljen e çështjes.
- (8) Nënshkrimi i manifestit (CMS / PKCS#7 i shkëputur): nënshkruan manifestin me certifikatën e operatorit (`manifest.json.p7s`). **I çaktivizuar** në shembull: nuk është ngarkuar asnjë certifikatë.
- (9) Certifikata: skedari .p12 / .pfx i operatorit. Fjalëkalimi kërkohet në çdo seancë dhe nuk ruhet kurrë.
- (10) «Provo TSA-në»: kërkon një vulë provë nga çdo TSA e treguar dhe tregon cilat përgjigjen.
- (11) «Provo certifikatën…»: hap certifikatën me fjalëkalimin dhe tregon mbajtësin, lëshuesin dhe skadencën.
- (12) Rezultati i provave. Në shembull u përgjigjën të gjitha TSA-të (✔).

Nëse nënshkrimi është aktiv por certifikata nuk hapet në nisjen e seancës, WebSnex propozon të vazhdoni **pa nënshkrim**: zgjedhja shënohet dhe raportet e tregojnë seancën si "e panënshkruar me zgjedhje të operatorit".

### 3.7 Shfletuesi

![Skeda Shfletuesi](../img/sq/10_browser.png)

Korniza **Motori Gecko**:

- (1) Skeda Shfletuesi.
- (2) **firefox.exe**: Firefox-i që do të përdoret. Bosh = Firefox ESR portativ i shkarkuar te skeda Komponentët; përndryshe ai i instaluar në kompjuter.
- (3) Versioni, build-i dhe origjina e Firefox-it të gjetur (e gjelbër = ESR).

Korniza **Profil i izoluar**: shfletuesi forenzik nuk prek kurrë Firefox-in tuaj. Niset me një profil bosh, pa histori, cookies, shtesa, telemetri apo përditësime.

- (4) Profili: njëpërdorimsh (fshihet në mbyllje) ose ruaj në çështje (nëse nevojiten cookies dhe memoria e përkohshme e seancës).
- (5) Pa cache në disk.
- (6) Gjuhët: gjuhët e preferuara që u dërgohen faqeve (koka Accept-Language).
- (7) Gjerësia dhe (8) Lartësia e dritares së shfletuesit forenzik, në piksel.

### 3.8 Komponentët

![Skeda Komponentët](../img/sq/11_componenti.png)

- (1) Skeda Komponentët.
- (2) **Firefox ESR portativ**: versioni, dosja, data e shkarkimit dhe gjurma SHA-512 e motorit të shfletuesit forenzik. Shkarkohet nga Mozilla në dosjen `tools`, krahasohet me gjurmën e publikuar nga Mozilla dhe zbërthehet pa instaluar asgjë. Mbetet në versionin e shkarkuar.
- (3) «Shkarko / përditëso» shkarkon ose përditëson komponentin; «Hiq» e heq; (4) «Hap dosjen tools» hap dosjen e komponentëve.
- (5) **pktmon**: kapja e paketave e përfshirë në Windows 10 (2004 e më vonë) dhe Windows 11. Pa drejtues për t'u instaluar.
- (6) **Wireshark** (opsional): shërben për të lexuar kapjet pcapng. Shkarkohet, verifikohet me gjurmën SHA-256 të publikuar dhe zbërthehet në `tools` pa instalim.
- (7) **Tor · Expert Bundle**: i nevojshëm për daljen *Tor* nëse Tor nuk punon tashmë në kompjuter. Shkarkohet nga dist.torproject.org, verifikohet dhe zbërthehet në `tools/tor`.

![Skeda Komponentët, pjesa e poshtme](../img/sq/11b_componenti_basso.png)

Në fund të skedës: gjendja e Tor-it (1) me butonat e tij (2) dhe kujtesa (3) **Gjithçka në një dosje**: WebSnex nuk instalon asgjë në sistem dhe dosja e tij mund të kopjohet në një kompjuter tjetër ose në një USB.

### 3.9 Ruajtja e konfigurimit

![Konfigurimi u ruajt](../img/sq/12_salvata.png)

Shtypni (1) «Ruaj konfigurimin»: shiriti poshtë (2) konfirmon ruajtjen.

## 4. Shembull i plotë: marrja e www.bbc.com

Rruga e plotë: çështje e re, seancë në shfletuesin forenzik në https://www.bbc.com/, pamje e gjithë faqes, mbyllja dhe vulosja e seancës, kontrolli, mbyllja dhe vulosja e çështjes, arkivimi.

### 4.1 Çështje e re

![Faqja Çështjet, ende bosh](../img/sq/13_casi_vuoto.png)

Hapni faqen «Çështjet» nga menyja majtas dhe shtypni (1) «Çështje e re». Filtri (2) tregon të gjitha çështjet, vetëm të hapurat, vetëm të vulosurat ose arkivin; (3) tregon dosjen në përdorim.

WebSnex kalon te faqja Çështja aktuale me fushat bosh.

![Të dhënat e çështjes dhe të operatorit](../img/sq/14_caso_compilato.png)

Korniza **Çështja**: këto të dhëna identifikojnë çështjen, i japin emrin dosjes së saj dhe përsëriten në regjistrin e auditimit në çdo seancë. Pas seancës së parë nuk mund të ndryshohen më. Fushat me * janë të detyrueshme.

- (1) Numri *: numri i procedurës ose i dosjes (në shembull DEMO-001/2026).
- (2) Objekti *: për çfarë bëhet fjalë.
- (3) Urdhëruar nga: autoriteti gjyqësor ose porositësi.
- (4) Detyra: akti dhe data e detyrës ose e autorizimit.
- (5) Palët: personat e përfshirë.
- (6) Shënime: pyetja e shtruar, referencat.

Korniza **Kush vepron**: personi që ulet para shfletuesit. Çdo rresht i regjistrit mban emrin e tij, bashkë me emrin e kompjuterit dhe përdoruesin e Windows.

- (7) Operatori *: emri dhe mbiemri.
- (8) Cilësia, (9) Numri i identifikimit, (10) Enti / studio, (11) Kontakti.

Pastaj shtypni (12) «Krijo çështjen me këto të dhëna». Mund të shtypni edhe drejtpërdrejt (13) «Nis një sesion të ri në shfletues»: çështja krijohet me të dhënat e shkruara. (14) «Raporti PDF i çështjes» krijon në çdo kohë raportin PDF të çështjes me të gjitha seancat e tij.

### 4.2 Çështja u krijua

![Çështja u krijua](../img/sq/15_caso_creato.png)

Çështja bëhet çështja aktuale: numri i tij shfaqet në kutinë (2) të kokës dhe shiriti poshtë (3) konfirmon dosjen e krijuar. Butoni (1) «Nis një sesion të ri në shfletues» pulson: është hapi tjetër.

### 4.3 Seancë e re

![Dritarja Seancë e re](../img/sq/16_nuova_sessione.png)

Kur shtypni «Nis një sesion të ri në shfletues», WebSnex pyet:

- (1) Vendi *: ku zhvillohet seanca (në shembull "Verona (demo)").
- (2) Të pranishmit: persona të tjerë të pranishëm (bosh = askush).
- (3) Adresa që do të hapet *: faqja me të cilën niset shfletuesi forenzik, këtu `https://www.bbc.com/`. Pranohen vetëm adresa http:// dhe https:// të sakta.

Gjithçka shënohet në regjistrin e auditimit, në manifest dhe në raport. Shtypni (4) «Hap shfletuesin» (ose (5) Anulo).

Nëse nënshkrimi i manifestit është aktiv, WebSnex kërkon tani fjalëkalimin e certifikatës. Nëse kopja e paketave është aktive, Windows kërkon të konfirmoni të drejtat e administratorit për pktmon.

### 4.4 Dritarja e seancës dhe shfletuesi forenzik

Para se të hapë faqen, WebSnex kontrollon orën me NTP, shënon IP-në publike të daljes dhe bën regjistrimet për faqen (DNS, whois, traceroute). Pastaj hapen dy dritare: shfletuesi forenzik dhe pranë tij dritarja e kontrollit të seancës.

![Dritarja e seancës](../img/sq/17_sessione_avviata.png)

Lart, çështja aktuale qartë i dukshëm, me vendin dhe operatorin. Pastaj:

- (1) Gjendja e seancës: *në vazhdim*, po mbyllet, *e vulosur*.
- (2) Provat e fiksuara, (3) Kërkesat HTTP, (4) Kohëzgjatja: numëruesit e seancës.
- (5) Adresa dhe (6) «Hap»: hapin një adresë tjetër në shfletuesin forenzik (edhe me Enter). Mund të shfletoni edhe drejtpërdrejt në shfletues.
- (7) «Pamje e pjesës së dukshme», (8) «Pamje e faqes së plotë», (9) «Kodi burimor i faqes»: fiksojnë provën përkatëse të faqes së hapur.
- (10) «Shënim» me tekstin e shkruar në (11): një shënim i operatorit në regjistrin e auditimit (edhe me Enter).
- (12) «Merr videon e faqes»: merr videon që ndodhet në faqe (skedarin origjinal nëse është e mundur, përndryshe një regjistrim).
- (13) «Mbyll dhe vulos sesionin» dhe (14) «Hap dosjen» (dosja e seancës).
- (15) Regjistri i auditimit: veprimet e seancës ndërsa ndodhin. Çelësi Gjithmonë sipër e mban dritaren mbi të tjerat.

![Shfletuesi forenzik në www.bbc.com](../img/sq/18_browser_bbc.png)

Shfletuesi forenzik është një Firefox i zakonshëm me profil të izoluar. Në hapje, faqja shfaq kërkesën për pëlqimin e cookies: operatori vendos si të përgjigjet, ashtu si do të bënte çdo përdorues (në shembull zgjidhet "I do not agree"). Çdo faqe e ngarkuar shënohet me kodin burimor dhe gjurmën.

![Faqja gati për marrje](../img/sq/18b_browser_bbc_pronto.png)

### 4.5 Pamja e gjithë faqes

![Marrja e gjithë faqes në vazhdim](../img/sq/19_pagina_intera_in_corso.png)

Shtypni (1) «Pamje e faqes së plotë». Shfaqet njoftimi i kuq (2): faqja rrëshqet vetë deri në fund dhe rindërtohet në një imazh të vetëm. Mos e përdorni shfletuesin derisa të mbarojë. Në faqet me rrëshqitje të pafund (rrjetet sociale) merret vetëm përmbajtja e ngarkuar tashmë: rrëshqiteni më parë faqen aq sa duhet.

![Pamja u fiksua](../img/sq/20_pagina_intera_fatta.png)

Në fund numëruesi (1) rritet dhe regjistri (2) tregon skedarin `screenshots/…_pagina.png` me gjurmën SHA-256.

### 4.6 Mbyllja dhe vulosja e seancës

Shtypni «Mbyll dhe vulos sesionin». WebSnex mbyll shfletuesin, shkruan manifestin me gjurmën e çdo skedari të seancës, kërkon vulën kohore (dhe nënshkrimin, nëse është aktiv), verifikon gjithçka dhe shënon mbylljen në regjistër.

![Seanca u vulos](../img/sq/21_sessione_sigillata.png)

Gjendja (1) bëhet *e vulosur*. (2) «Raport PDF» krijon raportin PDF të çështjes, (3) «Hap dosjen» hap dosjen e seancës; regjistri (4) tregon rezultatin e vulës kohore dhe të vulosjes. Dritarja e seancës tani mund të mbyllet.

### 4.7 Kontrolli dhe shqyrtimi i çështjes

![Çështja në faqen Çështjet](../img/sq/22_casi_aperto.png)

Në faqen Çështjet, zgjidhni çështjen në listën (1): djathtas (2) detajet e saj. Komandat:

- (3) «Çështje e re».
- (4) «Hap dhe vazhdo çështjen»: çështja bëhet çështja aktuale për të shtuar seanca të tjera.
- (5) «Shiko (vetëm lexim)»: seancat, provat dhe regjistrat e çështjes, pa mundësi ndryshimi.
- (6) «Hap dosjen»: dosja e çështjes.
- (7) «Kontrollo regjistrat e çështjes»: rillogarit zinxhirin e regjistrit të auditimit, manifestet e çdo seance dhe, nëse ekziston, vulën.
- (8) «Verifiko vulën»: për një çështje të vulosur, rikontrollon çdo skedar kundrejt `seal.json`.
- (9) «Vulë kohore që mungon»: kërkon vulën kohore për seancat e mbyllura që nuk e morën (TSA e paarritshme në mbyllje).
- (10) «Arkivo (zip + hash)…» dhe (11) «Eksporto (zip + hash)…»: për çështjet e vulosura (seksionet 4.9 dhe 6).
- (12) «Fshi çështjen…»: fshin përfundimisht një çështje të hapur; fshirja mbetet e shënuar në regjistrin e çështjeve.
- (13) «Mbyll dhe vulos çështjen…».

![Regjistrat u kontrolluan](../img/sq/23_registri_controllati.png)

Pas (1) «Kontrollo regjistrat e çështjes», shiriti (2) tregon rezultatin: i gjelbër nëse gjithçka është e paprekur. Një klikim mbi shirit hap detajet e kontrollit.

![Shqyrtim vetëm për lexim](../img/sq/24_consultazione.png)

«Shiko (vetëm lexim)» hap çështjen në një dritare më vete: (1) seancat, të dhënat e çështjes dhe regjistri i auditimit; (2) përmbajtja e elementit të zgjedhur, me orën, llojin dhe skedarin; (3) të dhënat e skedarit të zgjedhur (shtegu, madhësia, gjurma e shënuar, ngjarja në regjistër) dhe poshtë pamja paraprake me rezultatin e verifikimit të gjurmës. (4) «Hap një kopje me programin e parazgjedhur» hap një kopje të skedarit (origjinali nuk ndryshohet kurrë); (5) «Kontrollo regjistrin» rillogarit zinxhirin e regjistrit të auditimit.

### 4.8 Mbyllja dhe vulosja e çështjes

Kur marrjet të kenë përfunduar, zgjidhni çështjen dhe shtypni «Mbyll dhe vulos çështjen…».

![Konfirmimi i vulosjes](../img/sq/25_conferma_sigillo.png)

Dritarja e konfirmimit shpjegon çfarë ndodh: WebSnex verifikon regjistrin e auditimit dhe gjurmët e të gjitha seancave, krijon në dosjen `reports` raportet PDF përfundimtare (një për çështjen dhe një për çdo seancë), shkruan `seal.json` me gjurmën e çdo skedari dhe shënon vulosjen në regjistër. Pastaj skedarët bëhen vetëm për lexim dhe çështja nuk pranon më seanca. Shtypni (1) Vulos çështjen (ose (2) Anulo për ta anuluar).

Me vulën kohore aktive (skeda Ora dhe nënshkrimi), WebSnex kërkon edhe një vulë kohore RFC 3161 për `seal.json` (`seal.json.tsr`): data e vulosjes, dhe bashkë me të raportet, regjistri i auditimit dhe gjurma e çdo skedari, certifikohet nga TSA dhe verifikohet edhe pa rrjet. Nëse asnjë TSA nuk përgjigjet, çështja vuloset gjithsesi dhe regjistri e shënon.

![Çështja u vulos](../img/sq/26_caso_sigillato.png)

Çështja shfaqet si E VULOSUR në listën (1), me detajet (2). Butonat (3) «Verifiko vulën» dhe (4) «Arkivo (zip + hash)…» tani janë aktivë; rreshti i gjendjes (5) tregon gjurmën e `seal.json` dhe dosjen e raporteve.

![Verifikimi i vulës](../img/sq/27_verifica_sigillo.png)

«Verifiko vulën» rikontrollon çdo skedar të çështjes kundrejt `seal.json` dhe tregon rezultatin.

### 4.9 Arkivimi i çështjes

Zgjidhni çështjen e vulosur dhe shtypni «Arkivo (zip + hash)…».

![Konfirmimi i arkivimit](../img/sq/28_conferma_archivio.png)

Çështja verifikohet (vula dhe gjurmët), ngjeshet në një zip, rilexohet skedar pas skedari kundrejt `seal.json` dhe zhvendoset në arkivin e çështjeve (`cases\_archivio`) me gjurmën SHA-256 dhe një fletë me informacionet bazë. Shtypni (1) Arkivo.

![Çështja u arkivua](../img/sq/29_archiviato.png)

Rreshti i gjendjes (1) tregon zip-in e krijuar dhe gjurmën e tij. Çështja zhduket nga lista e çështjeve të hapura dhe të vulosura.

![Filtri Arkivi](../img/sq/30_archivio.png)

Me filtrin (1) Arkivi, lista (2) tregon çështjet e arkivuara dhe (3) detajet e tyre. Nga këtu: (4) «Shiko (vetëm lexim)» hap një kopje të nxjerrë nga zip-i i verifikuar, (5) «Verifiko zip-in» rikontrollon arkivin, (6) «Eksporto (zip + hash)…» kopjon zip-in në një dosje sipas zgjedhjes (për shembull një bartës për t'u dorëzuar) me gjurmën e tij dhe një vërtetim PDF.

Marrja demonstruese përfundoi.

## 5. Çfarë përmban dosja e çështjes

```
cases\
  DEMO-001-2026\                    çështja
    case.json                       të dhënat e çështjes
    audit.jsonl                     regjistri i auditimit me zinxhir hash-esh
    20261213-191521\                një seancë (data dhe ora e hapjes)
      screenshots\                  pamjet (…_visibile.png, …_pagina.png)
      html\                         kodi burimor i faqeve (DOM)
      network\                      regjistri HTTP, DNS, whois, traceroute (pcapng dhe HAR nëse aktivizohen)
      downloads\                    skedarët e shkarkuar
      video\                        videoja e seancës, nëse aktivizohet
      manifest.json                 gjurmët e të gjithë skedarëve të seancës
      manifest.json.sha256
      manifest.json.tsr             vula kohore RFC 3161
      manifest.json.p7s             nënshkrimi i operatorit, nëse aktivizohet
      tool-actions.jsonl            veprimet e WebSnex në shfletues (komanda, skripte, orare)
    reports\                        raportet PDF përfundimtare (çështja dhe seancat), me .sha256
    seal.json, .sha256, .tsr        vula e çështjes
  _archivio\DEMO-001-2026\          pas arkivimit: zip, gjurma dhe fleta
  _registro-casi.jsonl              regjistri i fshirjeve, arkivimeve, eksportimeve
```

Çdo rresht i `audit.jsonl` përmban orën UTC dhe lokale, seancën, operatorin, emrin e kompjuterit, përdoruesin e Windows, një përshkrim të lexueshëm të veprimit dhe gjurmën e rreshtit të mëparshëm. Raportet PDF përmbajnë të dhënat e çështjes, operatorin, konfigurimin e përdorur, regjistrimet e rrjetit, listën e provave me gjurmët, regjistrin e plotë të auditimit dhe rezultatin e vulës kohore dhe të nënshkrimit.

Skema përmbledh si mbrohen provat, nga marrja deri te verifikimi nga ai që e merr çështjen:

![Si i mbron WebSnex provat](../img/sq/31_schema_protezione.png)

## 6. Çfarë bën WebSnex në faqe

Një provë web qëndron kur mund të dallohet çfarë ishte në sajt nga çfarë bëri mjeti. WebSnex e dokumenton këtë në tre mënyra: ky seksion rendit gjithçka që bën; çdo seancë përmban `tool-actions.jsonl`, me çdo komandë të dërguar te shfletuesi (ora deri në milisekondë, skeda, veprimi, gjurma SHA-256 dhe teksti i plotë i çdo skripti të ekzekutuar në faqe); në HAR çdo kërkesë tregon nga vjen. Skedari hyn në manifestin e seancës, pra nënshkruhet dhe merr vulë kohore bashkë me provat e tjera, dhe raporti i seancës e përmbledh në kapitullin «Gjurma e mjetit».

**Në faqen e vizituar**

| Veprimi | Kur | Efekti në faqe |
|---|---|---|
| Leximi i adresës, titullit dhe skedës në plan të parë | në çdo marrje dhe në çdo ngarkim faqeje | asnjë: lexon `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Burimi i faqes | me kërkesë dhe, nëse aktivizohet, në çdo ngarkim faqeje | asnjë: lexon DOM-in (`outerHTML`) |
| Pamja e zonës së dukshme | me kërkesë dhe, nëse aktivizohet, në çdo ngarkim faqeje | asnjë: imazhin e krijon shfletuesi, pa skript në faqe |
| Pamja e faqes së plotë | me kërkesë | **i përkohshëm**, shih më poshtë |
| Hapja e një adrese | adresa fillestare ose adresa e shkruar në dritaren e seancës | lundrim, si një adresë e shkruar nga përdoruesi |
| Marrja e videos | me kërkesë | **i përkohshëm**, shih më poshtë |

*Faqja e plotë.* Faqja rrëshqet nga lart deri në fund të përmbajtjes së ngarkuar tashmë, një ekran në një kohë, me pritje 600 ms dhe deri në 2,5 s për imazhet e dukshme. Elementet «sticky» bëhen statike dhe ato «fixed» (shiritat, chat-et, banerat) fshihen nga ekrani i dytë e tutje, me stile të brendshme. Në fund stilet dhe pozicioni i rrëshqitjes kthehen si ishin; numri i elementeve të prekura shënohet në regjistrin e auditimit dhe në raport. Rrëshqitja mund ta bëjë sajtin të ngarkojë më shumë përmbajtje (imazhe që ngarkohen kur bëhen të dukshme, rrëshqitje e pafundme): janë kërkesa të vërteta të sajtit, të shkaktuara nga rrëshqitja, dhe në HAR mbajnë `during_tool_action`.

*Video.* WebSnex vizaton kuadrate të numëruara mbi videot që operatori të zgjedhë cilën të marrë, pastaj i heq; ringarkon faqen, e kthen videon në fillim, aktivizon zërin dhe e nis. Regjistrimi (MediaRecorder) ekzekutohet në një botë JavaScript të veçantë (sandbox), që skriptet e faqes nuk e shohin. Nëse skedari origjinal është i arritshëm, shkarkohet jashtë shfletuesit, me të njëjtën rrugë rrjeti dhe me cookie-t e seancës.

WebSnex nuk klikon, nuk plotëson formularë dhe nuk pranon banera: këtë e bën operatori në shfletues, si një përdorues.

**Çfarë mund të vërejë sajti.** Shfletuesi forenzik është Firefox ESR me një profil të ri: pa histori, pa cookie të mëparshme, me cache të çaktivizuar nëse zgjidhet, me gjuhët e preferuara dhe madhësinë e dritares nga konfigurimi. Firefox i drejtuar përmes WebDriver shfaq `navigator.webdriver = true`, siç kërkon standardi W3C: një sajt mund të kuptojë pra që shfletuesi është i automatizuar. WebSnex nuk e fsheh, sepse për ta fshehur do të duhej ta ndryshonte shfletuesin.

**Në HAR** çdo zë ka `_websnex.origin`:

- `page`: kërkesë e faqes së vizituar;
- `websnex`: skeda e shërbimit të WebSnex për kontrollin e IP-së publike (hapet në sfond dhe pastaj mbyllet, nuk lidhet me faqet e HAR);
- `browser`: kërkesë e Firefox që nuk lidhet me asnjë skedë.

Përveç kësaj, `initiated_by` shënon lundrimet e kërkuara përmes WebSnex (adresa e operatorit, ringarkimi për videon) dhe `during_tool_action` kërkesat e nisura ndërsa një veprim i WebSnex ndryshonte faqen.

**Jashtë shfletuesit** (jo në HAR; të shënuara në `tool-actions.jsonl` dhe në regjistrin e auditimit):

- NTP drejt serverit të zgjedhur, për kontrollin e orës (edhe kur niset programi);
- DNS, whois dhe traceroute i sajtit fillestar, nëse aktivizohen (whois kalon përmes Tor kur përdoret Tor);
- kontrolli i daljes Tor me check.torproject.org;
- vula kohore RFC 3161: te TSA shkon vetëm gjurma e manifestit ose e vulës, asnjë përmbajtje;
- shkarkimi i skedarit origjinal video, kur merret një video.

Komponentët (Firefox ESR, Tor, Wireshark) shkarkohen vetëm kur operatori i kërkon nga skeda Komponentët.

## 7. Praktika të mira dhe probleme të shpeshta

- **Firefox ESR**: për marrje të përsëritshme, shkarkoni Firefox ESR te skeda Komponentët: versioni mbetet i fiksuar dhe shënohet në regjistër.
- **Ora e kompjuterit**: nëse treguesi *ORA* është i verdhë ose i kuq, korrigjoni orën e Windows para marrjes.
- **Banera dhe kërkesa për hyrje**: përgjigjuni në shfletuesin forenzik ashtu si do të bënte një përdorues; zgjedhjet e bëra mbeten në regjistrin HTTP dhe në kodin burimor.
- **Faqe me rrëshqitje të pafund**: para pamjes së gjithë faqes, rrëshqiteni faqen aq sa duhet.
- **TSA e paarritshme**: seanca mbyllet njësoj; kërkojeni vulën më vonë me «Vulë kohore që mungon».
- **Gjuha**: ndryshohet vetëm me shfletuesin forenzik të mbyllur.
- **Eksportimi**: për të dorëzuar një çështje, përdorni «Eksporto (zip + hash)…»: zip-i shoqërohet me gjurmën e tij dhe një vërtetim PDF.
- **Verifikimi i një çështjeje të marrë**: marrësi hap skedën Çështjet, shtyp «Verifiko një çështje të marrë…» dhe zgjedh zip-in (me `.sha256` e tij dhe vërtetimin PDF pranë). Pa rrjet, WebSnex rikontrollon gjurmën e zip-it dhe e krahason me vërtetimin, pastaj `seal.json`, zinxhirin e regjistrit të auditimit, gjurmën e çdo skedari, manifestet e seancave me nënshkrim dhe vulë kohore RFC 3161, dhe i lidh certifikatat me rrënjët e besuara të Windows ose me dosjen `trust` pranë programit (ku mund të shtohet, për shembull, rrënja e TSA-së). Rezultati është jeshil ose i kuq, me detaje; revokimi i certifikatave (CRL/OCSP) nuk mund të kontrollohet pa rrjet.
- **Portativiteti**: kopjoni të gjithë dosjen e programit; çështjet ndjekin vendin e treguar te Destinacioni.
