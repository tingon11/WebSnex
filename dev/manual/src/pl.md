# Instrukcja WebSnex

WebSnex zabezpiecza strony internetowe jako materiał dowodowy. Otwiera odizolowaną przeglądarkę śledczą (Firefox ESR sterowany przez WebDriver BiDi), utrwala dowody wybrane przez operatora (zrzuty ekranu, źródła stron, dziennik sieciowy, pobrane pliki), zapisuje każdą czynność w dzienniku audytu powiązanym łańcuchem skrótów i zamyka każdą sesję manifestem skrótów, kwalifikowanym znacznikiem czasu oraz, jeśli chcesz, podpisem operatora. Sprawy zamyka się pieczęcią i ostatecznymi raportami PDF, a następnie archiwizuje w sprawdzonym pliku zip.

Instrukcja opisuje każdy ekran i każde ustawienie, a następnie krok po kroku prowadzi przez pełne zabezpieczenie strony https://www.bbc.com/.

> Ilustracje pokazują **sprawę demonstracyjną** (DEMO-001/2026, „Operator Demo”, folder `C:\WebSnex-Demo`): dane są fikcyjne i służą wyłącznie jako przykład. Czerwone numery na ilustracjach odpowiadają numerom w nawiasach w tekście, na przykład (3).

## Spis treści

