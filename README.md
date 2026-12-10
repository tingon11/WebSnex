# WebSnex

Acquisizione forense di pagine web con un browser Gecko (Firefox ESR) isolato.
Stessa interfaccia di PCSnex: Python + CustomTkinter, tema scuro, finestra senza barra.

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python gui.py

## Come funziona

1. **Pannello di configurazione** (finestra principale): caso e operatore, cartella di destinazione,
   percorso di rete (diretto, proxy HTTP/SOCKS5, Tor), tipi di prova, impronte, ora e firma, browser, componenti.
2. **Apri browser forense**: parte Firefox con un profilo isolato in una finestra a parte, guidato con
   WebDriver BiDi (integrato in Firefox, senza geckodriver). Accanto si apre la finestra della sessione:
   istantanee, sorgente della pagina, annotazioni.
3. **Chiudi e sigilla**: registro di rete chiuso, manifest con l'hash di ogni file, sigillo nel registro di audit.

## Cartelle (programma portable: tutto sta qui dentro)

    config.json              configurazione (non va nel repository)
    tools/firefox/           Firefox ESR scaricato dalla scheda Componenti (verificato con SHA-512 di Mozilla)
    work/                    temporanei: profili usa e getta, download
    cases/<caso>/            un caso
        audit.jsonl          registro di audit: ogni operazione, a catena di hash (riprende a ogni sessione)
        case.json            dati del caso, dell'operatore e dell'ambiente
        <AAAAMMGG-HHMMSS>/   una sessione: screenshots/, html/, downloads/, network/, manifest.json(.sha256)
        reports/             report del caso in PDF e HTML (pulsante "Report PDF del caso")

## Codice

    websnex/acquisition.py   la sessione di acquisizione
    websnex/bidi.py          client WebDriver BiDi
    websnex/custody.py       registro di audit a catena di hash, hash dei file, verifica
    websnex/firefox.py       ricerca di Firefox, profilo isolato, avvio
    websnex/netcheck.py      DNS, whois, traceroute del sito
    websnex/report.py        report del caso; il PDF lo stampa il Firefox portable senza finestra
    websnex/tools.py         componenti di terze parti in tools/
    websnex/gui/             interfaccia (app.py pannello, session.py finestra della sessione)
    dev/make_logo.py         rigenera logo e icona (carattere Panchang)

## Non ancora attivo (già previsto nel pannello)

Filmato della sessione, archivio HAR, copia dei pacchetti in pcapng, marca temporale RFC 3161, firma del
manifest.
