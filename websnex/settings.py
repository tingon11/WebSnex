# WebSnex — impostazioni.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Impostazioni del programma (config.json), una sezione per scheda del pannello Config."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields

# I campi che identificano caso, operatore e operazioni: finiscono in case.json e nel registro di audit
CASE_FIELDS = ("case_number", "case_title", "authority", "assignment", "party", "case_notes", "operator_name",
               "operator_role", "operator_id", "operator_contact", "agency", "place", "attendees")
PROXY_MODES = ("nessuno", "HTTP", "SOCKS5", "Tor")
PROFILE_MODES = ("usa e getta", "conserva nel caso")


@dataclass
class Settings:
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
    place: str = ""                     # luogo in cui si svolgono le operazioni
    attendees: str = ""                 # persone presenti alle operazioni
    case_notes: str = ""
    start_url: str = ""                 # pagina aperta all'avvio del browser forense

    # --- Cartella di output
    output_dir: str = ""                # vuota = cases/ accanto al programma
    open_folder_at_end: bool = True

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
    pcap: bool = False                  # copia completa dei pacchetti in pcapng (dumpcap + Npcap, oppure pktmon)
    tls_keys: bool = True               # con la copia dei pacchetti: chiavi TLS della sessione, per leggerla in chiaro
    vpn_note: str = ""                  # VPN in uso (annotata nel registro di audit)

    # --- Formati di acquisizione
    shot_visible: bool = True
    shot_full_page: bool = True
    shot_on_load: bool = False          # screenshot automatico a ogni pagina caricata
    html_on_load: bool = True           # sorgente (con impronta) di ogni pagina caricata, da solo
    hash_downloads: bool = True         # i file scaricati vanno nella cartella della sessione e ricevono l'impronta
    save_html: bool = True              # sorgente DOM della pagina (outerHTML)
    network_log: bool = True            # registro HTTP (JSONL) da WebDriver BiDi
    har_export: bool = False            # HAR 1.2 (in arrivo)
    video: bool = False                 # registrazione video dello schermo (in arrivo)
    video_fps: str = "15"

    # --- Integrità
    hash_md5: bool = False
    hash_sha1: bool = False             # SHA-256 c'è sempre
    hash_chain: bool = True             # registro di audit a catena di hash
    write_manifest: bool = True         # manifest.json con l'hash di ogni file a fine acquisizione

    # --- Firma e marca temporale
    ntp_check: bool = True
    ntp_server: str = "pool.ntp.org"
    tsa_enabled: bool = False           # marca temporale RFC 3161 (in arrivo)
    tsa_url: str = "https://freetsa.org/tsr"
    sign_enabled: bool = False          # firma del manifest (in arrivo)
    sign_cert: str = ""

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
