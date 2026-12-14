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

Przy pierwszym uruchomieniu WebSnex pyta o język. Wybór dotyczy interfejsu i raportów PDF i można go zmienić w dowolnej chwili na karcie Ogólne konfiguracji.

![Wybór języka przy pierwszym uruchomieniu](../img/pl/01_lingua.png)

Następnie pojawiają się zastrzeżenia w wybranym języku. Przeczytaj je do końca: przycisk «Akceptuję» (1) uruchamia program i zapisuje zaakceptowaną wersję w `config.json`; przycisk «Odrzucam» (2) zamyka program. Jeśli tekst zmieni się w przyszłej wersji, pytanie pojawi się ponownie. Tekst można przeczytać ponownie przyciskiem «Zastrzeżenie» na karcie Ogólne.

![Zastrzeżenia](../img/pl/02_disclaimer.png)

## 2. Okno główne

![Okno główne](../img/pl/03_principale.png)

Okno główne ma trzy części: kolumnę poleceń po lewej, obszar roboczy pośrodku i pasek stanu na dole.

**Praca** (u góry po lewej):

- (1) «Sprawy»: lista spraw z poleceniami do ich otwierania, przeglądania, kontroli, pieczętowania, archiwizowania i eksportowania.
- (2) «Bieżąca sprawa»: dane bieżącej sprawy i uruchomienie nowej sesji w przeglądarce śledczej.
- (3) «Konfiguracja»: karty ustawień (rozdział 3).

**Narzędzia**:

- (4) «Zapisz konfigurację»: zapisuje ustawienia w `config.json`. Są one zapisywane także przy rozpoczęciu każdej sesji i przy zamknięciu programu.
- (5) «Otwórz folder spraw»: otwiera folder spraw w Eksploratorze plików.
- (6) «Podręcznik»: otwiera tę instrukcję w oknie, ze spisem rozdziałów i wyszukiwaniem (Ctrl+F).

**Weryfikacje**:

- (7) «Porównaj czas z NTP»: porównuje zegar komputera z serwerem NTP podanym na karcie Czas i podpis i pokazuje różnicę.
- (8) «Odśwież stan komponentów»: ponownie wyszukuje Firefoksa i pozostałe komponenty (przydatne po pobraniu).

**Stan** (9): pięć wskaźników pokazuje, czy wszystko jest gotowe. *GECKO* to znaleziona wersja Firefoksa, *KANAŁ* jej kanał wydań (do powtarzalnych zabezpieczeń zalecany jest ESR), *SIEĆ* wyjście sieciowe przeglądarki śledczej, *CZAS* różnica zegara względem NTP, *DYSK* informuje, czy folder spraw jest zapisywalny. Zielony = w porządku, żółty = do sprawdzenia, czerwony = do poprawienia.

W nagłówku pole (10) pokazuje numer bieżącej sprawy, a po prawej (11) stan przeglądarki śledczej (zatrzymana, uruchamianie, trwa zabezpieczanie, zamykanie). Dolny pasek (12) pokazuje wynik ostatniej czynności; po prawej znajdują się system operacyjny i dane kontaktowe autora.

Karty konfiguracji i bieżąca sprawa pokazują także pięć ramek podsumowania: sprawa, operator, silnik (wersja Firefoksa), wyjście sieciowe i zegar. To, czego jeszcze brakuje, jest zaznaczone na żółto.

## 3. Konfiguracja

Naciśnij (3) «Konfiguracja» i wybierz kartę. Poniżej opisano każdą kartę ze wszystkimi elementami. Przykład w tej instrukcji używa: logo i nagłówka organizacji, podpisu manifestu **wyłączonego** (brak wczytanego certyfikatu), archiwum HAR i filmu **wyłączonych**, wszystkiego innego według ustawień domyślnych.

### 3.1 Ogólne

![Karta Ogólne](../img/pl/04_generale.png)

Ramka **Nagłówek raportów**: logo i trzy wiersze firmy, instytucji lub jednostki operatora. Pojawiają się w dużym rozmiarze na okładce raportów PDF i w małym w nagłówku każdej strony.

