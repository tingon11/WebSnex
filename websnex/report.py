# WebSnex — report del caso.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Report del caso in HTML e PDF: dati del caso, sessioni, rete, prove con impronte, registro di audit.

Il report si costruisce solo da quello che sta nella cartella del caso (case.json, audit.jsonl e i file
delle sessioni): chi riceve la cartella puo' rigenerarlo e confrontarlo. Il PDF lo stampa lo stesso
Firefox portable del browser forense, senza finestra (WebDriver BiDi, browsingContext.print):
nessun altro programma richiesto.

    path_pdf, path_html = report.build(case_root, settings, progress)
"""
from __future__ import annotations

import base64
import html
import io
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta
from typing import Callable

from . import __version__, custody, firefox, pki
from .bidi import BiDi, BiDiError
from .i18n import language, tr
from .paths import WORK_DIR
from .settings import Settings

CASE_LABELS = (
    ("case_number", "Numero"), ("case_title", "Oggetto"), ("authority", "Disposto da"),
    ("assignment", "Incarico"), ("party", "Parti"), ("case_notes", "Note"),
)
OPERATOR_LABELS = (
    ("operator_name", "Operatore"), ("operator_role", "Qualifica"), ("operator_id", "Matricola"),
    ("agency", "Ente / studio"), ("operator_contact", "Recapito"), ("place", "Luogo delle operazioni"),
    ("attendees", "Presenti"),
)
EVENT_NAMES = {
    "registro_azioni": "Registro delle azioni di WebSnex nel browser",
    "registro_azioni_avviato": "Registro delle azioni di WebSnex avviato",
    "har": "Archivio HAR 1.2", "har_contenuti": "Raccolta dei contenuti per il HAR",
    "har_non_creato": "Archivio HAR non creato", "registro_contenuti": "Contenuti delle risposte HTTP",
    "filmato_avviato": "Filmato della sessione avviato", "filmato_non_avviato": "Filmato della sessione non avviato",
    "filmato_sessione": "Filmato della sessione", "filmato_fotogrammi": "Orari dei fotogrammi del filmato",
    "sessione_aperta": "Sessione aperta", "ora_ntp": "Verifica dell'ora", "rete": "Rete",
    "browser_avviato": "Browser avviato", "bidi": "Controllo del browser", "ip_pubblico": "IP pubblico",
    "rilievo_rete": "Rilievo di rete", "navigazione": "Navigazione", "pagina_caricata": "Pagina caricata",
    "screenshot": "Istantanea", "html": "Sorgente della pagina", "nota": "Annotazione", "download": "File scaricato", "download_avviato": "Download avviato",
    "download_annullato": "Download non completato",
    "registro_rete": "Registro di rete", "profilo": "Profilo del browser", "sessione_chiusa": "Sessione chiusa",
    "sigillo": "Sigillo", "report": "Report", "cattura_avviata": "Copia dei pacchetti avviata",
    "cattura_non_avviata": "Copia dei pacchetti non avviata", "cattura_pacchetti": "Copia dei pacchetti",
    "chiavi_tls": "Chiavi TLS", "registro_connessioni": "Registro delle connessioni",
    "video_avviato": "Acquisizione video avviata", "video_originale": "Video (file originale)",
    "video_originale_non_scaricato": "Video originale non scaricato", "video_registrazione": "Registrazione video avviata",
    "video_registrato": "Video (registrazione)", "video_non_acquisito": "Video non acquisito",
    "video_protetto": "Video protetto (DRM)", "video_nero": "Video registrato nero",
    "sessione_eliminata": "Sessione eliminata", "caso_aperto": "Caso aperto", "verifica_caso": "Verifica del caso", "caso_sigillato": "Caso sigillato",
    "sigillo_non_riuscito": "Sigillo non riuscito",
    "certificato_firma": "Certificato di firma", "firma_manifest": "Firma del manifest",
    "marca_temporale_prevista": "Marca temporale prevista", "marca_temporale": "Marca temporale del manifest",
    "dns": "Server DNS", "tor": "Tor",
}
EVIDENCE = ("registro_contenuti", "har", "filmato_sessione", "filmato_fotogrammi",
            "screenshot", "html", "download", "rilievo_rete", "registro_rete", "cattura_pacchetti",
            "registro_connessioni", "chiavi_tls", "video_originale", "video_registrato", "registro_azioni")
SURVEY_NAMES = {"dns": "Indirizzi IP del sito (DNS)", "whois": "Intestatario del dominio (whois)",
                "traceroute": "Strada fino al sito (traceroute)"}
FIELD_LABELS = {
    "format": "Formato", "derived_from": "Costruito da", "entries": "Richieste nel HAR", "pages": "Pagine",
    "responses": "Risposte", "errors": "Errori di rete", "incomplete": "Richieste senza risposta",
    "bodies": "Contenuti delle risposte inclusi", "request_bodies": "Corpi delle richieste inclusi",
    "saved": "Contenuti salvati", "missing": "Contenuti non disponibili", "data_types": "Dati raccolti",
    "max_bytes": "Dimensione massima per contenuto (byte)", "fps": "Fotogrammi al secondo",
    "frame_size": "Dimensioni del fotogramma", "capture_method": "Ripresa", "encoder": "Codifica",
    "frames": "Fotogrammi", "new_frames": "Immagini nuove", "repeated_frames": "Fotogrammi ripetuti (pagina ferma)",
    "late_frames": "Fotogrammi ripetuti per ritardo del PC", "frames_without_window": "Fotogrammi senza finestra",
    "method_changes": "Cambi del metodo di ripresa", "part": "Parte", "parts": "Parti",
    "part_frames": "Fotogrammi della parte", "part_new_frames": "Immagini nuove della parte",
    "part_start_utc": "Inizio della parte (UTC)", "part_end_utc": "Fine della parte (UTC)",
    "place": "Luogo delle operazioni", "attendees": "Presenti", "start_url": "Indirizzo di partenza",
    "file": "File (percorso nella cartella del caso)", "external_path": "Percorso del file", "size": "Dimensione",
    "url": "Pagina", "title": "Titolo della pagina", "kind": "Tipo", "method": "Metodo", "note": "Testo",
    "reason": "Motivo", "error": "Errore", "source_url": "URL sorgente", "final_url": "URL finale",
    "start": "Inizio", "end": "Fine", "frame_start": "Fotogramma iniziale", "frame_end": "Fotogramma finale",
    "server": "Server", "offset_s": "Scarto (s)", "delay_s": "Ritardo (s)", "response": "Risposta",
    "source": "Servizio", "host": "Host", "survey": "Rilievo", "manifest": "Manifest", "manifest_sha256":
    "SHA-256 del manifest", "files": "File", "requests": "Richieste", "evidence": "Prove", "duration_s": "Durata (s)",
    "session_uuid": "Identificativo della sessione", "folder": "Cartella", "vpn": "VPN", "pid": "Processo",
    "dns_mode": "Scelta del DNS", "dns_servers": "Server DNS", "doh": "DNS-over-HTTPS", "applies_to": "Vale per",
    "socks": "SOCKS di Tor", "started_by_websnex": "Avviato da WebSnex", "tor_version": "Versione di tor",
    "tor_exe_sha256": "SHA-256 di tor.exe", "bundle_version": "Versione del pacchetto",
    "bundle_sha256": "SHA-256 del pacchetto", "bundle_source": "Origine del pacchetto", "exit_ip": "IP di uscita",
    "is_tor": "Uscita da Tor verificata", "check": "Verifica", "check_error": "Errore di verifica",
    "stopped": "Fermato",
    "profile": "Profilo", "deleted": "Eliminato", "seal_sha256": "SHA-256 di seal.json", "seal_file": "Sigillo",
    "audit_head": "Ultima impronta del registro", "auto": "Automatico", "descr": "Descrizione",
    "case": "Dati del caso", "environment": "Ambiente", "settings": "Impostazioni",
    "http_status": "Stato HTTP", "response_headers": "Intestazioni della risposta", "redirects": "Reindirizzamenti",
    "content_type": "Tipo di contenuto", "route": "Percorso di rete", "cookies_sent": "Cookie inviati",
    "user_agent": "User agent", "referer": "Referer", "in_frame": "Nel riquadro (frame)",
    "media_duration_s": "Durata del filmato (s)", "video_size": "Dimensioni del video", "start_utc": "Inizio (UTC)",
    "end_utc": "Fine (UTC)", "download_s": "Durata dello scaricamento (s)", "media_url": "URL del filmato",
    "media_src": "Sorgente del filmato", "realm": "Contesto di esecuzione", "mime": "Formato", "tracks": "Tracce",
    "media_start_s": "Posizione iniziale (s)", "media_end_s": "Posizione finale (s)", "ended_by": "Terminata per",
    "partial": "Parziale", "pauses": "Pause", "black_check": "Controllo fotogrammi neri", "drm": "DRM",
    "certificate": "Certificato", "signer": "Firmatario", "chain": "Catena dei certificati", "tsa_url": "Servizio TSA",
    "tsr_sha256": "SHA-256 della marca (.tsr)", "gen_time_utc": "Ora della marca (UTC)",
    "gen_time_local": "Ora della marca (locale)", "serial": "Numero di serie", "policy": "Politica della TSA",
    "accuracy": "Accuratezza", "hash_algorithm": "Algoritmo dell'impronta", "hashed_message": "Impronta marcata",
    "tsa_name": "Nome della TSA", "tsa_certificate": "Certificato della TSA",
    "signature_sha256": "SHA-256 della firma (.p7s)", "signature_format": "Formato della firma",
    "signature_algorithm": "Algoritmo di firma", "signing_time_utc": "Ora della firma (UTC)",
    "verified": "Verificata alla creazione", "skipped": "Firma omessa per scelta dell'operatore",
    "sign_cert": "Certificato previsto", "attempts": "Tentativi verso le TSA", "late": "Marca posticipata",
    "replaced": "Marca precedente non valida (conservata)", "tsa_fallback": "TSA di riserva",
    "deleted_session": "Sessione eliminata", "opened_utc": "Aperta (UTC)", "closed_utc": "Chiusa (UTC)",
    "audit_rows": "Righe della sessione nel registro", "audit_last_hash": "Ultima impronta delle righe della sessione",
    "files_deleted": "File eliminati (con impronta)", "bytes": "Byte eliminati",
    "origin_page": "Richieste della pagina", "origin_websnex": "Richieste della scheda di servizio di WebSnex",
    "origin_browser": "Richieste di Firefox senza scheda", "initiated_by_websnex": "Navigazioni chieste tramite WebSnex",
    "during_tool_action": "Richieste partite durante un'azione di WebSnex",
    "page_modified": "Pagina modificata da WebSnex", "page_changes": "Modifiche temporanee alla pagina",
    "actions": "Azioni per tipo", "actions_by_effect": "Azioni per effetto sulla pagina",
    "commands": "Comandi WebDriver BiDi", "counted_only": "Operazioni contate (non riga per riga)",
    "page_scripts": "Script diversi eseguiti nella pagina", "navigations_by_websnex": "Navigazioni chieste tramite WebSnex",
}
HEAD_KEYS = ("seq", "utc", "local", "event", "session", "operator", "prev", "hash")

CSS = """
@page { size: A4; margin: 24mm 13mm 17mm 13mm; }        /* spazio per testata e numero di pagina */
* { box-sizing: border-box; }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 9.5pt; color: #151a21; margin: 0;
       line-height: 1.38; }
