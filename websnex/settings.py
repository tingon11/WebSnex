# WebSnex — impostazioni.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Impostazioni del programma (config.json), una sezione per scheda del pannello Config."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields

# I campi che identificano caso, operatore e operazioni: finiscono in case.json e nel registro di audit
CASE_FIELDS = ("case_number", "case_title", "authority", "assignment", "party", "case_notes", "operator_name",
               "operator_role", "operator_id", "operator_contact", "agency")
# Chiesti a ogni nuova sessione (finestra «Nuova sessione»): finiscono nella riga sessione_aperta e nel manifest
SESSION_FIELDS = ("start_url", "place", "attendees")
PROXY_MODES = ("nessuno", "HTTP", "SOCKS5", "Tor")
PROFILE_MODES = ("usa e getta", "conserva nel caso")


@dataclass
class Settings:
    # --- Generale: intestazione dei report (copertina e testata di ogni pagina)
    org_logo: str = ""                  # logo dell'azienda / ente / forza di polizia (copiato in branding/)
    org_line1: str = ""                 # tre righe di intestazione
    org_line2: str = ""
    org_line3: str = ""
    language: str = ""                  # lingua dell'interfaccia e dei report (vedi i18n.LANGUAGES); vuota = da scegliere
    terms_accepted: str = ""            # versione del disclaimer accettata (terms.TERMS_VERSION); vuota = mai
    terms_accepted_at: str = ""         # quando (data e ora locali)

    # --- Caso / operatore
    case_number: str = ""               # numero di procedimento / fascicolo
    case_title: str = ""
    authority: str = ""                 # chi ha disposto l'acquisizione (autorita' giudiziaria, committente)
    assignment: str = ""                # estremi dell'incarico / delega (atto e data)
    party: str = ""                     # parti / soggetti interessati
    operator_name: str = ""
    operator_role: str = ""             # qualifica (es. consulente tecnico, ufficiale di p.g.)
    operator_id: str = ""               # matricola, tessera, iscrizione all'albo
    operator_contact: str = ""          # recapito (email, telefono)
    agency: str = ""                    # ente / studio
    place: str = ""                     # luogo delle operazioni (chiesto a ogni sessione)
    attendees: str = ""                 # persone presenti (chieste a ogni sessione)
    case_notes: str = ""
    start_url: str = ""                 # pagina aperta all'avvio del browser forense

    # --- Cartella di output
    output_dir: str = ""                # vuota = cases/ accanto al programma
    open_folder_at_end: bool = False

    # --- Rete
    proxy_mode: str = "nessuno"
    proxy_host: str = ""
    proxy_port: str = ""
    proxy_remote_dns: bool = True       # SOCKS5: risoluzione DNS dal proxy (nessuna fuga DNS)
    record_public_ip: bool = True       # registra l'IP pubblico di uscita all'inizio dell'acquisizione
    ip_check_url: str = "https://api.ipify.org"
    pre_dns: bool = True                # rilievi sul sito di partenza: risoluzione DNS
    pre_whois: bool = True              # ... whois del dominio
    pre_trace: bool = False             # ... traceroute (dal PC: non passa dal proxy)
    pcap: bool = False                  # copia completa dei pacchetti in pcapng (pktmon di Windows)
    tls_keys: bool = True               # con la copia dei pacchetti: chiavi TLS della sessione, per leggerla in chiaro
    vpn_note: str = ""                  # VPN in uso (annotata nel registro di audit)
    dns_mode: str = "sistema"           # server DNS: sistema, Google, Cloudflare, Quad9, personalizzato (dnsconf.py)
    dns_custom: str = ""                # con "personalizzato": uno o due indirizzi IP

    # --- Formati di acquisizione
    shot_visible: bool = True
    shot_full_page: bool = True
    shot_on_load: bool = False          # screenshot automatico a ogni pagina caricata
    html_on_load: bool = True           # sorgente (con impronta) di ogni pagina caricata, da solo
    hash_downloads: bool = True         # i file scaricati vanno nella cartella della sessione e ricevono l'impronta
    save_html: bool = True              # sorgente DOM della pagina (outerHTML)
    network_log: bool = True            # registro HTTP (JSONL) da WebDriver BiDi
    har_export: bool = False            # network/session.har (HAR 1.2) dal registro HTTP, con i contenuti delle risposte
    video: bool = False                 # filmato della finestra del browser per tutta la sessione (video/*.avi)
    video_fps: str = "15"               # fotogrammi al secondo del filmato (1-30)

    # --- Integrità
    hash_md5: bool = False
    hash_sha1: bool = False             # SHA-256 c'è sempre
    hash_chain: bool = True             # registro di audit a catena di hash
    write_manifest: bool = True         # manifest.json con l'hash di ogni file a fine acquisizione

    # --- Firma e marca temporale
    ntp_check: bool = True
    ntp_server: str = "pool.ntp.org"
    tsa_enabled: bool = False           # marca temporale RFC 3161 sul manifest (manifest.json.tsr)
    tsa_url: str = "https://freetsa.org/tsr"
    tsa_fallback: str = "https://timestamp.sectigo.com http://timestamp.digicert.com"   # TSA di riserva, in ordine
    sign_enabled: bool = False          # firma CMS staccata del manifest (manifest.json.p7s)
    sign_cert: str = ""                 # certificato dell'operatore .p12/.pfx (la password si chiede a ogni sessione)

    # --- Browser
    firefox_path: str = ""              # vuoto = rilevamento automatico
    profile_mode: str = "usa e getta"
    disable_cache: bool = True
    window_width: str = "1366"
    window_height: str = "900"
    accept_language: str = "it-IT, it, en-US, en"

    @classmethod
    def load(cls, path: str) -> "Settings":
        s = cls()
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return s
        names = {f.name: f.type for f in fields(cls)}
        for k, v in data.items():
            if k in names:
                setattr(s, k, v)
        return s

    def save(self, path: str) -> bool:
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=1, ensure_ascii=False)
            os.replace(tmp, path)
            return True
        except OSError:
            return False

    def as_dict(self) -> dict:
        return asdict(self)