- (1) Karta Ogólne.
- (2) Logo: ścieżka do logo. Wybiera się je przyciskiem (3) «Przeglądaj…» (PNG lub JPG; zalecane przezroczyste tło). Plik jest kopiowany do folderu `branding` programu, a jego skrót zapisywany w raporcie. W przykładzie jest to logo OSInt Info.
- (4) Podgląd wybranego logo.
- (5) Wiersz 1, (6) Wiersz 2, (7) Wiersz 3: wiersze nagłówka, na przykład instytucja, jednostka i siedziba. W przykładzie wiersz 1 to „OSInt Info”, a pozostałe są puste.
- (8) «Usuń logo»: usuwa logo z raportów.

Ramka **Sprawy**: przypomnienie, jak działają sprawy (pozostają otwarte, dopóki nie zamkniesz ich i nie zapieczętujesz na stronie Sprawy).

Ramka **Język**:

- (9) Język interfejsu i raportów PDF. Zmiana działa od razu (okno jest odbudowywane w nowym języku); już utworzone raporty zachowują swój język. Podczas sesji zabezpieczania języka nie można zmienić.
- (10) «Zastrzeżenie»: ponownie wyświetla zastrzeżenia zaakceptowane przy pierwszym uruchomieniu.

### 3.2 Miejsce docelowe

![Karta Miejsce docelowe](../img/pl/05_destinazione.png)

- (1) Karta Miejsce docelowe.
- (2) Folder: gdzie powstają sprawy. Każda sprawa ma własny folder z dziennikiem audytu (`audit.jsonl`); w nim każda sesja ma folder z datą i godziną, nigdy nieużywany ponownie. Puste = folder `cases` obok programu.
- (3) «Przeglądaj…»: wybiera inne miejsce (na przykład dysk zewnętrzny przeznaczony na dowody).

### 3.3 Ścieżka sieciowa

![Karta Ścieżka sieciowa](../img/pl/06_rete.png)

Ramka **Skąd wychodzisz**: jak przeglądarka śledcza wychodzi do sieci. Proxy dotyczy wyłącznie przeglądarki śledczej, a nie reszty komputera.

- (1) Karta Ścieżka sieciowa.
- (2) **Wyjście**: brak (bezpośrednio), *HTTP*, *SOCKS5* lub *Tor*. Przy *Tor* WebSnex korzysta z usługi Tor już działającej na komputerze (SOCKS5 na 127.0.0.1:9050, jeśli nie podano inaczej) lub uruchamia Tora pobranego na karcie Komponenty i zatrzymuje go na końcu sesji.
- (3) Host i (4) Port proxy (przy Tor mogą pozostać puste).
- (5) SOCKS5: nazwy rozwiązuje proxy (bez wycieku DNS): przy proxy SOCKS5 również nazwy stron rozwiązuje proxy, więc żadne zapytanie DNS nie wychodzi z komputera.
- (6) Używany VPN: dowolny tekst (na przykład dostawca i miasto) zapisywany w dzienniku audytu. WebSnex nie zarządza VPN: odnotowuje go.
- (7) **DNS**: serwer DNS. system używa serwera komputera (zwykle routera); *Google*, *Cloudflare*, *Quad9* to serwery publiczne; własny używa adresów wpisanych w (8). Serwer publiczny służy do zapisu DNS strony i do kopii pakietów; bez kopii pakietów przeglądarka używa DNS-over-HTTPS tego samego dostawcy. Przy proxy rozwiązującym nazwy decyduje proxy. Użyty serwer jest zapisywany w dzienniku audytu. W przykładzie: *Google*.
- (8) Własny DNS: jeden lub dwa adresy IP, przy wyborze własny.

Ramka **Migawka sieci**: przed przeglądaniem WebSnex utrwala w sprawie stan sieci w tym momencie.