.mono, code, pre, td.h { font-family: "Cascadia Mono", Consolas, "DejaVu Sans Mono", monospace; }
header { border-bottom: 2px solid #4a63b5; padding-bottom: 8px; margin-bottom: 14px; display: flex;
         justify-content: space-between; align-items: flex-end; }
.brand { font-size: 21pt; font-weight: 700; letter-spacing: .5px; color: #151a21; }
.brand span { color: #4a63b5; }
.sub { font-size: 8pt; color: #5b6673; text-transform: uppercase; letter-spacing: 1.2px; }
.right { text-align: right; font-size: 8pt; color: #5b6673; }
h1 { font-size: 15pt; margin: 0 0 2px 0; }
h2 { font-size: 10pt; text-transform: uppercase; letter-spacing: 1.1px; color: #4a63b5; margin: 18px 0 6px 0;
     border-left: 3px solid #4a63b5; padding-left: 7px; break-after: avoid; }
h3 { font-size: 10pt; margin: 12px 0 4px 0; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 4px 0 8px 0; }
th { text-align: left; font-size: 7.5pt; text-transform: uppercase; letter-spacing: .8px; color: #5b6673;
     border-bottom: 1px solid #aab4c0; padding: 3px 5px; }
td { border-bottom: 1px solid #dde2e8; padding: 3px 5px; vertical-align: top; word-break: break-word; }
table.kv td:first-child { width: 31%; color: #5b6673; }
td.h { font-size: 6.6pt; color: #38424d; word-break: break-all; }
td.n { width: 26px; color: #5b6673; }
td.t { white-space: nowrap; font-size: 8pt; }
.audit td { font-size: 8pt; }
.ok { color: #0b7a4b; font-weight: 600; } .bad { color: #b42335; font-weight: 700; } .warn { color: #9a5b00; }
.step { border: 1px solid #c9d0d9; border-radius: 4px; margin: 7px 0; }
.step.keep { break-inside: avoid; }
.step > .hd { background: #eef1f6; border-bottom: 1px solid #c9d0d9; padding: 4px 8px; font-weight: 600;
              font-size: 9pt; break-after: avoid; }
.step > .hd .sm { font-weight: 400; color: #5b6673; font-size: 8pt; }
.f { padding: 3px 8px 4px 8px; border-top: 1px solid #e3e7ec; break-inside: avoid; }
.step > .f:first-of-type, .step > .hd + .f { border-top: 0; }
.f .l { font-size: 6.8pt; text-transform: uppercase; letter-spacing: .7px; color: #5b6673; }
.f .v { word-break: break-word; overflow-wrap: anywhere; }
.f .v.m { font-family: "Cascadia Mono", Consolas, "DejaVu Sans Mono", monospace; font-size: 7.6pt;
          word-break: break-all; }
.f pre { margin: 2px 0 0 0; }
.steps { margin: 4px 0 8px 0; }
.box { border: 1px solid #c9d0d9; border-radius: 4px; padding: 7px 9px; margin: 6px 0; break-inside: avoid; }
.shot { break-inside: avoid; margin: 8px 0 12px 0; border: 1px solid #c9d0d9; border-radius: 4px; padding: 7px 9px; }
.shot img, .step img.slice { max-width: 100%; border: 1px solid #c9d0d9; display: block; margin: 5px auto 3px; }
pre { font-size: 7.2pt; background: #f3f5f8; border: 1px solid #dde2e8; border-radius: 4px; padding: 6px 8px;
      white-space: pre-wrap; word-break: break-all; margin: 4px 0 8px 0; }
.small { font-size: 8pt; color: #5b6673; }
.session { break-before: page; }
.cover { break-after: page; min-height: 250mm; display: flex; flex-direction: column; }
.cover .org { text-align: center; margin-top: 18mm; }
.cover .org img { max-width: 70mm; max-height: 42mm; display: block; margin: 0 auto 8mm; }
.cover .org .l1 { font-size: 15pt; font-weight: 700; color: #151a21; }
.cover .org .l2 { font-size: 12pt; color: #38424d; margin-top: 2mm; }
.cover .org .l3 { font-size: 10.5pt; color: #5b6673; margin-top: 1.5mm; }
.cover .what { margin-top: 30mm; text-align: center; border-top: 2px solid #4a63b5; border-bottom: 2px solid #4a63b5;
               padding: 9mm 0; }
.cover .what .k { font-size: 9pt; text-transform: uppercase; letter-spacing: 2px; color: #4a63b5; font-weight: 700; }
.cover .what .t { font-size: 22pt; font-weight: 700; margin-top: 3mm; }
.cover .what .s { font-size: 11pt; color: #38424d; margin-top: 2mm; }
.cover table.kv { margin-top: 16mm; font-size: 10pt; }
.cover .bottom { margin-top: auto; font-size: 8pt; color: #5b6673; display: flex; justify-content: space-between;
                 align-items: flex-end; border-top: 1px solid #aab4c0; padding-top: 3mm; }
.cover .brand { font-size: 13pt; }
footer { margin-top: 18px; border-top: 1px solid #aab4c0; padding-top: 6px; font-size: 7.6pt; color: #5b6673; }
"""


def _e(v) -> str:
    return html.escape("" if v is None else str(v))


def _kv_table(rows) -> str:
    """Tabella etichetta | valore (solo copertina)."""
    out = [f"<tr><td>{_e(tr(k))}</td><td>{v}</td></tr>" for k, v in rows if v not in ("", None)]
    return f'<table class="kv">{"".join(out)}</table>' if out else ""


def _field(label: str, value_html: str, mono: bool = False) -> str:
    return f'<div class="f"><div class="l">{_e(tr(label))}</div><div class="v{" m" if mono else ""}">{value_html}</div></div>'


def _kv(rows, title: str = "", keep: bool = True) -> str:
    """Riquadro con i campi uno sotto l'altro: etichetta sopra, valore per tutta la larghezza."""
    out = [_field(k, v) for k, v in rows if v not in ("", None)]
    if not out:
        return tr('<p class="small">nessun dato indicato</p>')
    hd = f'<div class="hd">{title}</div>' if title else ""
    return f'<div class="step{" keep" if keep else ""}">{hd}{"".join(out)}</div>'


def _value_html(key: str, v) -> tuple[str, bool]:
    """(html, monospazio) di un campo dell'evento, senza tagliare nulla."""
    if isinstance(v, (dict, list)):
        return f"<pre>{_e(json.dumps(v, indent=1, ensure_ascii=False))}</pre>", False
    if isinstance(v, bool):
        return (tr("sì") if v else tr("no")), False
    if key == "size":
        return _e(_size(v)), False
    text = str(v)
    mono = key in ("file", "external_path", "url", "source_url", "final_url", "folder", "profile", "manifest",
                   "media_url", "media_src", "referer") \
        or bool(re.fullmatch(r"[0-9a-f]{32,128}", text))
    return _e(text), mono


def _event_fields(e: dict, skip: tuple = ()) -> str:
    """Tutti i campi dell'evento, ciascuno nella sua cella, impronte per intero."""
    out = []
    for k, v in e.items():
        if k in HEAD_KEYS or k in skip or v in ("", None, [], {}):
            continue
        if k == "hashes" and isinstance(v, dict):
            out += [_field(a.upper().replace("SHA", "SHA-").replace("SHA--", "SHA-"), _e(h), True)
                    for a, h in v.items()]
            continue
        html_v, mono = _value_html(k, v)
        out.append(_field(FIELD_LABELS.get(k, k), html_v, mono))
    return "".join(out)


def _event_box(e: dict, extra: str = "", skip: tuple = (), with_chain: bool = True, keep: bool = False) -> str:
    """Un passaggio del registro in un riquadro: intestazione, ogni campo, impronte della catena."""
    name = tr(EVENT_NAMES.get(e.get("event"), e.get("event", "")))
    head = (f'<div class="hd">#{_e(e.get("seq"))} · {_e(name)} <span class="sm">· {_e(_local(e))} · UTC '
            f'{_e(e.get("utc"))}' + (tr(" · sessione {session}", session=_e(e.get("session"))) if e.get("session") else "")
            + (f' · {_e(e.get("operator"))}' if e.get("operator") else "") + '</span></div>')
    body = _event_fields(e, skip=("descr",) + tuple(skip))
    descr = _field("Descrizione", _e(describe(e))) if e.get("descr") or not body else ""
    chain = ""
    if with_chain and e.get("hash"):
        chain = _field("Impronta della riga (SHA-256)", _e(e.get("hash")), True) + \
            _field("Impronta della riga precedente", _e(e.get("prev")), True)
    return f'<div class="step{" keep" if keep else ""}">{head}{descr}{body}{extra}{chain}</div>'


def _local(entry: dict, seconds: bool = True) -> str:
    t = str(entry.get("local", ""))
    return (t[:10] + " " + t[11:19 if seconds else 16]) if len(t) >= 19 else t


def _size(n) -> str:
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    return tr("{n:,} byte", n=n).replace(",", ".")


def _full_hashes(e) -> list[str]:
    out = []
    if isinstance(e, dict):
        for v in e.values():
            out += _full_hashes(v)
    elif isinstance(e, list):
        for v in e:
            out += _full_hashes(v)
    elif isinstance(e, str) and re.fullmatch(r"[0-9a-f]{32,128}", e):
        out.append(e)
    return out


def describe(e: dict) -> str:
    """Una riga leggibile per un evento del registro. Le impronte abbreviate nel testo (es. "sha256 1b5c…")
    vengono riportate per intero, prese dai campi dell'evento."""
    if e.get("descr"):
        full = _full_hashes({k: v for k, v in e.items() if k not in ("prev", "hash")})
        return re.sub(r"([0-9a-f]{8,63})…", lambda m: next((h for h in full if h.startswith(m.group(1))),
                                                             m.group(0)), str(e["descr"]))
    ev = e.get("event", "")
    for key in ("note", "url", "file", "reason", "response", "server", "vpn", "manifest"):
        if e.get(key):
            return f"{tr(EVENT_NAMES.get(ev, ev))}: {e[key]}"
    return tr(EVENT_NAMES.get(ev, ev))


def _thumb(path: str) -> str:
    """L'istantanea intera per la stampa (JPEG incorporato). Le pagine lunghe vanno a fette consecutive,
    ognuna alta quanto entra in una pagina del report: nessuna parte dell'immagine viene omessa."""
    try:
        from PIL import Image

        Image.MAX_IMAGE_PIXELS = None
        with Image.open(path) as im:
            im = im.convert("RGB")
            if im.width > 1100:
                im = im.resize((1100, max(1, round(im.height * 1100 / im.width))))
            step = int(im.width * 1.3)                        # una fetta per pagina A4
            parts = []
            for top in range(0, im.height, step):
                buf = io.BytesIO()
                im.crop((0, top, im.width, min(im.height, top + step))).save(buf, "JPEG", quality=72, optimize=True)
                parts.append(f'<img class="slice" src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}">')
        note = (tr("<div class=\"small\">Pagina lunga: l'immagine è riportata per intero in {n_parts} parti "
                   "consecutive.</div>", n_parts=len(parts))) if len(parts) > 1 else ""
        return note + "".join(parts)
    except Exception:  # noqa: BLE001 - file mancante o non leggibile: il report lo dice
        return tr('<div class="bad">File dell\'istantanea non leggibile.</div>')


def _film_strip(path: str, e: dict) -> str:
    """Fotogrammi campione del filmato della sessione, con l'ora di ognuno."""
    try:
        from . import screenrec

        frames = screenrec.sample_frames(path, 6)
    except Exception:  # noqa: BLE001 - file mancante o non leggibile: il report lo dice
        return tr('<div class="bad">Filmato non leggibile.</div>')
    if not frames:
        return tr('<div class="small">nessun fotogramma</div>')
    try:
        start = datetime.fromisoformat(str(e.get("part_start_utc") or e.get("start_utc")).replace("Z", "+00:00"))
    except ValueError:
        start = None
    cells = []
    for sec, jpeg in frames:
        when = f"{int(sec // 60):02d}:{int(sec % 60):02d}"
        if start:
            when += " · " + (start + timedelta(seconds=sec)).astimezone().strftime("%d/%m/%Y %H:%M:%S")
        cells.append('<div style="display:inline-block;width:49%;vertical-align:top;margin:0 0 6px 0;'
                     'break-inside:avoid"><img style="width:98%;border:1px solid #c9d0d9;display:block" '
                     f'src="data:image/jpeg;base64,{base64.b64encode(jpeg).decode()}">'
                     f'<div class="small">{_e(when)}</div></div>')
    return (tr('<div class="small">Immagini estratte dal file del filmato alla data del report, distribuite sulla '
            'sua durata. Il filmato completo si apre con VLC o con il Lettore multimediale di Windows.</div>')
            + "".join(cells))


def _recordings_html(rows: list[dict]) -> str:
    """Archivio HAR e filmato della sessione, in sintesi."""
    pick = lambda ev: [r for r in rows if r.get("event") == ev]  # noqa: E731
    h, h_no, film, film_no = pick("har"), pick("har_non_creato"), pick("filmato_sessione"), pick("filmato_non_avviato")
    sett = next((r.get("settings") or {} for r in rows if r.get("event") == "sessione_aperta"), {})
    if not (h or h_no or film or film_no or sett.get("har_export") or sett.get("video")):
        return ""
    if h:
        x = h[0]
        har_text = (tr("<span class=\"mono\">{file}</span><br>{entries} richieste, {pages} pagine, {bodies} "
                       "contenuti delle risposte inclusi", file=_e(x.get("file")), entries=x.get("entries", 0), pages=x.get("pages", 0), bodies=x.get("bodies", 0)))
    elif h_no:
        har_text = tr("<span class=\"warn\">non creato: {error}</span>", error=_e(h_no[0].get("error")))
    else:
        har_text = tr("non richiesto") if not sett.get("har_export") else tr('<span class="warn">non creato</span>')
    if film:
        x = film[0]
        total = sum((r.get("part_frames") or 0) for r in film) / max(1, x.get("fps") or 1)
        film_text = (tr("{n_film} file, {total:.0f} s a {fps} fotogrammi/s, {frame_size}<br><span "
                        "class=\"small\">{capture_method}</span>", n_film=len(film), total=total, fps=_e(x.get("fps")), frame_size=_e(x.get("frame_size")), capture_method=_e(x.get("capture_method"))))
    elif film_no:
        film_text = tr("<span class=\"warn\">non registrato: {error}</span>", error=_e(film_no[0].get("error")))
    else:
        film_text = tr("non richiesto") if not sett.get("video") else tr('<span class="warn">non registrato</span>')
    return _kv(title=tr("Registrazioni continue"), rows=[("Archivio HAR 1.2", har_text),
                                                      ("Filmato della sessione", film_text)])


def _check_file(case_root: str, e: dict) -> str:
    """Ricalcola l'impronta del file e la confronta con quella nel registro."""
    path = e.get("external_path") or os.path.join(case_root, str(e.get("file", "")).replace("/", os.sep))
    want = (e.get("hashes") or {}).get("sha256")
    if not os.path.isfile(path):
        return tr('<span class="bad">file mancante</span>')
    if not want:
        return ""
    got = custody.file_hashes(path)["sha256"]
    return tr('<span class="ok">verificata</span>') if got == want else tr('<span class="bad">NON COINCIDE</span>')


def _hashes(e: dict) -> str:
    return "<br>".join(f"{_e(a.upper())} {_e(h)}" for a, h in (e.get("hashes") or {}).items())


def _capture_text(started: dict, failed: dict, closed: dict) -> str:
    if failed:
        return tr("<span class=\"warn\">non avviata: {error}</span>", error=_e(failed.get("error")))
    if not started:
        return ""
    text = tr("solo il traffico del browser forense · {engine} · scheda {interface}", engine=started.get('engine'), interface=started.get('interface'))
    if started.get("filter"):                                  # sessioni registrate con dumpcap
        text += tr(" · filtro «{filter}»", filter=started.get('filter'))
    if started.get("wireshark_version"):
        text += f" · Wireshark {started.get('wireshark_version')} · Npcap {started.get('npcap_version')}"
    if started.get("engine") == "pktmon":
        text += f" ({started.get('adapter') or '?'}) · pktmon {started.get('pktmon_version') or ''}".rstrip()
        text += tr(" · Windows {windows} · pacchetti interi", windows=started.get('windows', ''))
    if closed.get("packets"):
        text += tr(" · {packets} pacchetti, dal {first_packet} al {last_packet}", packets=closed['packets'], first_packet=closed.get('first_packet'), last_packet=closed.get('last_packet'))
    if closed and closed.get("readable") is False:
        return _e(text) + tr(' · <span class="bad">file non leggibile</span>')
    return _e(text)


_DUMPCAP_METHOD = ('dumpcap, il motore di cattura di Wireshark, ha registrato solo quell\'intervallo di porte; alla '
                   'chiusura sono stati tenuti soltanto i pacchetti delle connessioni annotate dal relay e il resto '
                   'è stato scartato')
_PKTMON_METHOD = ('pktmon (Packet Monitor), lo strumento di cattura incluso in Windows, ha registrato i pacchetti '
                  'interi della sola scheda di rete di uscita, su un solo componente (nessun doppione dei livelli '
                  'della rete); la registrazione è stata convertita in pcapng con pktmon etl2pcap e alla chiusura '
                  'WebSnex ha tenuto soltanto i pacchetti delle connessioni annotate dal relay: il resto, compreso '
                  'il traffico degli altri programmi, è stato scartato e la registrazione temporanea eliminata')


def _connections_html(case_root: str, started: dict, log: dict, closed: dict) -> str:
    """Come e' stata fatta la copia dei pacchetti e l'elenco delle connessioni del browser (dal relay)."""
    if not started:
        return ""
    out = [tr("<h3>Copia dei pacchetti: metodo</h3>"),
           tr("<p class=\"small\">La copia contiene soltanto il traffico del browser forense. Il browser è "
              "stato configurato per uscire in rete unicamente attraverso un relay locale di WebSnex, "
              "che inoltra i byte senza aprirli né modificarli (la cifratura TLS resta tra browser e "
              "sito) e apre ogni connessione, richieste DNS comprese, da una porta locale riservata "
              "({x}), annotando porta locale, indirizzo e porta di destinazione. ", x=_e(started.get("reserved_ports") or started.get("filter")))
           + tr(_PKTMON_METHOD if started.get("engine") == "pktmon" else _DUMPCAP_METHOD)
           + (tr(" ({foreign_packets_discarded} pacchetti estranei scartati, {packets} tenuti)", foreign_packets_discarded=_e(closed.get("foreign_packets_discarded")), packets=_e(closed.get("packets"))) if closed.get("packets") is not None else "")
           + tr('. Il registro delle connessioni qui sotto elenca ciò che il browser ha chiesto al relay ed è il '
           'riscontro della cattura.</p>')]
    if not log.get("file"):
        return "".join(out)
    rows = []
    try:
        with open(os.path.join(case_root, log["file"].replace("/", os.sep)), encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError):
        out.append(tr('<p class="bad">Registro delle connessioni non leggibile.</p>'))
    rows.sort(key=lambda r: r.get("opened_utc", ""))
    if rows:
        out.append(tr("<h3>Connessioni del browser ({n_rows})</h3><table><tr><th>Aperta (UTC)</th><th>Nome "
                      "chiesto</th><th>Indirizzo</th><th>Porta locale</th><th>Inviati</th><th>Ricevuti</th></tr>", n_rows=len(rows)))
        for r in rows:
            where = (f'{_e(r.get("remote_ip"))}:{_e(r.get("remote_port"))}' if r.get("remote_ip")
                     else f'<span class="warn">{_e(r.get("error"))}</span>')
            note = tr(' <span class="warn">(DNS fuori dalla cattura)</span>') if r.get("dns_fallback") else ""
            out.append(f'<tr><td class="t">{_e(r.get("opened_utc", ""))}</td>'
                       f'<td>{_e(("DNS " + r["dns"]) if r.get("dns") else str(r.get("host")) + ":" + str(r.get("port")))}'
                       f'{note}</td><td class="mono">{where}</td>'
                       f'<td>{_e(r.get("local_port"))}</td><td>{_size(r.get("bytes_sent"))}</td>'
                       f'<td>{_size(r.get("bytes_received"))}</td></tr>')
        out.append("</table>")
    return "".join(out)


def _cert_text(c: dict) -> str:
    if not c:
        return ""
    return (tr("{subject}<br><span class=\"small\">emesso da {issuer} · seriale <span "
               "class=\"mono\">{serial}</span> · valido dal {not_before_utc} al {not_after_utc}", subject=_e(c.get("subject")), issuer=_e(c.get("issuer")), serial=_e(c.get("serial")), not_before_utc=_e(c.get("not_before_utc")), not_after_utc=_e(c.get("not_after_utc"))) + (f' · {_e(c.get("key"))}' if c.get("key") else "") +
            tr("<br>impronta SHA-256 <span class=\"mono\" "
               "style=\"word-break:break-all\">{sha256_fingerprint}</span></span>", sha256_fingerprint=_e(c.get("sha256_fingerprint"))))


def _chain_text(chain: list) -> str:
    out = []
    for c in chain or []:
        mark = {True: tr("firma verificata"), False: tr("firma NON valida"), None: tr("emittente non incluso")}.get(c.get("verified"))
        out.append(f'{_e(c.get("subject"))} ← {_e(c.get("issuer"))} <span class="small">({mark})</span>')
    return "<br>".join(out)


def _verdict(r: dict) -> str:
    if r.get("ok") is None:
        return tr("<span class=\"warn\">non verificata: {error}</span>", error=_e(r.get("error")))
    return tr('<span class="ok">valida</span>') if r.get("ok") else tr("<span class=\"bad\">NON valida: {error}</span>", error=_e(r.get("error")))


def _trust_html(case_root: str, sid: str, rows: list[dict]) -> str:
    """Marca temporale e firma del manifest della sessione, ricontrollate alla data del report."""
    mpath = os.path.join(case_root, sid, "manifest.json")
    ts_ev = [r for r in rows if r.get("event") == "marca_temporale"]
    sg_ev = [r for r in rows if r.get("event") == "firma_manifest"]
    has_tsr, has_p7s = os.path.isfile(mpath + pki.TSR_SUFFIX), os.path.isfile(mpath + pki.P7S_SUFFIX)
    if not (ts_ev or sg_ev or has_tsr or has_p7s):
        return ""
    out = [tr("<h3>Marca temporale e firma del manifest</h3>")]
    if has_tsr:
        r = pki.verify_timestamp(mpath)
        out.append(_kv(title=tr("Marca temporale RFC 3161 (manifest.json.tsr)"), rows=[
            ("Verifica alla data del report", _verdict(r)),
            ("Ora certificata dalla TSA", f'{_e(r.get("gen_time_local"))} <span class="small">(UTC '
                                          f'{_e(r.get("gen_time_utc"))})</span>' if r.get("gen_time_utc") else ""),
            ("Servizio", _e(next((e.get("tsa_url") for e in reversed(ts_ev) if e.get("tsa_url") and not e.get("error")),
                                 ""))),
            ("Quando è stata chiesta", next((
                (tr("<span class=\"warn\">posticipata</span>: chiesta il {e}, dopo la chiusura della sessione "
                    "(la TSA non aveva risposto); l'ora certificata è quella reale della richiesta", e=_e(_local(e)))
                 if e.get("late") else tr("alla chiusura della sessione"))
                for e in reversed(ts_ev) if not e.get("error")), "")),
            ("Nome della TSA", _e(r.get("tsa_name"))),
            ("Numero di serie della marca", f'<span class="mono">{_e(r.get("serial"))}</span>' if r.get("serial") else ""),
            ("Politica / accuratezza", _e(" · ".join(x for x in (r.get("policy"), r.get("accuracy")) if x))),
            (tr("Impronta marcata (") + _e(r.get("hash_algorithm", "sha256")) + ")",
             f'<span class="mono" style="word-break:break-all">{_e(r.get("hashed_message"))}</span>'
             if r.get("hashed_message") else ""),
            ("Certificato della TSA", _cert_text(r.get("tsa_certificate") or {})),
            ("Catena inclusa nella marca", _chain_text(r.get("chain"))),
            ("Algoritmo di firma della TSA", _e(r.get("signature_algorithm"))),
            ("SHA-256 di manifest.json.tsr", f'<span class="mono" style="word-break:break-all">'
                                             f'{_e(r.get("tsr_sha256"))}</span>' if r.get("tsr_sha256") else ""),
        ]))
    if has_p7s:
        r = pki.verify_signature(mpath)
        out.append(_kv(title=tr("Firma CMS / PKCS#7 staccata (manifest.json.p7s)"), rows=[
            ("Verifica alla data del report", _verdict(r)),
            ("Firmatario", _cert_text(r.get("signer") or {})),
            ("Ora della firma (dichiarata dal PC)", f'{_e(r.get("signing_time_local"))} <span class="small">(UTC '
                                                    f'{_e(r.get("signing_time_utc"))})</span>'
             if r.get("signing_time_utc") else ""),
            ("Catena inclusa nella firma", _chain_text(r.get("chain"))),
            ("Algoritmo di firma", _e(r.get("signature_algorithm"))),
            ("SHA-256 di manifest.json.p7s", f'<span class="mono" style="word-break:break-all">'
                                             f'{_e(r.get("p7s_sha256"))}</span>' if r.get("p7s_sha256") else ""),
        ]))
    if any(e.get("skipped") for e in sg_ev):
        out.append(tr('<p class="warn"><b>Manifest NON firmato per scelta dell\'operatore.</b> La firma con il '
                   'certificato era prevista, ma all\'avvio della sessione l\'operatore ha scelto di acquisire senza '
                   'firmare. Le impronte, il registro di audit a catena e l\'eventuale marca temporale restano validi; '
                   'manca l\'attestazione crittografica di chi ha chiuso la sessione.</p>'))
    for e in ts_ev + sg_ev:
        if e.get("error") or e.get("skipped"):
            out.append(_event_box(e, keep=True))
    out.append(tr('<p class="small">La marca temporale prova che manifest.json, e quindi ogni file della sessione con '
               'la sua impronta, esisteva all\'ora indicata dalla TSA; la firma dice con quale certificato è stato '
               'chiuso. La firma e la catena sono verificate con i certificati inclusi nei file: la fiducia nella '
               'radice (TSA o autorità del certificato) si conferma con il suo certificato pubblicato, ad esempio '
               '<span class="mono">openssl ts -verify -data manifest.json -in manifest.json.tsr -CAfile radice.pem'
               '</span> e <span class="mono">openssl cms -verify -binary -inform DER -in manifest.json.p7s -content '
               'manifest.json -CAfile radice.pem -purpose any</span>.</p>'))
    return "".join(out)


def _footprint_html(rows: list[dict]) -> str:
    """Impronta dello strumento: che cosa ha fatto WebSnex sulla pagina e in rete, distinto da cio' che c'era."""
    log = next((r for r in rows if r.get("event") == "registro_azioni"), {})
    harr = next((r for r in rows if r.get("event") == "har"), {})
    if not log and not harr:
        return ""
    eff = log.get("actions_by_effect") or {}
    acts = log.get("actions") or {}
    full = [r for r in rows if r.get("event") == "screenshot" and r.get("page_modified")]
    mods = []
    for r in full:
        c = r.get("page_changes") or {}
        mods.append(tr("{time} · pagina intera per scorrimento: {steps} schermate, {sticky} elementi «sticky» resi "
                       "statici, {fixed} elementi «fixed» nascosti dopo la prima schermata, poi ripristinati · {url}",
                       time=_local(r), steps=c.get("scroll_steps", "?"), sticky=c.get("sticky_made_static", 0),
                       fixed=c.get("fixed_hidden_after_first_screen", 0), url=r.get("url", "")))
    for r in rows:
        if r.get("event") == "video_avviato":
            mods.append(tr("{time} · acquisizione video: pagina ricaricata, video riportato all'inizio, audio attivato "
                           "e avviato, registrazione in un sandbox JavaScript separato · {url}",
                           time=_local(r), url=r.get("url", "")))
    outside = []
    for r in rows:
        ev = r.get("event")
        if ev == "ora_ntp":
            outside.append(tr("NTP verso {x}", x=r.get("server", "")))
        elif ev == "rilievo_rete" and not r.get("skipped"):
            outside.append(f'{tr(SURVEY_NAMES.get(r.get("survey"), "Rilievo"))} · {r.get("host", "")}')
        elif ev == "tor" and r.get("check"):
            outside.append(tr("controllo dell'uscita Tor ({x})", x=r.get("check")))
        elif ev in ("video_originale", "video_originale_non_scaricato"):
            outside.append(tr("download del file video originale: {x}", x=r.get("source_url", "")))
        elif ev == "marca_temporale":
            outside.append(tr("marca temporale RFC 3161 (solo l'impronta del manifest) verso {x}", x=r.get("tsa_url", "")))
    has_har = bool(harr) and "origin_page" in harr
    rows_kv = [
        ("Registro delle azioni", (f'<span class="mono">{_e(log.get("file"))}</span>' if log else
                                   tr('<span class="warn">assente (sessione creata con una versione precedente)</span>'))),
        ("Azioni di sola lettura della pagina", _e(eff.get("read", 0)) + tr(" (indirizzo e titolo, scheda in primo "
                                                                             "piano, sorgente DOM)") if log else ""),
        ("Immagini rese dal browser", _e(eff.get("render", 0)) + tr(" (nessuno script nella pagina)") if log else ""),
        ("Azioni che modificano temporaneamente la pagina", (_e(eff.get("modify", 0)) + ("<br>" + "<br>".join(
            _e(m) for m in mods) if mods else "")) if log else ""),
        ("Navigazioni chieste tramite WebSnex", _e(acts.get("navigate", 0)) if log else ""),
        ("Scheda di servizio di WebSnex", tr("controllo dell'IP pubblico, in una scheda separata poi chiusa")
         if acts.get("public_ip_check") else (tr("nessuna") if log else "")),
        ("Script diversi eseguiti nella pagina", _e(log.get("page_scripts", 0)) + tr(" (codice e impronta SHA-256 di "
                                                                                     "ognuno nel registro delle azioni)")
         if log else ""),
        ("Richieste HTTP del browser (HAR)", tr("{page} della pagina · {websnex} della scheda di servizio di WebSnex · "
                                                "{browser} di Firefox senza scheda · {nav} navigazioni chieste tramite "
                                                "WebSnex · {during} partite mentre un'azione di WebSnex era in corso",
                                                page=harr.get("origin_page", 0), websnex=harr.get("origin_websnex", 0),
                                                browser=harr.get("origin_browser", 0),
                                                nav=harr.get("initiated_by_websnex", 0),
                                                during=harr.get("during_tool_action", 0)) if has_har else ""),
        ("Richieste di WebSnex fuori dal browser (non nel HAR)", "<br>".join(_e(x) for x in outside) or tr("nessuna")),
    ]
    return (tr("<h3>Impronta dello strumento: che cosa ha fatto WebSnex</h3>")
            + tr('<p class="small">Per distinguere ciò che era sul sito da ciò che ha fatto lo strumento: ogni comando '
                 'di WebSnex al browser è nel registro delle azioni (tool-actions.jsonl, con ora in millisecondi e '
                 'impronta di ogni script), e ogni voce del HAR dice se la richiesta viene dalla pagina, da WebSnex o '
                 'da Firefox. Il file è nel manifest della sessione, firmato e marcato con le altre prove.</p>')
            + _kv(rows_kv))


def _deleted_session_html(sid: str, rows: list[dict], d: dict) -> str:
    """Sessione eliminata dall'operatore: che cosa c'era e quando e' stata eliminata (i file non ci sono piu')."""
    ev = [r for r in rows if r.get("event") in EVIDENCE and r.get("file") and r is not d]
    out = [tr("<section class=\"session\"><h2>Sessione {sid} · eliminata</h2>", sid=_e(sid)),
           tr('<p class="small">La sessione è stata eliminata dall\'operatore quando il caso era ancora aperto. Le righe '
           'già scritte nel registro di audit non sono state toccate: in coda è stata aggiunta la riga qui sotto, con '
           'l\'elenco e l\'impronta SHA-256 di ogni file eliminato. La catena di hash resta integra.</p>'),
           _event_box(d)]
    if ev:
        out.append(tr("<h3>Prove che la sessione conteneva ({n_ev})</h3>", n_ev=len(ev)))
        for r in ev:
            out.append(_event_box(r, extra=_field("Stato", tr('<span class="warn">file eliminato con la sessione</span>')),
                                  with_chain=False, keep=True))
    out.append("</section>")
    return "".join(out)


def _where(opened: dict) -> tuple[str, str, str]:
    """Luogo, presenti e indirizzo di partenza della sessione (riga sessione_aperta; casi vecchi: dati del caso)."""
    case, sett = opened.get("case") or {}, opened.get("settings") or {}
    pick = lambda k: str(opened.get(k) or case.get(k) or sett.get(k) or "")  # noqa: E731
    return pick("place"), pick("attendees"), pick("start_url")


def _session_html(case_root: str, sid: str, rows: list[dict]) -> str:
    first = lambda ev: next((r for r in rows if r.get("event") == ev), {})  # noqa: E731
    opened, closed, seal = first("sessione_aperta"), first("sessione_chiusa"), first("sigillo")
    env = opened.get("environment") or {}
    ff = env.get("firefox") or {}
    comp = ff.get("component") or {}
    sett = opened.get("settings") or {}
    ntp, ip, launched = first("ora_ntp"), first("ip_pubblico"), first("browser_avviato")
    dns_rec = first("dns")
    place, attendees, start_url = _where(opened)
    out = [tr("<section class=\"session\"><h2>Sessione {sid}</h2>", sid=_e(sid))]
    out.append(_kv(title=tr("La sessione"), rows=[
        ("Aperta", _e(_local(opened)) + f' <span class="small">(UTC {_e(opened.get("utc"))})</span>'),
        ("Luogo delle operazioni", _e(place) or "—"),
        ("Presenti", _e(attendees) or "—"),
        ("Indirizzo di partenza", f'<span class="mono" style="word-break:break-all">{_e(start_url)}</span>'
         if start_url else tr("pagina bianca")),
        ("Chiusa", (_e(_local(closed)) + f' <span class="small">(UTC {_e(closed.get("utc"))})</span>') if closed
         else tr('<span class="warn">sessione non chiusa</span>')),
        ("Motivo della chiusura", _e(closed.get("reason"))),
        ("Durata", f"{closed.get('duration_s', 0):.0f} s" if closed else ""),
        ("Operatore", _e(opened.get("operator"))),
        ("Identificativo", f'<span class="mono">{_e(opened.get("session_uuid"))}</span>'),
        ("Prove fissate / richieste HTTP", f"{closed.get('evidence', '')} / {closed.get('requests', '')}" if closed
         else ""),
    ]))
    out.append(_kv(title=tr("Ambiente"), rows=[
        ("WebSnex", _e(env.get("websnex_version"))),
        ("PC / utente", _e(f"{env.get('host', '')} / {env.get('os_user', '')}")),
        ("Sistema", _e(env.get("os"))),
        ("Browser", _e(tr("Firefox {version} · canale {channel} · build {build_id}", version=ff.get('version', ''), channel=ff.get('channel', ''), build_id=ff.get('build_id', '')) + (tr(" · portable") if ff.get("portable") else ""))),
        ("Origine del browser", _e(comp.get("source"))),
        ("Percorso del browser", f'<span class="mono">{_e(ff.get("path"))}</span>' if ff.get("path") else ""),
        ("SHA-512 del pacchetto", f'<span class="mono" style="word-break:break-all">'
                                  f'{_e(comp.get("installer_sha512"))}</span>' if comp.get("installer_sha512") else ""),
        ("Profilo", _e(tr(sett.get("profile_mode") or "")) + (tr(" · senza cache su disco") if sett.get("disable_cache") else "")),
    ]))
    if ntp:
        ntp_text = (tr("scarto {offset_s:+.3f} s rispetto a {server}", offset_s=ntp['offset_s'], server=_e(ntp.get('server'))) if "offset_s" in ntp
                    else tr("<span class=\"warn\">non verificata: {error}</span>", error=_e(ntp.get("error"))))
    else:
        ntp_text = tr('<span class="warn">non verificata</span>')
    proxy = sett.get("proxy_mode") or launched.get("proxy") or "nessuno"
    if proxy != "nessuno" and sett.get("proxy_host"):
        proxy += f" {sett.get('proxy_host')}:{sett.get('proxy_port')}"
    out.append(_kv(title=tr("Rete e ora"), rows=[
        ("Orologio del PC", ntp_text),
        ("Uscita in rete", _e(tr("diretta") if proxy == "nessuno" else proxy)),
        ("VPN dichiarata", _e(sett.get("vpn_note"))),
        ("Server DNS", _e(str(dns_rec.get("descr", "")).removeprefix("server DNS: ")) if dns_rec else ""),
        ("Copia dei pacchetti", _capture_text(first("cattura_avviata"), first("cattura_non_avviata"),
                                              first("cattura_pacchetti"))),
        ("IP pubblico di uscita", (f'<span class="mono">{_e(ip.get("response"))}</span> <span class="small">'
                                   f'({_e(ip.get("source"))})</span>') if ip.get("response")
         else (tr("<span class=\"warn\">non rilevato: {error}</span>", error=_e(ip.get("error"))) if ip else "")),
    ]))
    for r in rows:
        if r.get("event") == "rilievo_rete" and r.get("file"):
            path = os.path.join(case_root, r["file"].replace("/", os.sep))
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    lines = f.read().splitlines()
            except OSError:
                lines = [tr("file mancante")]
            out.append(f'<h3>{_e(tr(SURVEY_NAMES.get(r.get("survey"), "Rilievo")))} · {_e(r.get("host"))}</h3>'
                       + _event_box(r, extra=_field("Contenuto del file", f'<pre>{_e(chr(10).join(lines))}</pre>'),
                                    with_chain=False))
        elif r.get("event") == "rilievo_rete" and r.get("skipped"):
            out.append(f'<p class="small">{_e(describe(r))}</p>')

    out.append(_connections_html(case_root, first("cattura_avviata"), first("registro_connessioni"),
                                 first("cattura_pacchetti")))
    out.append(_footprint_html(rows))
    out.append(_recordings_html(rows))
    ev = [r for r in rows if r.get("event") in EVIDENCE and (r.get("file") or r.get("external_path"))]
    out.append(tr("<h3>Prove della sessione ({n_ev})</h3>", n_ev=len(ev)))
    if ev:
        for r in ev:
            extra = _field("Verifica dell'impronta alla data del report",
                           _check_file(case_root, r) or tr("impronta non annotata"))
            if r.get("event") == "filmato_sessione" and r.get("file"):
                extra += _field("Fotogrammi campione",
                                _film_strip(os.path.join(case_root, r["file"].replace("/", os.sep)), r))
            out.append(_event_box(r, extra=extra, with_chain=False, keep=r.get("event") != "filmato_sessione"))
    else:
        out.append(tr('<p class="small">nessuna prova fissata in questa sessione</p>'))
    notes = [r for r in rows if r.get("event") == "nota"]
    if notes:
        out.append(tr("<h3>Annotazioni dell'operatore</h3>"))
        for r in notes:
            out.append(_event_box(r, with_chain=False, keep=True))
    if seal:
        out.append(tr("<h3>Sigillo della sessione</h3>") + _event_box(seal, keep=True))
    out.append(_trust_html(case_root, sid, rows))
    shots = [r for r in rows if r.get("event") == "screenshot" and r.get("file")]
    if shots:
        out.append(tr("<h3>Istantanee</h3>"))
        for r in shots:
            img = _thumb(os.path.join(case_root, r["file"].replace("/", os.sep)))
            out.append(_event_box(r, extra=_field("Immagine", img), with_chain=False))
    out.append("</section>")
    return "".join(out)


def branding(settings: Settings) -> dict:
    """Logo e intestazione dell'ente (configurazione generale) pronti per il report."""
    lines = [str(getattr(settings, f"org_line{i}", "") or "").strip() for i in (1, 2, 3)]
    out = {"lines": lines, "logo": "", "logo_file": "", "logo_sha256": ""}
    path = str(getattr(settings, "org_logo", "") or "").strip()
    if path and os.path.isfile(path):
        try:
            from PIL import Image

            with Image.open(path) as im:
                im = im.convert("RGBA")
                im.thumbnail((900, 600))
                buf = io.BytesIO()
                im.save(buf, "PNG", optimize=True)
            out["logo"] = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
            out["logo_file"] = path
            out["logo_sha256"] = custody.file_hashes(path)["sha256"]
        except Exception:  # noqa: BLE001 - logo non leggibile: il report esce senza
            pass
    return out


def _cover(case: dict, brand: dict, kind: str, subtitle: str, now: datetime) -> str:
    lines = brand.get("lines") or ["", "", ""]
    org = ""
    if brand.get("logo"):
        org += f'<img src="{brand["logo"]}">'
    for i, line in enumerate(lines, 1):
        if line:
            org += f'<div class="l{i}">{_e(line)}</div>'
    rows = [("Caso", _e(case.get("case_number"))), ("Oggetto", _e(case.get("case_title"))),
            ("Disposto da", _e(case.get("authority"))), ("Incarico", _e(case.get("assignment"))),
            ("Operatore", _e(" · ".join(x for x in (case.get("operator_name"), case.get("operator_role")) if x))),
            ("Ente / studio", _e(case.get("agency")))]
    return (f'<section class="cover"><div class="org">{org}</div>'
            f'<div class="what"><div class="k">{_e(tr("Report di acquisizione forense web"))}</div>'
            f'<div class="t">{_e(kind)}</div><div class="s">{_e(subtitle)}</div></div>'
            f'{_kv_table(rows)}'
            f'<div class="bottom"><div><div class="brand">Web<span>Snex</span></div>WebSnex {__version__}</div>'
            f'<div style="text-align:right">{_e(tr("generato il {when}", when=now.strftime("%d/%m/%Y %H:%M:%S %z")))}'
            '</div></div>'
            '</section>')


def _verification_html(check: dict) -> str:
    """Esito delle verifiche fatte al sigillo del caso."""
    if not check:
        return ""
    out = [tr('<h2>Verifiche alla chiusura del caso</h2>')]
    chain = (tr("<span class=\"ok\">integro</span> · {chain}", chain=_e(check.get("chain"))) if check.get("chain_ok")
             else tr("<span class=\"bad\">ALTERATO</span> · {chain}", chain=_e(check.get("chain"))))
    opened = check.get("open_sessions") or []
    out.append(_kv(title=tr("Esito complessivo"), rows=[
        ("Registro di audit", chain),
        ("Impronte dei file delle sessioni", tr('<span class="ok">tutte coincidenti</span>') if not check.get("problems")
         else tr("<span class=\"bad\">{problems} problemi: file diversi o mancanti, marca o firma non valide</span>", problems=check.get("problems"))),
        ("Sessioni non chiuse", f'<span class="warn">{_e(", ".join(opened))}</span>' if opened else tr("nessuna")),
    ]))
    for m in check.get("manifests", []):
        if m.get("deleted"):
            out.append(_kv(title=tr("Sessione {session} · eliminata", session=_e(m.get("session"))), rows=[
                ("Esito", tr('<span class="warn">sessione eliminata dall\'operatore prima della chiusura del caso: i suoi '
                          'file non esistono più, la sua eliminazione è annotata nel registro di audit</span>')),
                ("Eliminata (UTC)", _e(m.get("deleted_utc"))), ("Motivo", _e(m.get("reason")))]))
            continue
        bad = (m.get("changed") or []) + (m.get("missing") or [])
        if not m.get("manifest"):
            esito = tr('<span class="warn">manifest assente</span>')
        elif bad or m.get("manifest_sha256_ok") is False:
            esito = '<span class="bad">' + "<br>".join(_e(x) for x in (
                [tr("modificato {x}", x=x) for x in m.get("changed") or []] + [tr("mancante {x}", x=x) for x in m.get("missing") or []]
                + ([tr("manifest.json non coincide con il suo .sha256")] if m.get("manifest_sha256_ok") is False else [])
            )) + "</span>"
        else:
            esito = tr('<span class="ok">integra</span>')
        ts, sg = m.get("timestamp") or {}, m.get("signature") or {}
        out.append(_kv(title=tr("Sessione {session}", session=_e(m.get("session"))), rows=[
            ("Manifest", tr("presente") if m.get("manifest") else tr("assente")),
            ("File elencati nel manifest", str(m.get("files", 0))),
            ("File con impronta coincidente", str(m.get("ok", 0))),
            ("Marca temporale del manifest", (_verdict(ts) + (f' · {_e(ts.get("gen_time_utc"))} · {_e(ts.get("tsa"))}'
                                                              if ts.get("ok") else "")) if ts else ""),
            ("Firma del manifest", (_verdict(sg) + (f' · {_e(sg.get("signer"))}' if sg.get("ok") else ""))
             if sg else ""),
            ("Esito", esito)]))
    out.append(tr('<p class="small">Dopo questo report il caso viene sigillato: seal.json elenca l\'impronta '
               'SHA-256 di ogni file della cartella del caso, questo report compreso, e l\'ultima riga del registro di '
               'audit ("caso sigillato") porta l\'impronta di seal.json. Da quel momento i file sono di sola lettura e '
               'WebSnex non aggiunge più nulla al caso.</p>'))
    return "".join(out)


def build_html(case_root: str, brand: dict | None = None, only_session: str = "", check: dict | None = None,
               kind: str = "") -> str:
    """Il report come pagina HTML autonoma (nessun file esterno): del caso intero o di una sola sessione."""
    audit_path = os.path.join(case_root, "audit.jsonl")
    with open(audit_path, encoding="utf-8") as f:
        audit = [json.loads(line) for line in f if line.strip()]
    try:
        with open(os.path.join(case_root, "case.json"), encoding="utf-8") as f:
            case = json.load(f).get("case", {})
    except (OSError, ValueError):
        case = next((r.get("case", {}) for r in reversed(audit) if r.get("case")), {})
    try:
        chain_ok, chain_text = custody.verify(audit_path)
    except (OSError, ValueError) as e:
        chain_ok, chain_text = False, tr("non leggibile: {e}", e=e)
    chained = any("hash" in r for r in audit)
    sessions: dict[str, list[dict]] = {}
    for r in audit:
        sessions.setdefault(str(r.get("session", "")), []).append(r)
    sessions.pop("", None)
    deleted = {str(r.get("deleted_session")): r for r in audit if r.get("event") == "sessione_eliminata"}
    for sid in deleted:
        sessions.setdefault(sid, [])
    rows_shown = audit
    if only_session:
        sessions = {only_session: sessions.get(only_session, []) + ([deleted[only_session]]
                                                                     if only_session in deleted else [])}
        rows_shown = sessions[only_session]
    evidence = [r for r in rows_shown if r.get("event") in EVIDENCE and r.get("file")
                and str(r.get("session")) not in deleted]
    now = datetime.now().astimezone()
    brand = brand or {"lines": ["", "", ""]}
    if not kind:
        kind = tr("Sessione {only_session}", only_session=only_session) if only_session else tr("Report del caso")
    subtitle = tr("Caso {case_number}", case_number=case.get("case_number", "")) + (f' · {case.get("case_title")}' if case.get("case_title") else "")

    out = [f'<!DOCTYPE html><html lang="{language()}"><head><meta charset="utf-8"><title>WebSnex · {_e(kind)} · {tr("caso")} '
           f'{_e(case.get("case_number"))}</title><style>{CSS}</style></head><body>']
    out.append(_cover(case, brand, kind, subtitle, now))
    out.append(tr("<h1>Caso {case_number}</h1><div class=\"small\">{case_title}</div>", case_number=_e(case.get("case_number")), case_title=_e(case.get("case_title"))))
    out.append(tr("<h2>Il caso</h2>") + _kv([(label, _e(case.get(k))) for k, label in CASE_LABELS]))
    out.append(tr("<h2>Chi ha operato</h2>") + _kv([(label, _e(case.get(k))) for k, label in OPERATOR_LABELS]))

    out.append(tr("<h2>Riepilogo</h2>"))
    if not chained:
        chain = tr('<span class="warn">registro senza catena di hash (opzione disattivata)</span>')
    elif chain_ok:
        chain = tr("<span class=\"ok\">integro</span> · {chain_text}", chain_text=_e(chain_text))
    else:
        chain = tr("<span class=\"bad\">ALTERATO</span> · {chain_text}", chain_text=_e(chain_text))
    out.append(_kv(title=tr("Il registro di audit"), rows=[
        ("Sessioni", str(len(sessions)) + (tr(" (di cui {n_x} eliminate dall'operatore)", n_x=len([x for x in sessions if x in deleted])) if any(x in deleted for x in sessions) else "")),
        ("Prove fissate", str(len(evidence))),
        (tr("Operazioni nel registro di audit") + (" (sessione)" if only_session else ""), str(len(rows_shown))),
        ("Primo / ultimo evento", _e(f"{_local(rows_shown[0])}  /  {_local(rows_shown[-1])}") if rows_shown else ""),
        ("Registro di audit del caso", chain),
        ("Ultima impronta del registro", f'<span class="mono" style="word-break:break-all">'
                                         f'{_e(audit[-1].get("hash"))}</span>' if audit and audit[-1].get("hash") else ""),
    ]))
    for sid, rows in sessions.items():
        if not rows:
            continue
        o = next((r for r in rows if r.get("event") == "sessione_aperta"), rows[0])
        c = next((r for r in rows if r.get("event") == "sessione_chiusa"), {})
        s = next((r for r in rows if r.get("event") == "sigillo"), {})
        ts = next((r for r in rows if r.get("event") == "marca_temporale"), {})
        sg = next((r for r in rows if r.get("event") == "firma_manifest"), {})
        d = deleted.get(sid, {})
        out.append(_kv(title=tr("Sessione {sid}", sid=_e(sid)) + (tr(" · ELIMINATA") if d else ""), rows=[
            ("Eliminata", (f'<span class="warn">{_e(_local(d))} (UTC {_e(d.get("utc"))}) {tr("da")} {_e(d.get("operator"))}'
                           + (tr(" · motivo: {reason}", reason=_e(d.get("reason"))) if d.get("reason") else "") + '</span>') if d else ""),
            ("Aperta", f"{_e(_local(o))} (UTC {_e(o.get('utc'))})"),
            ("Luogo delle operazioni", _e(_where(o)[0]) or "—"), ("Presenti", _e(_where(o)[1]) or "—"),
            ("Chiusa", f"{_e(_local(c))} (UTC {_e(c.get('utc'))})" if c else tr('<span class="warn">non chiusa</span>')),
            ("Prove fissate", _e(c.get("evidence", "—"))), ("Richieste HTTP", _e(c.get("requests", "—"))),
            ("Manifest", _e(s.get("manifest"))),
            ("Sigillo della sessione (SHA-256 del manifest)",
             f'<span class="mono" style="word-break:break-all">{_e(s.get("manifest_sha256"))}</span>'
             if s.get("manifest_sha256") else "—"),
            ("Marca temporale del manifest",
             (f'{_e(ts.get("gen_time_local"))} · {_e((ts.get("tsa_certificate") or {}).get("subject_cn") or ts.get("tsa_name"))}'
              if not ts.get("error") else tr("<span class=\"bad\">non ottenuta: {error}</span>", error=_e(ts.get("error")))) if ts else ""),
            ("Firma del manifest",
             (tr("{subject_cn} <span class=\"small\">(emesso da {issuer_cn})</span>", subject_cn=_e((sg.get("signer") or {}).get("subject_cn")), issuer_cn=_e((sg.get("signer") or {}).get("issuer_cn")))
              if not sg.get("error") and not sg.get("skipped") else
              (tr('<span class="warn">NON firmato per scelta dell\'operatore</span>') if sg.get("skipped")
               else tr("<span class=\"bad\">non apposta: {error}</span>", error=_e(sg.get("error"))))) if sg else "")]))
    out.append(tr('<p class="small">Le impronte sono state ricalcolate sui file al momento del report: la voce '
               '"Verifica dell\'impronta" di ogni prova dice se coincide ancora con quella scritta nel registro '
               'quando il file è nato. '
               'Gli orari sono in ora locale del PC; il registro riporta anche l\'ora UTC di ogni evento.</p>'))
    if check:
        out.append(_verification_html(check))

    for sid, rows in sessions.items():
        if sid in deleted:
            out.append(_deleted_session_html(sid, rows, deleted[sid]))
        elif rows:
            out.append(_session_html(case_root, sid, rows))

    title = (tr("Catena di custodia · operazioni della sessione") if only_session
             else tr("Catena di custodia · registro di audit completo"))
    out.append(tr("<section class=\"session\"><h2>{title}</h2><p class=\"small\">File audit.jsonl · "
                  "{n_rows_shown} operazioni", title=title, n_rows_shown=len(rows_shown))
               + (tr(" della sessione su {n_audit} del caso", n_audit=len(audit)) if only_session else "") + tr(" · {chain}. Un riquadro per ogni operazione, con tutti i campi scritti nel registro e, in "
                                                                                            "fondo, l'impronta SHA-256 della riga e quella della riga precedente che la lega alla "
                                                                                            "catena.</p>", chain=chain))
    for r in rows_shown:
        out.append(_event_box(r))
    out.append("</section>")
    logo_note = (tr(" Logo dell'intestazione: SHA-256 {logo_sha256}.", logo_sha256=_e(brand["logo_sha256"])) if brand.get("logo_sha256") else "")
    out.append(tr("<footer>Report generato da WebSnex {version__} dalla cartella del caso. Il report non "
                  "sostituisce le prove: fanno fede i file originali, il registro di audit (audit.jsonl) e i "
                  "manifest delle sessioni. L'impronta di questo report è annotata nel registro di audit "
                  "dopo la sua creazione.{logo_note}</footer></body></html>", version__=__version__, logo_note=logo_note))
    return "".join(out)


def _page_overlay(brand: dict, label: str, pages: int) -> str:
    """Testata (logo e intestazione in piccolo) e numero di pagina, una pagina A4 per ogni pagina del report."""
    logo = f'<img src="{brand["logo"]}">' if brand.get("logo") else ""
    lines = [x for x in brand.get("lines") or [] if x]
    text = "".join(f'<div class="{"b" if i == 0 else ""}">{_e(x)}</div>' for i, x in enumerate(lines))
    if not logo and not text:
        text = '<div class="b">Web<span style="color:#4a63b5">Snex</span></div>'
    css = ("@page{size:A4;margin:0}html,body{margin:0;padding:0;background:transparent}"
           "*{box-sizing:border-box}"
           'body{font-family:"Segoe UI","Helvetica Neue",Arial,sans-serif;color:#38424d}'
           ".pg{position:relative;width:210mm;height:296.5mm;overflow:hidden;break-after:page}"
           ".pg:last-child{break-after:auto}"
           ".hd{position:absolute;top:6mm;left:13mm;right:13mm;height:13mm;display:flex;align-items:center;"
           "border-bottom:.7pt solid #4a63b5;padding-bottom:1.2mm}"
           ".hd img{max-height:11mm;max-width:32mm;margin-right:3.5mm}"
           ".tx{font-size:6.8pt;line-height:1.25}.tx .b{font-weight:700;color:#151a21;font-size:7.4pt}"
           ".rt{margin-left:auto;text-align:right;font-size:6.6pt;color:#5b6673;line-height:1.3}"
           ".ft{position:absolute;bottom:5.5mm;left:13mm;right:13mm;display:flex;justify-content:space-between;"
           "font-size:6.6pt;color:#5b6673;border-top:.5pt solid #aab4c0;padding-top:1mm}")
    body = []
    for i in range(1, pages + 1):
        body.append(f'<div class="pg"><div class="hd">{logo}<div class="tx">{text}</div><div class="rt">'
                    f'{_e(label)}<br>WebSnex {__version__}</div></div>'
                    f'<div class="ft"><span>{_e(label)}</span><span>{_e(tr("pagina {i} di {n}", i=i, n=pages))}</span></div></div>')
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(body)}</body></html>'


class _Printer:
    """Firefox senza finestra (profilo usa e getta, WebDriver BiDi) per stampare piu' pagine in PDF."""

    def __init__(self, settings: Settings) -> None:
        ff = firefox.find(settings.firefox_path)
        if not ff:
            raise RuntimeError(tr("Firefox non trovato: scaricalo dalla scheda Componenti per creare il PDF."))
        self.profile = os.path.join(WORK_DIR, f"report-profile-{int(time.time() * 1000)}")
        firefox.write_profile(self.profile, Settings())          # nessun proxy: la pagina e' un file locale
        port = firefox.free_port()
        self.proc = firefox.launch(ff, self.profile, port, settings, headless=True)
        self.bidi = BiDi(port, lambda _m, _p: None)
        self.ctx = None
        try:
            self.bidi.connect()
            self.bidi.call("session.new", {"capabilities": {}})
            for attempt in range(40):          # senza finestra, la prima scheda arriva un attimo dopo la sessione
                try:
                    self.ctx = self.bidi.call("browsingContext.create", {"type": "tab"})["context"]
                    if self.ctx:
                        break
                except BiDiError:
                    if attempt == 39:
                        raise
                time.sleep(0.25)
        except Exception:
            self.close()
            raise

    def print(self, html_path: str, pdf_path: str, margins: dict, background: bool = True) -> None:
        url = "file:///" + os.path.abspath(html_path).replace("\\", "/").lstrip("/").replace(" ", "%20")
        self.bidi.call("browsingContext.navigate", {"context": self.ctx, "url": url, "wait": "complete"}, timeout=120)
        r = self.bidi.call("browsingContext.print", {
            "context": self.ctx, "background": background, "shrinkToFit": False,
            "page": {"width": 21.0, "height": 29.7}, "margin": margins}, timeout=300)
        with open(pdf_path, "wb") as f:
            f.write(base64.b64decode(r["data"]))

    def close(self) -> None:
        try:
            self.bidi.call("browser.close", {}, timeout=8)
        except Exception:  # noqa: BLE001
            pass
        self.bidi.close()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
        for _ in range(20):
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                break
            time.sleep(0.5)


BODY_MARGINS = {"top": 2.4, "bottom": 1.7, "left": 1.3, "right": 1.3}     # spazio per testata e numero di pagina


def _stamp(printer: _Printer, pdf_path: str, brand: dict, label: str) -> bool:
    """Testata e numero di pagina su ogni pagina tranne la copertina (pypdf). False se pypdf manca."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        return False
    reader = PdfReader(pdf_path)
    n = len(reader.pages)
    over_html = pdf_path + ".testata.html"
    over_pdf = pdf_path + ".testata.pdf"
    try:
        with open(over_html, "w", encoding="utf-8") as f:
            f.write(_page_overlay(brand, label, n))
        printer.print(over_html, over_pdf, {"top": 0, "bottom": 0, "left": 0, "right": 0}, background=False)
        over = PdfReader(over_pdf)
        writer = PdfWriter(clone_from=reader)
        for i, page in enumerate(writer.pages):
            if 0 < i < len(over.pages):
                page.merge_page(over.pages[i])
        writer.add_metadata({"/Title": label, "/Producer": f"WebSnex {__version__}"})
        tmp = pdf_path + ".tmp"
        with open(tmp, "wb") as f:
            writer.write(f)
        os.replace(tmp, pdf_path)
    finally:
        for p in (over_html, over_pdf):
            try:
                os.remove(p)
            except OSError:
                pass
    return True


def html_to_pdf(html_path: str, pdf_path: str, settings: Settings, brand: dict | None = None,
                label: str = "") -> None:
    """Stampa in PDF con Firefox senza finestra; con `brand` aggiunge testata e numeri di pagina."""
    printer = _Printer(settings)
    try:
        printer.print(html_path, pdf_path, BODY_MARGINS)
        if brand is not None:
            _stamp(printer, pdf_path, brand, label)
    finally:
        printer.close()


def _record(case_root: str, settings: Settings, paths: list[tuple[str, str]]) -> list[dict]:
    """Annota i report nel registro di audit; restituisce file, dimensione e impronta di ognuno."""
    out = []
    log = custody.Custody(os.path.join(case_root, "audit.jsonl"), chained=settings.hash_chain)
    try:
        log.common = {"session": "", "operator": settings.operator_name}
        for path, what in paths:
            rel = os.path.relpath(path, case_root).replace(os.sep, "/")
            hashes = custody.file_hashes(path)
            log.add("report", descr=tr("{what} creato: {rel}", what=what, rel=rel), file=rel, size=os.path.getsize(path), hashes=hashes)
            out.append({"file": rel, "size": os.path.getsize(path), "sha256": hashes["sha256"], "what": what})
    finally:
        log.close()
    for path, _what in paths:
        if path.endswith(".pdf"):
            with open(path + ".sha256", "w", encoding="utf-8") as f:
                f.write(f"{custody.file_hashes(path)['sha256']}  {os.path.basename(path)}\n")
    return out


def build(case_root: str, settings: Settings, progress: Callable[[str], None] = lambda _t: None) -> tuple[str, str]:
    """Report intermedio: crea reports/report-<data>.html e .pdf nella cartella del caso e li annota nel registro
    di audit. Restituisce (pdf, html). Non va chiamata mentre una sessione del caso e' aperta."""
    if not os.path.isfile(os.path.join(case_root, "audit.jsonl")):
        raise RuntimeError(tr("In questa cartella non c'è un registro di audit: apri prima una sessione del caso."))
    if os.path.isfile(os.path.join(case_root, "seal.json")):
        raise RuntimeError(tr("Il caso è sigillato: i report finali sono già nella cartella reports del caso."))
    progress(tr("preparo il report…"))
    brand = branding(settings)
    page = build_html(case_root, brand, kind=tr("Report intermedio del caso"))
    folder = os.path.join(case_root, "reports")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    html_path = os.path.join(folder, f"report-{stamp}.html")
    pdf_path = os.path.join(folder, f"report-{stamp}.pdf")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    progress(tr("creo il PDF…"))
    case_no = _case_number(case_root)
    html_to_pdf(html_path, pdf_path, settings, brand, tr("Caso {case_no} · report intermedio", case_no=case_no))
    _record(case_root, settings, [(pdf_path, tr("report del caso")), (html_path, tr("report del caso (HTML)"))])
    progress(tr("report pronto"))
    return pdf_path, html_path


def _case_number(case_root: str) -> str:
    try:
        with open(os.path.join(case_root, "case.json"), encoding="utf-8") as f:
            return str(json.load(f).get("case", {}).get("case_number") or os.path.basename(case_root))
    except (OSError, ValueError):
        return os.path.basename(case_root)


def build_final(case_root: str, settings: Settings, check: dict,
                progress: Callable[[str], None] = lambda _t: None) -> list[dict]:
    """Report finali alla chiusura del caso, in reports/: il caso con tutte le sessioni e una per sessione.
    Li annota nel registro di audit e restituisce file, dimensione e impronta di ognuno."""
    from .cases import load_case

    brand = branding(settings)
    info = load_case(case_root)
    case_no = info.number
    folder = os.path.join(case_root, "reports")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    jobs = [(build_html(case_root, brand, check=check, kind=tr("Report finale del caso")),
             f"finale-{stamp}-caso", tr("Caso {case_no} · report finale", case_no=case_no), tr("report finale del caso"))]
    for s in info.active_sessions:             # le sessioni eliminate restano nel report del caso
        jobs.append((None, f"finale-{stamp}-sessione-{s.sid}", tr("Caso {case_no} · sessione {sid}", case_no=case_no, sid=s.sid),
                     tr("report della sessione {sid}", sid=s.sid)))
    done: list[tuple[str, str]] = []
    made: list[str] = []
    printer = _Printer(settings)
    try:
        for n, (page, name, label, what) in enumerate(jobs):
            progress(tr("report {x} di {n_jobs}: {what}…", x=n + 1, n_jobs=len(jobs), what=what))
            if page is None:
                page = build_html(case_root, brand, only_session=name.rsplit("sessione-", 1)[1],
                                  kind=tr("Report della sessione {sid}", sid=name.rsplit('sessione-', 1)[1]))
            html_path = os.path.join(folder, name + ".html")
            pdf_path = os.path.join(folder, name + ".pdf")
            made += [html_path, pdf_path]
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(page)
            printer.print(html_path, pdf_path, BODY_MARGINS)
            if not _stamp(printer, pdf_path, brand, label):
                progress(tr("pypdf non installato: report senza testata e numeri di pagina"))
            done += [(pdf_path, what), (html_path, what + " (HTML)")]
    except BaseException:
        for p in made:                         # niente report a meta' nella cartella del caso
            try:
                os.remove(p)
            except OSError:
                pass
        raise
    finally:
        printer.close()
    return _record(case_root, settings, done)


def export_sheet(pdf_path: str, settings: Settings, data: dict) -> str:
    """Attestazione di esportazione in PDF: intestazione dell'ente, file zip, impronta, date. Restituisce il PDF."""
    brand = branding(settings)
    now = datetime.now().astimezone()
    org = f'<img src="{brand["logo"]}">' if brand.get("logo") else ""
    org += "".join(f'<div class="l{i}">{_e(x)}</div>' for i, x in enumerate(brand.get("lines") or [], 1) if x)
    case = data.get("case") or {}

    def when(iso) -> str:
        try:
            return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).strftime("%d/%m/%Y %H:%M:%S (UTC%z)")
        except ValueError:
            return str(iso or "")
    data = {**data, "created_local": when(data.get("created_local")), "exported_local": when(data.get("exported_local")),
            "sealed_local": when(data.get("sealed_local"))}
    rows = [
        ("Caso", _e(data.get("case_number"))), ("Oggetto", _e(case.get("case_title"))),
        ("File zip esportato", f'<span class="mono">{_e(data.get("zip_name"))}</span>'),
        ("Percorso dell'esportazione", f'<span class="mono">{_e(data.get("zip_path"))}</span>'),
        ("Dimensione", _e(_size(data.get("zip_size")))),
        ("Impronta SHA-256 dello zip", f'<span class="mono" style="word-break:break-all">{_e(data.get("sha256"))}'
                                       '</span>'),
        ("File con l'impronta", f'<span class="mono">{_e(data.get("zip_name"))}.sha256</span>'),
        ("Data di creazione dello zip", _e(data.get("created_local")) + f' (UTC {_e(data.get("created_utc"))})'),
        ("Data di esportazione", _e(data.get("exported_local")) + f' (UTC {_e(data.get("exported_utc"))})'),
        ("Origine", _e(data.get("origin"))),
        ("Impronta SHA-256 di seal.json (sigillo del caso)", f'<span class="mono" style="word-break:break-all">'
                                                             f'{_e(data.get("seal_sha256"))}</span>'),
        ("Caso sigillato il", _e(data.get("sealed_local"))),
        ("File contenuti", _e(data.get("files"))),
        ("Verifica della copia", _e(data.get("verification"))),
        ("Esportato da", _e(data.get("operator"))),
    ]
    page = (f'<!DOCTYPE html><html lang="{language()}"><head><meta charset="utf-8"><title>{_e(tr("Esportazione"))} {_e(data.get("zip_name"))}'
            f'</title><style>{CSS}@page{{margin:12mm 13mm 12mm 13mm}}.cover .org img{{max-height:24mm;margin-bottom:4mm}}'
            f'.cover .org .l1{{font-size:13pt}}.cover .what{{padding:5mm 0}}.f{{padding:2px 8px 3px 8px}}</style>'
            f'</head><body><section class="cover" style="min-height:0;break-after:auto">'
            f'<div class="org" style="margin-top:2mm">{org}</div>'
            f'<div class="what" style="margin-top:6mm"><div class="k">WebSnex · {_e(tr("acquisizione forense web"))}</div>'
            f'<div class="t">{_e(tr("Attestazione di esportazione"))}</div><div class="s">{_e(tr("Caso"))} {_e(data.get("case_number"))}</div>'
            f'</div></section>{_kv(rows, title=tr("Archivio esportato"), keep=False)}'
            + tr('<p class="small">Per verificare lo zip ricevuto: calcolarne l\'impronta SHA-256 (in Windows: '
                 '<span class="mono">certutil -hashfile nome.zip SHA256</span>) e confrontarla con quella riportata '
                 'qui e nel file .sha256. Dentro lo zip, seal.json elenca l\'impronta di ogni file del caso e il '
                 'registro di audit ne riporta la catena.</p>')
            + '<footer>' + _e(tr("Generato da WebSnex {version} il {when}.", version=__version__,
                                 when=now.strftime("%d/%m/%Y %H:%M:%S %z"))) + '</footer></body></html>')
    html_path = pdf_path[:-4] + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    try:
        printer = _Printer(settings)
        try:
            printer.print(html_path, pdf_path, BODY_MARGINS)
        finally:
            printer.close()
    finally:
        try:
            os.remove(html_path)
        except OSError:
            pass
    return pdf_path