1. [Pierwsze uruchomienie: język i zastrzeżenia](#1-pierwsze-uruchomienie-język-i-zastrzeżenia)
2. [Okno główne](#2-okno-główne)
3. [Konfiguracja](#3-konfiguracja)
4. [Pełny przykład: zabezpieczenie www.bbc.com](#4-pełny-przykład-zabezpieczenie-wwwbbccom)
5. [Zawartość folderu sprawy](#5-zawartość-folderu-sprawy)
6. [Co WebSnex robi na stronie](#6-co-websnex-robi-na-stronie)
7. [Dobre praktyki i częste problemy](#7-dobre-praktyki-i-częste-problemy)

## 1. Pierwsze uruchomienie: język i zastrzeżenia

WebSnex jest przenośny: nie wymaga instalacji. Uruchom `WebSnex.exe` (lub ze źródeł `python gui.py`) z jego folderu, także z pamięci USB. Konfiguracja, pobrane komponenty, pliki tymczasowe i sprawy pozostają w folderze programu.

Przy pierwszym uruchomieniu WebSnex pyta o język. Wybór dotyczy interfejsu i raportów PDF i można go zmienić w dowolnej chwili na karcie [[=Generale]] konfiguracji.

![Wybór języka przy pierwszym uruchomieniu]({IMG}/01_lingua.png)

Następnie pojawiają się zastrzeżenia w wybranym języku. Przeczytaj je do końca: przycisk [[terms:1]] (1) uruchamia program i zapisuje zaakceptowaną wersję w `config.json`; przycisk [[terms:2]] (2) zamyka program. Jeśli tekst zmieni się w przyszłej wersji, pytanie pojawi się ponownie. Tekst można przeczytać ponownie przyciskiem [[Disclaimer]] na karcie [[=Generale]].

![Zastrzeżenia]({IMG}/02_disclaimer.png)

## 2. Okno główne

![Okno główne]({IMG}/03_principale.png)

Okno główne ma trzy części: kolumnę poleceń po lewej, obszar roboczy pośrodku i pasek stanu na dole.

**[[=Lavoro]]** (u góry po lewej):

- (1) [[☰  Casi]]: lista spraw z poleceniami do ich otwierania, przeglądania, kontroli, pieczętowania, archiwizowania i eksportowania.
- (2) [[▸  Caso corrente]]: dane bieżącej sprawy i uruchomienie nowej sesji w przeglądarce śledczej.
- (3) [[⚙  Configurazione]]: karty ustawień (rozdział 3).

**[[=Strumenti]]**:

- (4) [[Salva configurazione]]: zapisuje ustawienia w `config.json`. Są one zapisywane także przy rozpoczęciu każdej sesji i przy zamknięciu programu.
- (5) [[Apri cartella dei casi]]: otwiera folder spraw w Eksploratorze plików.
- (6) [[📖  Manuale]]: otwiera tę instrukcję w oknie, ze spisem rozdziałów i wyszukiwaniem (Ctrl+F).

**[[=Verifiche]]**:

- (7) [[◷  Confronta l'ora con NTP]]: porównuje zegar komputera z serwerem NTP podanym na karcie [[=Tempo e firma]] i pokazuje różnicę.
- (8) [[Aggiorna lo stato dei componenti]]: ponownie wyszukuje Firefoksa i pozostałe komponenty (przydatne po pobraniu).

**[[=Stato]]** (9): pięć wskaźników pokazuje, czy wszystko jest gotowe. *GECKO* to znaleziona wersja Firefoksa, *[[=CANALE]]* jej kanał wydań (do powtarzalnych zabezpieczeń zalecany jest ESR), *[[=RETE]]* wyjście sieciowe przeglądarki śledczej, *[[=ORA]]* różnica zegara względem NTP, *[[=DISCO]]* informuje, czy folder spraw jest zapisywalny. Zielony = w porządku, żółty = do sprawdzenia, czerwony = do poprawienia.

W nagłówku pole (10) pokazuje numer bieżącej sprawy, a po prawej (11) stan przeglądarki śledczej (zatrzymana, uruchamianie, trwa zabezpieczanie, zamykanie). Dolny pasek (12) pokazuje wynik ostatniej czynności; po prawej znajdują się system operacyjny i dane kontaktowe autora.

Karty konfiguracji i bieżąca sprawa pokazują także pięć ramek podsumowania: sprawa, operator, silnik (wersja Firefoksa), wyjście sieciowe i zegar. To, czego jeszcze brakuje, jest zaznaczone na żółto.

## 3. Konfiguracja

Naciśnij (3) [[⚙  Configurazione]] i wybierz kartę. Poniżej opisano każdą kartę ze wszystkimi elementami. Przykład w tej instrukcji używa: logo i nagłówka organizacji, podpisu manifestu **wyłączonego** (brak wczytanego certyfikatu), archiwum HAR i filmu **wyłączonych**, wszystkiego innego według ustawień domyślnych.

### 3.1 Ogólne

![Karta Ogólne]({IMG}/04_generale.png)

Ramka **[[=Intestazione dei report]]**: logo i trzy wiersze firmy, instytucji lub jednostki operatora. Pojawiają się w dużym rozmiarze na okładce raportów PDF i w małym w nagłówku każdej strony.

- (1) Karta [[=Generale]].
- (2) [[=Logo]]: ścieżka do logo. Wybiera się je przyciskiem (3) [[Sfoglia…]] (PNG lub JPG; zalecane przezroczyste tło). Plik jest kopiowany do folderu `branding` programu, a jego skrót zapisywany w raporcie. W przykładzie jest to logo OSInt Info.
- (4) Podgląd wybranego logo.
- (5) [[=Riga 1]], (6) [[=Riga 2]], (7) [[=Riga 3]]: wiersze nagłówka, na przykład instytucja, jednostka i siedziba. W przykładzie wiersz 1 to „OSInt Info”, a pozostałe są puste.
- (8) [[Rimuovi il logo]]: usuwa logo z raportów.

Ramka **[[=I casi]]**: przypomnienie, jak działają sprawy (pozostają otwarte, dopóki nie zamkniesz ich i nie zapieczętujesz na stronie [[=Casi]]).

Ramka **[[=Lingua]]**:

- (9) Język interfejsu i raportów PDF. Zmiana działa od razu (okno jest odbudowywane w nowym języku); już utworzone raporty zachowują swój język. Podczas sesji zabezpieczania języka nie można zmienić.
- (10) [[Disclaimer]]: ponownie wyświetla zastrzeżenia zaakceptowane przy pierwszym uruchomieniu.

### 3.2 Miejsce docelowe

![Karta Miejsce docelowe]({IMG}/05_destinazione.png)

- (1) Karta [[=Destinazione]].
- (2) [[=Cartella]]: gdzie powstają sprawy. Każda sprawa ma własny folder z dziennikiem audytu (`audit.jsonl`); w nim każda sesja ma folder z datą i godziną, nigdy nieużywany ponownie. Puste = folder `cases` obok programu.
- (3) [[Sfoglia…]]: wybiera inne miejsce (na przykład dysk zewnętrzny przeznaczony na dowody).

### 3.3 Ścieżka sieciowa

![Karta Ścieżka sieciowa]({IMG}/06_rete.png)

Ramka **[[=Da dove esci]]**: jak przeglądarka śledcza wychodzi do sieci. Proxy dotyczy wyłącznie przeglądarki śledczej, a nie reszty komputera.

- (1) Karta [[=Percorso di rete]].
- (2) **[[=Uscita]]**: [[=nessuno]] (bezpośrednio), *HTTP*, *SOCKS5* lub *Tor*. Przy *Tor* WebSnex korzysta z usługi Tor już działającej na komputerze (SOCKS5 na 127.0.0.1:9050, jeśli nie podano inaczej) lub uruchamia Tora pobranego na karcie [[=Componenti]] i zatrzymuje go na końcu sesji.
- (3) [[=Host]] i (4) [[=Porta]] proxy (przy Tor mogą pozostać puste).
- (5) [[=SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)]]: przy proxy SOCKS5 również nazwy stron rozwiązuje proxy, więc żadne zapytanie DNS nie wychodzi z komputera.
- (6) [[=VPN in uso]]: dowolny tekst (na przykład dostawca i miasto) zapisywany w dzienniku audytu. WebSnex nie zarządza VPN: odnotowuje go.
- (7) **DNS**: serwer DNS. [[=sistema]] używa serwera komputera (zwykle routera); *Google*, *Cloudflare*, *Quad9* to serwery publiczne; [[=personalizzato]] używa adresów wpisanych w (8). Serwer publiczny służy do zapisu DNS strony i do kopii pakietów; bez kopii pakietów przeglądarka używa DNS-over-HTTPS tego samego dostawcy. Przy proxy rozwiązującym nazwy decyduje proxy. Użyty serwer jest zapisywany w dzienniku audytu. W przykładzie: *Google*.
- (8) [[=DNS personalizzato]]: jeden lub dwa adresy IP, przy wyborze [[=personalizzato]].

Ramka **[[=Fotografia della rete]]**: przed przeglądaniem WebSnex utrwala w sprawie stan sieci w tym momencie.

- (9) [[=IP pubblico di uscita]]: adres IP, z którym przeglądarka wychodzi do Internetu, widziany przez samą przeglądarkę (a więc za tym samym proxy lub VPN).
- (10) [[=Servizio IP]]: usługa zwracająca publiczny adres IP (domyślnie `https://api.ipify.org`).
- (11) [[=Indirizzi IP del sito (DNS)]], (12) [[=Intestatario del dominio (whois)]], (13) [[=Strada fino al sito (traceroute)]]: zapisy dotyczące strony startowej, zapisywane ze skrótem w folderze `network` sesji. DNS i traceroute są wykonywane z komputera: przy aktywnym proxy są pomijane, aby nie ujawnić prawdziwego IP.

Ramka **[[=Traffico grezzo]]**:

- (14) [[=Copia dei pacchetti del browser forense in formato pcapng]]: oprócz dziennika HTTP kopia pakietów wyłącznie przeglądarki śledczej (ruch innych programów nigdy nie trafia do pliku). Przechwytywanie wykonuje pktmon, wbudowany w Windows, i wymaga uprawnień administratora: przy rozpoczęciu sesji Windows prosi o potwierdzenie. Wyłączone w przykładzie.
- (15) [[=Salva anche le chiavi TLS della sessione]]: razem z kopią pakietów klucze pozwalające odczytać zaszyfrowany ruch w Wiresharku.

Poniżej wiersz informuje, czy przechwytywanie pakietów jest dostępne na tym komputerze.

### 3.4 Dowody

![Karta Dowody]({IMG}/07_prove.png)

Ramka **[[=Che cosa si può fissare]]**: przyciski dostępne w oknie sesji. Każdy plik jest pieczętowany skrótem w chwili powstania.

- (1) Karta [[=Prove]].
- (2) [[=Istantanea dell'area visibile (PNG)]]: część strony widoczna w oknie przeglądarki.
- (3) [[=Istantanea della pagina intera (PNG)]]: cała strona, od góry do dołu.
- (4) [[=Sorgente della pagina così com'è nel browser (DOM)]]: kod HTML strony w postaci zbudowanej przez przeglądarkę.
- (5) [[=Un'istantanea da sola a ogni pagina caricata]]: automatyczny zrzut każdej nowej strony.

Ramka **[[=Registrazione continua]]**: co jest zapisywane automatycznie przez całą sesję.

- (6) [[=Sorgente e impronta di ogni pagina caricata]].
- (7) [[=File scaricati nella cartella della sessione, con impronta]].
- (8) [[=Registro HTTP: ogni richiesta e risposta, con intestazioni e orari]] (`network/http-log.jsonl`).
- (9) [[=Archivio HAR 1.2, con i contenuti delle risposte]]: tworzone przy zamknięciu na podstawie dziennika HTTP. **Wyłączone** w przykładzie.
- (10) [[=Filmato della sessione (finestra del browser)]]: nagrywa tylko okno przeglądarki śledczej, nawet gdy jest zasłonięte innymi oknami. **Wyłączone** w przykładzie.
- (11) [[=Fotogrammi/s]]: klatki na sekundę filmu (od 1 do 30, zalecane 10-15).

### 3.5 Pieczęcie

![Karta Pieczęcie]({IMG}/08_sigilli.png)

- (1) Karta [[=Sigilli]].
- (2) SHA-256 jest zawsze obliczany dla każdego dowodu.
- (3) [[=Aggiungi SHA-1]] i (4) [[=Aggiungi MD5]]: dodatkowe skróty dla laboratoriów, które ich jeszcze wymagają (same w sobie już nie wystarczają).
- (5) [[=Registro di audit a catena di hash]]: każdy wiersz dziennika zawiera skrót poprzedniego; usunięcie lub zmiana wiersza przerywa łańcuch.
- (6) [[=Manifest con le impronte alla chiusura (manifest.json + .sha256)]]: przy zamknięciu sesji lista wszystkich jej plików ze skrótami. Znacznik czasu i podpis dotyczą tego pliku.

### 3.6 Czas i podpis

![Karta Czas i podpis]({IMG}/09_tempo_firma.png)

Ramka **[[=Ora certa]]**:

- (1) Karta [[=Tempo e firma]].
- (2) [[=Confronta l'ora del PC con NTP]]: przy otwarciu każdego zabezpieczenia zegar komputera jest porównywany z serwerem NTP, a różnica zapisywana. Godziny zawsze zapisuje się w UTC i w czasie lokalnym.
- (3) [[=Server NTP]] (domyślnie `pool.ntp.org`) i (4) wynik ostatniego porównania.

Ramka **[[=Marca temporale e firma]]**:

- (5) [[=Marca temporale RFC 3161 sul manifest]]: TSA (urząd znakowania czasem) poświadcza, że manifest istniał o tej godzinie. Tworzony jest plik `manifest.json.tsr` i od razu sprawdzany. Do TSA wysyłany jest tylko skrót manifestu, z komputera, a nie przez proxy przeglądarki.
- (6) [[=Servizio TSA]]: adres głównej TSA (domyślnie `https://freetsa.org/tsr`).
- (7) [[=TSA di riserva]]: inne TSA oddzielone spacjami, próbowane po kolei, jeśli główna nie odpowiada. Jeśli żadna nie odpowie, znacznik można zamówić później na stronie [[=Casi]] ([[⏱  Marca temporale mancante]]), a przy zamykaniu sprawy następuje ponowna próba.
- (8) [[=Firma del manifest (CMS / PKCS#7 staccata)]]: podpisuje manifest certyfikatem operatora (`manifest.json.p7s`). **Wyłączone** w przykładzie: nie wczytano certyfikatu.
- (9) [[=Certificato]]: plik .p12 / .pfx operatora. Hasło jest pobierane przy każdej sesji i nigdy nie jest zapisywane.
- (10) [[Prova la TSA]]: prosi każdą podaną TSA o testowy znacznik i pokazuje, które odpowiadają.
- (11) [[Prova il certificato…]]: otwiera certyfikat z hasłem i pokazuje właściciela, wystawcę i datę ważności.
- (12) Wynik testów. W przykładzie odpowiedziały wszystkie TSA (✔).

Jeśli podpis jest włączony, ale certyfikat nie otwiera się przy rozpoczęciu sesji, WebSnex proponuje kontynuowanie **bez podpisu**: wybór jest zapisywany, a raporty oznaczają sesję jako „niepodpisaną z wyboru operatora”.

### 3.7 Przeglądarka

![Karta Przeglądarka]({IMG}/10_browser.png)

Ramka **[[=Motore Gecko]]**:

- (1) Karta [[=Browser]].
- (2) **firefox.exe**: Firefox, który zostanie użyty. Puste = przenośny Firefox ESR pobrany na karcie [[=Componenti]]; w przeciwnym razie ten zainstalowany na komputerze.
- (3) Wersja, kompilacja i pochodzenie znalezionego Firefoksa (zielony = ESR).

Ramka **[[=Profilo isolato]]**: przeglądarka śledcza nigdy nie dotyka twojego Firefoksa. Uruchamia się z pustym profilem, bez historii, ciasteczek, rozszerzeń, telemetrii i aktualizacji.

- (4) [[=Profilo]]: [[=usa e getta]] (usuwany przy zamknięciu) lub [[=conserva nel caso]] (gdy potrzebne są ciasteczka i pamięć podręczna sesji).
- (5) [[=Niente cache su disco]].
- (6) [[=Lingue]]: preferowane języki wysyłane do stron (nagłówek Accept-Language).
- (7) [[=Larghezza]] i (8) [[=Altezza]] okna przeglądarki śledczej, w pikselach.

### 3.8 Komponenty

![Karta Komponenty]({IMG}/11_componenti.png)

- (1) Karta [[=Componenti]].
- (2) **Przenośny Firefox ESR**: wersja, folder, data pobrania i skrót SHA-512 silnika przeglądarki śledczej. Jest pobierany od Mozilli do folderu `tools`, porównywany ze skrótem opublikowanym przez Mozillę i rozpakowywany bez instalowania czegokolwiek. Pozostaje w pobranej wersji.
- (3) [[Scarica / aggiorna]] pobiera lub aktualizuje komponent; [[Rimuovi]] go usuwa; (4) [[Apri cartella tools]] otwiera folder komponentów.
- (5) **pktmon**: przechwytywanie pakietów wbudowane w Windows 10 (2004 i nowsze) i Windows 11. Bez sterowników do instalowania.
- (6) **Wireshark** (opcjonalny): służy do odczytu przechwyconych plików pcapng. Jest pobierany, sprawdzany opublikowanym skrótem SHA-256 i rozpakowywany do `tools` bez instalacji.
- (7) **Tor · Expert Bundle**: potrzebny do wyjścia *Tor*, jeśli Tor nie działa już na komputerze. Jest pobierany z dist.torproject.org, sprawdzany i rozpakowywany do `tools/tor`.

![Karta Komponenty, dolna część]({IMG}/11b_componenti_basso.png)

Na dole karty: stan Tora (1) z przyciskami (2) i przypomnienie (3) **[[=Tutto in una cartella]]**: WebSnex niczego nie instaluje w systemie, a jego folder można skopiować na inny komputer lub pamięć USB.

### 3.9 Zapisanie konfiguracji

![Konfiguracja zapisana]({IMG}/12_salvata.png)

Naciśnij (1) [[Salva configurazione]]: dolny pasek (2) potwierdza zapis.

## 4. Pełny przykład: zabezpieczenie www.bbc.com

Cała ścieżka: nowa sprawa, sesja w przeglądarce śledczej na https://www.bbc.com/, zrzut całej strony, zamknięcie i zapieczętowanie sesji, kontrola, zamknięcie i zapieczętowanie sprawy, archiwizacja.

### 4.1 Nowa sprawa

![Strona Sprawy, jeszcze pusta]({IMG}/13_casi_vuoto.png)

Otwórz stronę [[☰  Casi]] z menu po lewej i naciśnij (1) [[＋  Nuovo caso]]. Filtr (2) pokazuje wszystkie sprawy, tylko otwarte, tylko zapieczętowane lub archiwum; (3) wskazuje używany folder.

WebSnex przechodzi do strony [[=Caso corrente]] z pustymi polami.

![Dane sprawy i operatora]({IMG}/14_caso_compilato.png)

Ramka **[[=Il caso]]**: te dane identyfikują sprawę, nadają nazwę jej folderowi i są powtarzane w dzienniku audytu przy każdej sesji. Po pierwszej sesji nie można ich już zmienić. Pola oznaczone * są obowiązkowe.

- (1) [[=Numero]] *: numer postępowania lub teczki (w przykładzie DEMO-001/2026).
- (2) [[=Oggetto]] *: czego dotyczy sprawa.
- (3) [[=Disposto da]]: organ sądowy lub zleceniodawca.
- (4) [[=Incarico]]: akt i data zlecenia lub upoważnienia.
- (5) [[=Parti]]: osoby, których dotyczy sprawa.
- (6) [[=Note]]: postawione pytanie, odniesienia.

Ramka **[[=Chi opera]]**: osoba siedząca przy przeglądarce. Każdy wiersz dziennika zawiera jej nazwisko, nazwę komputera i użytkownika Windows.

- (7) [[=Operatore]] *: imię i nazwisko.
- (8) [[=Qualifica]], (9) [[=Matricola]], (10) [[=Ente / studio]], (11) [[=Recapito]].

Następnie naciśnij (12) [[＋  Crea il caso con questi dati]]. Możesz też od razu nacisnąć (13) [[▶  Avvia nuova sessione nel browser]]: sprawa zostanie utworzona z wpisanymi danymi. (14) [[⎙  Report PDF del caso]] w dowolnej chwili tworzy raport PDF sprawy ze wszystkimi sesjami.

### 4.2 Sprawa utworzona

![Sprawa utworzona]({IMG}/15_caso_creato.png)

Sprawa staje się bieżącą sprawą: jej numer pojawia się w polu (2) nagłówka, a dolny pasek (3) potwierdza utworzony folder. Przycisk (1) [[▶  Avvia nuova sessione nel browser]] miga: to następny krok.

### 4.3 Nowa sesja

![Okno Nowa sesja]({IMG}/16_nuova_sessione.png)

Po naciśnięciu [[▶  Avvia nuova sessione nel browser]] WebSnex pyta o:

- (1) [[=Luogo]] *: gdzie odbywa się sesja (w przykładzie „Werona (demo)”).
- (2) [[=Presenti]]: inne obecne osoby (puste = nikt).
- (3) [[=Indirizzo da aprire]] *: strona, od której startuje przeglądarka śledcza, tutaj `https://www.bbc.com/`. Akceptowane są tylko poprawne adresy http:// i https://.

Wszystko jest zapisywane w dzienniku audytu, manifeście i raporcie. Naciśnij (4) [[▶  Apri il browser]] (lub (5) [[=Annulla]]).

Jeśli podpis manifestu jest włączony, WebSnex prosi teraz o hasło certyfikatu. Jeśli kopia pakietów jest włączona, Windows prosi o potwierdzenie uprawnień administratora dla pktmon.

### 4.4 Okno sesji i przeglądarka śledcza

Przed otwarciem strony WebSnex sprawdza czas w NTP, zapisuje publiczny adres IP wyjścia i wykonuje zapisy dotyczące strony (DNS, whois, traceroute). Następnie otwierają się dwa okna: przeglądarka śledcza i obok okno sterowania sesją.

![Okno sesji]({IMG}/17_sessione_avviata.png)

U góry wyraźnie widoczna bieżąca sprawa, z miejscem i operatorem. Dalej:

- (1) Stan sesji: *[[=in corso]]*, zamykanie, *[[=sigillata]]*.
- (2) [[=Prove fissate]], (3) [[=Richieste HTTP]], (4) [[=Durata]]: liczniki sesji.
- (5) [[=Indirizzo]] i (6) [[Apri]]: otwierają inny adres w przeglądarce śledczej (także klawiszem Enter). Można też przeglądać strony bezpośrednio w przeglądarce.
- (7) [[▣  Istantanea visibile]], (8) [[▤  Istantanea pagina intera]], (9) [[‹›  Sorgente della pagina]]: utrwalają odpowiedni dowód z otwartej strony.
- (10) [[✎  Annotazione]] z tekstem wpisanym w (11): notatka operatora w dzienniku audytu (także klawiszem Enter).
- (12) [[▶  Acquisisci video della pagina]]: zabezpiecza film znajdujący się na stronie (oryginalny plik, jeśli to możliwe, w przeciwnym razie nagranie).
- (13) [[■  Chiudi e sigilla la sessione]] i (14) [[Apri cartella]] (folder sesji).
- (15) [[=Registro di audit]]: czynności sesji na bieżąco. Przełącznik [[=Sempre in primo piano]] utrzymuje okno nad innymi.

![Przeglądarka śledcza na www.bbc.com]({IMG}/18_browser_bbc.png)

Przeglądarka śledcza to zwykły Firefox z odizolowanym profilem. Po otwarciu strona wyświetla prośbę o zgodę na ciasteczka: operator decyduje, jak odpowiedzieć, tak jak zrobiłby to każdy użytkownik (w przykładzie wybrano „I do not agree”). Każda wczytana strona jest zapisywana ze źródłem i skrótem.

![Strona gotowa do zabezpieczenia]({IMG}/18b_browser_bbc_pronto.png)

### 4.5 Zrzut całej strony

![Trwa zabezpieczanie całej strony]({IMG}/19_pagina_intera_in_corso.png)

Naciśnij (1) [[▤  Istantanea pagina intera]]. Pojawia się czerwony komunikat (2): strona przewija się sama do końca i jest składana w jeden obraz. Nie używaj przeglądarki, dopóki się nie skończy. Na stronach z nieskończonym przewijaniem (media społecznościowe) zabezpieczana jest tylko już wczytana treść: najpierw przewiń stronę tak daleko, jak trzeba.

![Zrzut utrwalony]({IMG}/20_pagina_intera_fatta.png)

Na koniec licznik (1) rośnie, a dziennik (2) podaje plik `screenshots/…_pagina.png` z jego skrótem SHA-256.

### 4.6 Zamknięcie i zapieczętowanie sesji

Naciśnij [[■  Chiudi e sigilla la sessione]]. WebSnex zamyka przeglądarkę, zapisuje manifest ze skrótem każdego pliku sesji, zamawia znacznik czasu (i podpis, jeśli jest włączony), wszystko sprawdza i zapisuje zamknięcie w dzienniku.

![Sesja zapieczętowana]({IMG}/21_sessione_sigillata.png)

Stan (1) zmienia się na *[[=sigillata]]*. (2) [[⎙  Report PDF]] tworzy raport PDF sprawy, (3) [[Apri cartella]] otwiera folder sesji; dziennik (4) pokazuje wynik znacznika czasu i pieczęci. Okno sesji można teraz zamknąć.

### 4.7 Kontrola i przeglądanie sprawy

![Sprawa na stronie Sprawy]({IMG}/22_casi_aperto.png)

Na stronie [[=Casi]] zaznacz sprawę na liście (1): po prawej (2) jej szczegóły. Polecenia:

- (3) [[＋  Nuovo caso]].
- (4) [[▶  Apri e continua il caso]]: sprawa staje się bieżącą sprawą, aby dodać kolejne sesje.
- (5) [[◉  Consulta (sola lettura)]]: sesje, dowody i dzienniki sprawy bez możliwości ich zmiany.
- (6) [[Apri cartella]]: folder sprawy.
- (7) [[⛓  Controlla i registri del caso]]: przelicza łańcuch dziennika audytu, manifesty każdej sesji oraz, jeśli istnieje, pieczęć.
- (8) [[Verifica il sigillo]]: dla zapieczętowanej sprawy ponownie sprawdza każdy plik względem `seal.json`.
- (9) [[⏱  Marca temporale mancante]]: zamawia znacznik czasu dla zamkniętych sesji, które go nie otrzymały (TSA niedostępna przy zamknięciu).
- (10) [[▣  Archivia (zip + hash)…]] i (11) [[⇪  Esporta (zip + hash)…]]: dla spraw zapieczętowanych (punkty 4.9 i 6).
- (12) [[✕  Elimina il caso…]]: trwale usuwa otwartą sprawę; usunięcie zostaje odnotowane w rejestrze spraw.
- (13) [[⛓  Chiudi e sigilla il caso…]].

![Dzienniki sprawdzone]({IMG}/23_registri_controllati.png)

Po (1) [[⛓  Controlla i registri del caso]] pasek (2) pokazuje wynik: zielony, jeśli wszystko jest nienaruszone. Kliknięcie paska otwiera szczegóły kontroli.

![Przeglądanie tylko do odczytu]({IMG}/24_consultazione.png)

[[◉  Consulta (sola lettura)]] otwiera sprawę w osobnym oknie: (1) sesje, dane sprawy i dziennik audytu; (2) zawartość wybranego elementu, z godziną, rodzajem i plikiem; (3) dane wybranego pliku (ścieżka, rozmiar, zapisany skrót, zdarzenie w dzienniku), a poniżej podgląd z wynikiem sprawdzenia skrótu. (4) [[Apri una copia con il programma predefinito]] otwiera kopię pliku (oryginał nigdy nie jest zmieniany); (5) [[⛓  Controlla il registro]] przelicza łańcuch dziennika audytu.

### 4.8 Zamknięcie i zapieczętowanie sprawy

Po zakończeniu zabezpieczeń zaznacz sprawę i naciśnij [[⛓  Chiudi e sigilla il caso…]].

![Potwierdzenie pieczęci]({IMG}/25_conferma_sigillo.png)

Okno potwierdzenia wyjaśnia, co się stanie: WebSnex sprawdza dziennik audytu i skróty wszystkich sesji, tworzy w folderze `reports` ostateczne raporty PDF (jeden dla sprawy i po jednym dla każdej sesji), zapisuje `seal.json` ze skrótem każdego pliku i odnotowuje pieczęć w dzienniku. Następnie pliki stają się tylko do odczytu, a sprawa nie przyjmuje już sesji. Naciśnij (1) [[=Sigilla il caso]] (lub (2) [[=Annulla]], aby anulować).

Przy włączonym znaczniku czasu (karta [[=Tempo e firma]]) WebSnex żąda też znacznika czasu RFC 3161 dla `seal.json` (`seal.json.tsr`): data zapieczętowania, a wraz z nią raporty, dziennik audytu i skrót każdego pliku, jest poświadczona przez TSA i weryfikowalna także bez sieci. Jeśli żadna TSA nie odpowie, sprawa i tak zostaje zapieczętowana, a dziennik to odnotowuje.

![Sprawa zapieczętowana]({IMG}/26_caso_sigillato.png)

Sprawa jest widoczna jako [[=■ SIGILLATO]] na liście (1), ze szczegółami (2). Przyciski (3) [[Verifica il sigillo]] i (4) [[▣  Archivia (zip + hash)…]] są teraz aktywne; wiersz stanu (5) podaje skrót `seal.json` i folder raportów.

![Weryfikacja pieczęci]({IMG}/27_verifica_sigillo.png)

[[Verifica il sigillo]] ponownie sprawdza każdy plik sprawy względem `seal.json` i pokazuje wynik.

### 4.9 Archiwizacja sprawy

Zaznacz zapieczętowaną sprawę i naciśnij [[▣  Archivia (zip + hash)…]].

![Potwierdzenie archiwizacji]({IMG}/28_conferma_archivio.png)

Sprawa jest sprawdzana (pieczęć i skróty), kompresowana do pliku zip, ponownie odczytywana plik po pliku względem `seal.json` i przenoszona do archiwum spraw (`cases\_archivio`) ze skrótem SHA-256 i kartą z podstawowymi informacjami. Naciśnij (1) [[=Archivia]].

![Sprawa zarchiwizowana]({IMG}/29_archiviato.png)

Wiersz stanu (1) podaje utworzony plik zip i jego skrót. Sprawa znika z listy spraw otwartych i zapieczętowanych.

![Filtr Archiwum]({IMG}/30_archivio.png)

Z filtrem (1) [[=Archivio]] lista (2) pokazuje zarchiwizowane sprawy, a (3) ich szczegóły. Stąd: (4) [[◉  Consulta (sola lettura)]] otwiera kopię rozpakowaną ze sprawdzonego pliku zip, (5) [[Verifica lo zip]] ponownie sprawdza archiwum, (6) [[⇪  Esporta (zip + hash)…]] kopiuje plik zip do wybranego folderu (na przykład na nośnik do przekazania) wraz ze skrótem i poświadczeniem PDF.

Zabezpieczenie demonstracyjne jest zakończone.

## 5. Zawartość folderu sprawy

```
cases\
  DEMO-001-2026\                    sprawa
    case.json                       dane sprawy
    audit.jsonl                     dziennik audytu powiązany łańcuchem skrótów
    20261213-191521\                sesja (data i godzina otwarcia)
      screenshots\                  zrzuty (…_visibile.png, …_pagina.png)
      html\                         źródła stron (DOM)
      network\                      dziennik HTTP, DNS, whois, traceroute (pcapng i HAR, jeśli włączone)
      downloads\                    pobrane pliki
      video\                        film sesji, jeśli włączony
      manifest.json                 skróty wszystkich plików sesji
      manifest.json.sha256
      manifest.json.tsr             znacznik czasu RFC 3161
      manifest.json.p7s             podpis operatora, jeśli włączony
      tool-actions.jsonl            działania WebSnex w przeglądarce (polecenia, skrypty, czasy)
    reports\                        ostateczne raporty PDF (sprawa i sesje), z .sha256
    seal.json, .sha256, .tsr        pieczęć sprawy
  _archivio\DEMO-001-2026\          po archiwizacji: zip, skrót i karta
  _registro-casi.jsonl              rejestr usunięć, archiwizacji, eksportów
```

Każdy wiersz `audit.jsonl` zawiera godzinę UTC i lokalną, sesję, operatora, nazwę komputera, użytkownika Windows, czytelny opis czynności i skrót poprzedniego wiersza. Raporty PDF zawierają dane sprawy, operatora, użytą konfigurację, zapisy sieciowe, listę dowodów ze skrótami, pełny dziennik audytu oraz wynik znacznika czasu i podpisu.

Schemat podsumowuje, jak chronione są dowody, od pozyskania do weryfikacji przez odbiorcę sprawy:

![Jak WebSnex chroni dowody]({IMG}/31_schema_protezione.png)

## 6. Co WebSnex robi na stronie

Dowód internetowy jest wiarygodny, jeśli da się odróżnić to, co było na stronie, od tego, co zrobiło narzędzie. WebSnex dokumentuje to na trzy sposoby: ta sekcja wymienia wszystko, co robi; każda sesja zawiera `tool-actions.jsonl` z każdym poleceniem wysłanym do przeglądarki (czas z dokładnością do milisekundy, karta, działanie, skrót SHA-256 i pełny tekst każdego skryptu uruchomionego na stronie); w HAR każde żądanie mówi, skąd pochodzi. Plik trafia do manifestu sesji, jest więc podpisany i opatrzony znacznikiem czasu razem z innymi dowodami, a raport sesji podsumowuje go w rozdziale „Ślad narzędzia”.

**Na odwiedzanej stronie**

| Działanie | Kiedy | Wpływ na stronę |
|---|---|---|
| Odczyt adresu, tytułu i karty na pierwszym planie | przy każdym zabezpieczeniu i każdym wczytaniu strony | brak: odczytuje `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Źródło strony | na żądanie i, jeśli włączone, przy każdym wczytaniu strony | brak: odczytuje DOM (`outerHTML`) |
| Zrzut widocznego obszaru | na żądanie i, jeśli włączone, przy każdym wczytaniu strony | brak: obraz tworzy przeglądarka, bez skryptu na stronie |
| Zrzut całej strony | na żądanie | **tymczasowy**, zob. niżej |
| Otwarcie adresu | adres początkowy lub adres wpisany w oknie sesji | nawigacja, jak adres wpisany przez użytkownika |
| Przechwytywanie wideo | na żądanie | **tymczasowy**, zob. niżej |

*Cała strona.* Strona przewija się od góry do końca już wczytanej treści, ekran po ekranie, z oczekiwaniem 600 ms i do 2,5 s na widoczne obrazy. Elementy „sticky” stają się statyczne, a elementy „fixed” (paski, czaty, banery) są ukrywane od drugiego ekranu, za pomocą stylów inline. Na koniec style i pozycja przewinięcia wracają do stanu wyjściowego; liczba zmienionych elementów jest w dzienniku audytu i w raporcie. Przewijanie może sprawić, że strona wczyta więcej treści (obrazy wczytywane, gdy stają się widoczne, nieskończone przewijanie): są to prawdziwe żądania strony, wywołane przewijaniem, i w HAR mają `during_tool_action`.

*Wideo.* WebSnex rysuje ponumerowane ramki na filmach, aby operator wybrał, który przechwycić, a potem je usuwa; przeładowuje stronę, przewija wideo na początek, włącza dźwięk i uruchamia odtwarzanie. Nagrywanie (MediaRecorder) działa w osobnym świecie JavaScript (sandbox), którego skrypty strony nie widzą. Jeśli oryginalny plik jest dostępny, jest pobierany poza przeglądarką, tą samą ścieżką sieciową i z ciasteczkami sesji.

WebSnex nie klika, nie wypełnia formularzy i nie akceptuje banerów: robi to operator w przeglądarce, tak jak użytkownik.

**Co może zauważyć strona.** Przeglądarka śledcza to Firefox ESR z nowym profilem: bez historii, bez wcześniejszych ciasteczek, z wyłączoną pamięcią podręczną, jeśli wybrano, z preferowanymi językami i rozmiarem okna z konfiguracji. Firefox sterowany przez WebDriver zgłasza `navigator.webdriver = true`, jak wymaga standard W3C: strona może więc poznać, że przeglądarka jest zautomatyzowana. WebSnex tego nie ukrywa, bo musiałby w tym celu zmienić przeglądarkę.

**W HAR** każdy wpis ma `_websnex.origin`:

- `page`: żądanie odwiedzanej strony;
- `websnex`: karta serwisowa WebSnex do sprawdzenia publicznego IP (otwarta w tle, potem zamknięta, niepowiązana ze stronami HAR);
- `browser`: żądanie Firefoksa niezwiązane z żadną kartą.

Ponadto `initiated_by` oznacza nawigacje zlecone przez WebSnex (adres operatora, przeładowanie dla wideo), a `during_tool_action` żądania rozpoczęte, gdy działanie WebSnex zmieniało stronę.

**Poza przeglądarką** (nie w HAR; zapisane w `tool-actions.jsonl` i w dzienniku audytu):

- NTP do wybranego serwera, do kontroli czasu (także przy uruchomieniu programu);
- DNS, whois i traceroute strony początkowej, jeśli włączone (whois idzie przez Tor, gdy używany jest Tor);
- sprawdzenie wyjścia Tor przez check.torproject.org;
- znacznik czasu RFC 3161: do TSA trafia tylko skrót manifestu lub pieczęci, bez treści;
- pobranie oryginalnego pliku wideo przy przechwytywaniu wideo.

Komponenty (Firefox ESR, Tor, Wireshark) są pobierane tylko wtedy, gdy operator o to poprosi na karcie [[=Componenti]].

## 7. Dobre praktyki i częste problemy

- **Firefox ESR**: dla powtarzalnych zabezpieczeń pobierz Firefoksa ESR na karcie [[=Componenti]]: wersja pozostaje stała i jest zapisywana w dzienniku.
- **Czas komputera**: jeśli wskaźnik *[[=ORA]]* jest żółty lub czerwony, popraw zegar Windows przed zabezpieczaniem.
- **Banery i prośby o logowanie**: odpowiadaj w przeglądarce śledczej tak, jak zrobiłby to użytkownik; dokonane wybory pozostają w dzienniku HTTP i w źródłach.
- **Strony z nieskończonym przewijaniem**: przed zrzutem całej strony przewiń ją tak daleko, jak trzeba.
- **TSA niedostępna**: sesja i tak się zamyka; zamów znacznik później przyciskiem [[⏱  Marca temporale mancante]].
- **Język**: można go zmienić tylko przy zamkniętej przeglądarce śledczej.
- **Eksport**: aby przekazać sprawę, użyj [[⇪  Esporta (zip + hash)…]]: do pliku zip dołączany jest jego skrót i poświadczenie PDF.
- **Weryfikacja otrzymanej sprawy**: odbiorca otwiera kartę [[=Casi]], naciska [[🛡  Verifica un caso ricevuto…]] i wybiera plik zip (z jego `.sha256` i poświadczeniem PDF obok). Bez sieci WebSnex ponownie sprawdza skrót pliku zip i porównuje go z poświadczeniem, następnie `seal.json`, łańcuch dziennika audytu, skrót każdego pliku, manifesty sesji z podpisem i znacznikiem czasu RFC 3161, oraz wiąże certyfikaty z zaufanymi certyfikatami głównymi Windows lub z folderem `trust` obok programu (gdzie można dodać na przykład certyfikat główny TSA). Wynik jest zielony lub czerwony, ze szczegółami; unieważnienia certyfikatów (CRL/OCSP) nie da się sprawdzić bez sieci.
- **Przenośność**: skopiuj cały folder programu; sprawy podążają za miejscem wskazanym w [[=Destinazione]].