- (9) Publiczny adres IP wyjścia: adres IP, z którym przeglądarka wychodzi do Internetu, widziany przez samą przeglądarkę (a więc za tym samym proxy lub VPN).
- (10) Usługa IP: usługa zwracająca publiczny adres IP (domyślnie `https://api.ipify.org`).
- (11) Adresy IP witryny (DNS), (12) Abonent domeny (whois), (13) Trasa do witryny (traceroute): zapisy dotyczące strony startowej, zapisywane ze skrótem w folderze `network` sesji. DNS i traceroute są wykonywane z komputera: przy aktywnym proxy są pomijane, aby nie ujawnić prawdziwego IP.

Ramka **Surowy ruch**:

- (14) Kopia pakietów przeglądarki śledczej w formacie pcapng: oprócz dziennika HTTP kopia pakietów wyłącznie przeglądarki śledczej (ruch innych programów nigdy nie trafia do pliku). Przechwytywanie wykonuje pktmon, wbudowany w Windows, i wymaga uprawnień administratora: przy rozpoczęciu sesji Windows prosi o potwierdzenie. Wyłączone w przykładzie.
- (15) Zapisz też klucze TLS sesji: razem z kopią pakietów klucze pozwalające odczytać zaszyfrowany ruch w Wiresharku.

Poniżej wiersz informuje, czy przechwytywanie pakietów jest dostępne na tym komputerze.

### 3.4 Dowody

![Karta Dowody](../img/pl/07_prove.png)

Ramka **Co można zabezpieczyć**: przyciski dostępne w oknie sesji. Każdy plik jest pieczętowany skrótem w chwili powstania.

- (1) Karta Dowody.
- (2) Zrzut widocznego obszaru (PNG): część strony widoczna w oknie przeglądarki.
- (3) Zrzut całej strony (PNG): cała strona, od góry do dołu.
- (4) Źródło strony takie, jakie jest w przeglądarce (DOM): kod HTML strony w postaci zbudowanej przez przeglądarkę.
- (5) Automatyczny zrzut przy każdej załadowanej stronie: automatyczny zrzut każdej nowej strony.

Ramka **Rejestracja ciągła**: co jest zapisywane automatycznie przez całą sesję.

- (6) Źródło i skrót każdej załadowanej strony.
- (7) Pobrane pliki w folderze sesji, ze skrótem.
- (8) Dziennik HTTP: każde żądanie i odpowiedź, z nagłówkami i czasami (`network/http-log.jsonl`).
- (9) Archiwum HAR 1.2, z treściami odpowiedzi: tworzone przy zamknięciu na podstawie dziennika HTTP. **Wyłączone** w przykładzie.
- (10) Nagranie sesji (okno przeglądarki): nagrywa tylko okno przeglądarki śledczej, nawet gdy jest zasłonięte innymi oknami. **Wyłączone** w przykładzie.
- (11) Klatki/s: klatki na sekundę filmu (od 1 do 30, zalecane 10-15).

### 3.5 Pieczęcie

![Karta Pieczęcie](../img/pl/08_sigilli.png)

- (1) Karta Pieczęcie.
- (2) SHA-256 jest zawsze obliczany dla każdego dowodu.
- (3) Dodaj SHA-1 i (4) Dodaj MD5: dodatkowe skróty dla laboratoriów, które ich jeszcze wymagają (same w sobie już nie wystarczają).
- (5) Dziennik audytu połączony łańcuchem skrótów: każdy wiersz dziennika zawiera skrót poprzedniego; usunięcie lub zmiana wiersza przerywa łańcuch.
- (6) Manifest ze skrótami przy zamknięciu (manifest.json + .sha256): przy zamknięciu sesji lista wszystkich jej plików ze skrótami. Znacznik czasu i podpis dotyczą tego pliku.

### 3.6 Czas i podpis

![Karta Czas i podpis](../img/pl/09_tempo_firma.png)

Ramka **Pewny czas**:

- (1) Karta Czas i podpis.
- (2) Porównaj zegar komputera z NTP: przy otwarciu każdego zabezpieczenia zegar komputera jest porównywany z serwerem NTP, a różnica zapisywana. Godziny zawsze zapisuje się w UTC i w czasie lokalnym.
- (3) Serwer NTP (domyślnie `pool.ntp.org`) i (4) wynik ostatniego porównania.

Ramka **Znacznik czasu i podpis**:

- (5) Znacznik czasu RFC 3161 na manifeście: TSA (urząd znakowania czasem) poświadcza, że manifest istniał o tej godzinie. Tworzony jest plik `manifest.json.tsr` i od razu sprawdzany. Do TSA wysyłany jest tylko skrót manifestu, z komputera, a nie przez proxy przeglądarki.
- (6) Usługa TSA: adres głównej TSA (domyślnie `https://freetsa.org/tsr`).
- (7) Zapasowe TSA: inne TSA oddzielone spacjami, próbowane po kolei, jeśli główna nie odpowiada. Jeśli żadna nie odpowie, znacznik można zamówić później na stronie Sprawy («Brakujący znacznik czasu»), a przy zamykaniu sprawy następuje ponowna próba.
- (8) Podpis manifestu (odłączony CMS / PKCS#7): podpisuje manifest certyfikatem operatora (`manifest.json.p7s`). **Wyłączone** w przykładzie: nie wczytano certyfikatu.
- (9) Certyfikat: plik .p12 / .pfx operatora. Hasło jest pobierane przy każdej sesji i nigdy nie jest zapisywane.
- (10) «Sprawdź TSA»: prosi każdą podaną TSA o testowy znacznik i pokazuje, które odpowiadają.
- (11) «Sprawdź certyfikat…»: otwiera certyfikat z hasłem i pokazuje właściciela, wystawcę i datę ważności.
- (12) Wynik testów. W przykładzie odpowiedziały wszystkie TSA (✔).

Jeśli podpis jest włączony, ale certyfikat nie otwiera się przy rozpoczęciu sesji, WebSnex proponuje kontynuowanie **bez podpisu**: wybór jest zapisywany, a raporty oznaczają sesję jako „niepodpisaną z wyboru operatora”.

### 3.7 Przeglądarka

![Karta Przeglądarka](../img/pl/10_browser.png)

Ramka **Silnik Gecko**:

- (1) Karta Przeglądarka.
- (2) **firefox.exe**: Firefox, który zostanie użyty. Puste = przenośny Firefox ESR pobrany na karcie Komponenty; w przeciwnym razie ten zainstalowany na komputerze.
- (3) Wersja, kompilacja i pochodzenie znalezionego Firefoksa (zielony = ESR).

Ramka **Odizolowany profil**: przeglądarka śledcza nigdy nie dotyka twojego Firefoksa. Uruchamia się z pustym profilem, bez historii, ciasteczek, rozszerzeń, telemetrii i aktualizacji.

- (4) Profil: jednorazowy (usuwany przy zamknięciu) lub zachowaj w sprawie (gdy potrzebne są ciasteczka i pamięć podręczna sesji).
- (5) Bez pamięci podręcznej na dysku.
- (6) Języki: preferowane języki wysyłane do stron (nagłówek Accept-Language).
- (7) Szerokość i (8) Wysokość okna przeglądarki śledczej, w pikselach.

### 3.8 Komponenty

![Karta Komponenty](../img/pl/11_componenti.png)

- (1) Karta Komponenty.
- (2) **Przenośny Firefox ESR**: wersja, folder, data pobrania i skrót SHA-512 silnika przeglądarki śledczej. Jest pobierany od Mozilli do folderu `tools`, porównywany ze skrótem opublikowanym przez Mozillę i rozpakowywany bez instalowania czegokolwiek. Pozostaje w pobranej wersji.
- (3) «Pobierz / zaktualizuj» pobiera lub aktualizuje komponent; «Usuń» go usuwa; (4) «Otwórz folder tools» otwiera folder komponentów.
- (5) **pktmon**: przechwytywanie pakietów wbudowane w Windows 10 (2004 i nowsze) i Windows 11. Bez sterowników do instalowania.
- (6) **Wireshark** (opcjonalny): służy do odczytu przechwyconych plików pcapng. Jest pobierany, sprawdzany opublikowanym skrótem SHA-256 i rozpakowywany do `tools` bez instalacji.
- (7) **Tor · Expert Bundle**: potrzebny do wyjścia *Tor*, jeśli Tor nie działa już na komputerze. Jest pobierany z dist.torproject.org, sprawdzany i rozpakowywany do `tools/tor`.

![Karta Komponenty, dolna część](../img/pl/11b_componenti_basso.png)

Na dole karty: stan Tora (1) z przyciskami (2) i przypomnienie (3) **Wszystko w jednym folderze**: WebSnex niczego nie instaluje w systemie, a jego folder można skopiować na inny komputer lub pamięć USB.

### 3.9 Zapisanie konfiguracji

![Konfiguracja zapisana](../img/pl/12_salvata.png)

Naciśnij (1) «Zapisz konfigurację»: dolny pasek (2) potwierdza zapis.

## 4. Pełny przykład: zabezpieczenie www.bbc.com

Cała ścieżka: nowa sprawa, sesja w przeglądarce śledczej na https://www.bbc.com/, zrzut całej strony, zamknięcie i zapieczętowanie sesji, kontrola, zamknięcie i zapieczętowanie sprawy, archiwizacja.

### 4.1 Nowa sprawa

![Strona Sprawy, jeszcze pusta](../img/pl/13_casi_vuoto.png)

Otwórz stronę «Sprawy» z menu po lewej i naciśnij (1) «Nowa sprawa». Filtr (2) pokazuje wszystkie sprawy, tylko otwarte, tylko zapieczętowane lub archiwum; (3) wskazuje używany folder.

WebSnex przechodzi do strony Bieżąca sprawa z pustymi polami.

![Dane sprawy i operatora](../img/pl/14_caso_compilato.png)

Ramka **Sprawa**: te dane identyfikują sprawę, nadają nazwę jej folderowi i są powtarzane w dzienniku audytu przy każdej sesji. Po pierwszej sesji nie można ich już zmienić. Pola oznaczone * są obowiązkowe.

- (1) Numer *: numer postępowania lub teczki (w przykładzie DEMO-001/2026).
- (2) Przedmiot *: czego dotyczy sprawa.
- (3) Zlecone przez: organ sądowy lub zleceniodawca.
- (4) Zlecenie: akt i data zlecenia lub upoważnienia.
- (5) Strony: osoby, których dotyczy sprawa.
- (6) Uwagi: postawione pytanie, odniesienia.

Ramka **Kto wykonuje**: osoba siedząca przy przeglądarce. Każdy wiersz dziennika zawiera jej nazwisko, nazwę komputera i użytkownika Windows.

- (7) Operator *: imię i nazwisko.
- (8) Funkcja, (9) Numer służbowy, (10) Jednostka / kancelaria, (11) Kontakt.

Następnie naciśnij (12) «Utwórz sprawę z tymi danymi». Możesz też od razu nacisnąć (13) «Rozpocznij nową sesję w przeglądarce»: sprawa zostanie utworzona z wpisanymi danymi. (14) «Raport PDF sprawy» w dowolnej chwili tworzy raport PDF sprawy ze wszystkimi sesjami.

### 4.2 Sprawa utworzona

![Sprawa utworzona](../img/pl/15_caso_creato.png)

Sprawa staje się bieżącą sprawą: jej numer pojawia się w polu (2) nagłówka, a dolny pasek (3) potwierdza utworzony folder. Przycisk (1) «Rozpocznij nową sesję w przeglądarce» miga: to następny krok.

### 4.3 Nowa sesja

![Okno Nowa sesja](../img/pl/16_nuova_sessione.png)

Po naciśnięciu «Rozpocznij nową sesję w przeglądarce» WebSnex pyta o:

- (1) Miejsce *: gdzie odbywa się sesja (w przykładzie „Werona (demo)”).
- (2) Obecni: inne obecne osoby (puste = nikt).
- (3) Adres do otwarcia *: strona, od której startuje przeglądarka śledcza, tutaj `https://www.bbc.com/`. Akceptowane są tylko poprawne adresy http:// i https://.

Wszystko jest zapisywane w dzienniku audytu, manifeście i raporcie. Naciśnij (4) «Otwórz przeglądarkę» (lub (5) Anuluj).

Jeśli podpis manifestu jest włączony, WebSnex prosi teraz o hasło certyfikatu. Jeśli kopia pakietów jest włączona, Windows prosi o potwierdzenie uprawnień administratora dla pktmon.

### 4.4 Okno sesji i przeglądarka śledcza

Przed otwarciem strony WebSnex sprawdza czas w NTP, zapisuje publiczny adres IP wyjścia i wykonuje zapisy dotyczące strony (DNS, whois, traceroute). Następnie otwierają się dwa okna: przeglądarka śledcza i obok okno sterowania sesją.

![Okno sesji](../img/pl/17_sessione_avviata.png)

U góry wyraźnie widoczna bieżąca sprawa, z miejscem i operatorem. Dalej:

- (1) Stan sesji: *w toku*, zamykanie, *zapieczętowana*.
- (2) Zabezpieczone dowody, (3) Żądania HTTP, (4) Czas trwania: liczniki sesji.
- (5) Adres i (6) «Otwórz»: otwierają inny adres w przeglądarce śledczej (także klawiszem Enter). Można też przeglądać strony bezpośrednio w przeglądarce.
- (7) «Zrzut widocznej części», (8) «Zrzut całej strony», (9) «Źródło strony»: utrwalają odpowiedni dowód z otwartej strony.
- (10) «Adnotacja» z tekstem wpisanym w (11): notatka operatora w dzienniku audytu (także klawiszem Enter).
- (12) «Zabezpiecz wideo ze strony»: zabezpiecza film znajdujący się na stronie (oryginalny plik, jeśli to możliwe, w przeciwnym razie nagranie).
- (13) «Zamknij i zapieczętuj sesję» i (14) «Otwórz folder» (folder sesji).
- (15) Dziennik audytu: czynności sesji na bieżąco. Przełącznik Zawsze na wierzchu utrzymuje okno nad innymi.

![Przeglądarka śledcza na www.bbc.com](../img/pl/18_browser_bbc.png)

Przeglądarka śledcza to zwykły Firefox z odizolowanym profilem. Po otwarciu strona wyświetla prośbę o zgodę na ciasteczka: operator decyduje, jak odpowiedzieć, tak jak zrobiłby to każdy użytkownik (w przykładzie wybrano „I do not agree”). Każda wczytana strona jest zapisywana ze źródłem i skrótem.

![Strona gotowa do zabezpieczenia](../img/pl/18b_browser_bbc_pronto.png)

### 4.5 Zrzut całej strony

![Trwa zabezpieczanie całej strony](../img/pl/19_pagina_intera_in_corso.png)

Naciśnij (1) «Zrzut całej strony». Pojawia się czerwony komunikat (2): strona przewija się sama do końca i jest składana w jeden obraz. Nie używaj przeglądarki, dopóki się nie skończy. Na stronach z nieskończonym przewijaniem (media społecznościowe) zabezpieczana jest tylko już wczytana treść: najpierw przewiń stronę tak daleko, jak trzeba.

![Zrzut utrwalony](../img/pl/20_pagina_intera_fatta.png)

Na koniec licznik (1) rośnie, a dziennik (2) podaje plik `screenshots/…_pagina.png` z jego skrótem SHA-256.

### 4.6 Zamknięcie i zapieczętowanie sesji

Naciśnij «Zamknij i zapieczętuj sesję». WebSnex zamyka przeglądarkę, zapisuje manifest ze skrótem każdego pliku sesji, zamawia znacznik czasu (i podpis, jeśli jest włączony), wszystko sprawdza i zapisuje zamknięcie w dzienniku.

![Sesja zapieczętowana](../img/pl/21_sessione_sigillata.png)

Stan (1) zmienia się na *zapieczętowana*. (2) «Raport PDF» tworzy raport PDF sprawy, (3) «Otwórz folder» otwiera folder sesji; dziennik (4) pokazuje wynik znacznika czasu i pieczęci. Okno sesji można teraz zamknąć.

### 4.7 Kontrola i przeglądanie sprawy

![Sprawa na stronie Sprawy](../img/pl/22_casi_aperto.png)

Na stronie Sprawy zaznacz sprawę na liście (1): po prawej (2) jej szczegóły. Polecenia:

- (3) «Nowa sprawa».
- (4) «Otwórz i kontynuuj sprawę»: sprawa staje się bieżącą sprawą, aby dodać kolejne sesje.
- (5) «Przeglądaj (tylko odczyt)»: sesje, dowody i dzienniki sprawy bez możliwości ich zmiany.
- (6) «Otwórz folder»: folder sprawy.
- (7) «Sprawdź dzienniki sprawy»: przelicza łańcuch dziennika audytu, manifesty każdej sesji oraz, jeśli istnieje, pieczęć.
- (8) «Zweryfikuj pieczęć»: dla zapieczętowanej sprawy ponownie sprawdza każdy plik względem `seal.json`.
- (9) «Brakujący znacznik czasu»: zamawia znacznik czasu dla zamkniętych sesji, które go nie otrzymały (TSA niedostępna przy zamknięciu).
- (10) «Archiwizuj (zip + skrót)…» i (11) «Eksportuj (zip + skrót)…»: dla spraw zapieczętowanych (punkty 4.9 i 6).
- (12) «Usuń sprawę…»: trwale usuwa otwartą sprawę; usunięcie zostaje odnotowane w rejestrze spraw.
- (13) «Zamknij i zapieczętuj sprawę…».

![Dzienniki sprawdzone](../img/pl/23_registri_controllati.png)

Po (1) «Sprawdź dzienniki sprawy» pasek (2) pokazuje wynik: zielony, jeśli wszystko jest nienaruszone. Kliknięcie paska otwiera szczegóły kontroli.

![Przeglądanie tylko do odczytu](../img/pl/24_consultazione.png)

«Przeglądaj (tylko odczyt)» otwiera sprawę w osobnym oknie: (1) sesje, dane sprawy i dziennik audytu; (2) zawartość wybranego elementu, z godziną, rodzajem i plikiem; (3) dane wybranego pliku (ścieżka, rozmiar, zapisany skrót, zdarzenie w dzienniku), a poniżej podgląd z wynikiem sprawdzenia skrótu. (4) «Otwórz kopię w programie domyślnym» otwiera kopię pliku (oryginał nigdy nie jest zmieniany); (5) «Sprawdź dziennik» przelicza łańcuch dziennika audytu.

### 4.8 Zamknięcie i zapieczętowanie sprawy

Po zakończeniu zabezpieczeń zaznacz sprawę i naciśnij «Zamknij i zapieczętuj sprawę…».

![Potwierdzenie pieczęci](../img/pl/25_conferma_sigillo.png)

Okno potwierdzenia wyjaśnia, co się stanie: WebSnex sprawdza dziennik audytu i skróty wszystkich sesji, tworzy w folderze `reports` ostateczne raporty PDF (jeden dla sprawy i po jednym dla każdej sesji), zapisuje `seal.json` ze skrótem każdego pliku i odnotowuje pieczęć w dzienniku. Następnie pliki stają się tylko do odczytu, a sprawa nie przyjmuje już sesji. Naciśnij (1) Zapieczętuj sprawę (lub (2) Anuluj, aby anulować).

Przy włączonym znaczniku czasu (karta Czas i podpis) WebSnex żąda też znacznika czasu RFC 3161 dla `seal.json` (`seal.json.tsr`): data zapieczętowania, a wraz z nią raporty, dziennik audytu i skrót każdego pliku, jest poświadczona przez TSA i weryfikowalna także bez sieci. Jeśli żadna TSA nie odpowie, sprawa i tak zostaje zapieczętowana, a dziennik to odnotowuje.

![Sprawa zapieczętowana](../img/pl/26_caso_sigillato.png)

Sprawa jest widoczna jako ZAPIECZĘTOWANA na liście (1), ze szczegółami (2). Przyciski (3) «Zweryfikuj pieczęć» i (4) «Archiwizuj (zip + skrót)…» są teraz aktywne; wiersz stanu (5) podaje skrót `seal.json` i folder raportów.

![Weryfikacja pieczęci](../img/pl/27_verifica_sigillo.png)

«Zweryfikuj pieczęć» ponownie sprawdza każdy plik sprawy względem `seal.json` i pokazuje wynik.

### 4.9 Archiwizacja sprawy

Zaznacz zapieczętowaną sprawę i naciśnij «Archiwizuj (zip + skrót)…».

![Potwierdzenie archiwizacji](../img/pl/28_conferma_archivio.png)

Sprawa jest sprawdzana (pieczęć i skróty), kompresowana do pliku zip, ponownie odczytywana plik po pliku względem `seal.json` i przenoszona do archiwum spraw (`cases\_archivio`) ze skrótem SHA-256 i kartą z podstawowymi informacjami. Naciśnij (1) Archiwizuj.

![Sprawa zarchiwizowana](../img/pl/29_archiviato.png)

Wiersz stanu (1) podaje utworzony plik zip i jego skrót. Sprawa znika z listy spraw otwartych i zapieczętowanych.

![Filtr Archiwum](../img/pl/30_archivio.png)

Z filtrem (1) Archiwum lista (2) pokazuje zarchiwizowane sprawy, a (3) ich szczegóły. Stąd: (4) «Przeglądaj (tylko odczyt)» otwiera kopię rozpakowaną ze sprawdzonego pliku zip, (5) «Zweryfikuj zip» ponownie sprawdza archiwum, (6) «Eksportuj (zip + skrót)…» kopiuje plik zip do wybranego folderu (na przykład na nośnik do przekazania) wraz ze skrótem i poświadczeniem PDF.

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

![Jak WebSnex chroni dowody](../img/pl/31_schema_protezione.png)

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

Komponenty (Firefox ESR, Tor, Wireshark) są pobierane tylko wtedy, gdy operator o to poprosi na karcie Komponenty.

## 7. Dobre praktyki i częste problemy

- **Firefox ESR**: dla powtarzalnych zabezpieczeń pobierz Firefoksa ESR na karcie Komponenty: wersja pozostaje stała i jest zapisywana w dzienniku.
- **Czas komputera**: jeśli wskaźnik *CZAS* jest żółty lub czerwony, popraw zegar Windows przed zabezpieczaniem.
- **Banery i prośby o logowanie**: odpowiadaj w przeglądarce śledczej tak, jak zrobiłby to użytkownik; dokonane wybory pozostają w dzienniku HTTP i w źródłach.
- **Strony z nieskończonym przewijaniem**: przed zrzutem całej strony przewiń ją tak daleko, jak trzeba.
- **TSA niedostępna**: sesja i tak się zamyka; zamów znacznik później przyciskiem «Brakujący znacznik czasu».
- **Język**: można go zmienić tylko przy zamkniętej przeglądarce śledczej.
- **Eksport**: aby przekazać sprawę, użyj «Eksportuj (zip + skrót)…»: do pliku zip dołączany jest jego skrót i poświadczenie PDF.
- **Weryfikacja otrzymanej sprawy**: odbiorca otwiera kartę Sprawy, naciska «Zweryfikuj otrzymaną sprawę…» i wybiera plik zip (z jego `.sha256` i poświadczeniem PDF obok). Bez sieci WebSnex ponownie sprawdza skrót pliku zip i porównuje go z poświadczeniem, następnie `seal.json`, łańcuch dziennika audytu, skrót każdego pliku, manifesty sesji z podpisem i znacznikiem czasu RFC 3161, oraz wiąże certyfikaty z zaufanymi certyfikatami głównymi Windows lub z folderem `trust` obok programu (gdzie można dodać na przykład certyfikat główny TSA). Wynik jest zielony lub czerwony, ze szczegółami; unieważnienia certyfikatów (CRL/OCSP) nie da się sprawdzić bez sieci.
- **Przenośność**: skopiuj cały folder programu; sprawy podążają za miejscem wskazanym w Miejsce docelowe.
