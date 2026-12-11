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
import shutil
import subprocess
import time
from datetime import datetime
from typing import Callable

from . import __version__, custody, firefox
from .bidi import BiDi, BiDiError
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
    "sessione_aperta": "Sessione aperta", "ora_ntp": "Verifica dell'ora", "rete": "Rete",
    "browser_avviato": "Browser avviato", "bidi": "Controllo del browser", "ip_pubblico": "IP pubblico",
    "rilievo_rete": "Rilievo di rete", "navigazione": "Navigazione", "pagina_caricata": "Pagina caricata",
    "screenshot": "Istantanea", "html": "Sorgente della pagina", "nota": "Annotazione", "download": "File scaricato", "download_avviato": "Download avviato",
    "download_annullato": "Download non completato",
    "registro_rete": "Registro di rete", "profilo": "Profilo del browser", "sessione_chiusa": "Sessione chiusa",
    "sigillo": "Sigillo", "report": "Report", "cattura_avviata": "Copia dei pacchetti avviata",
    "cattura_non_avviata": "Copia dei pacchetti non avviata", "cattura_pacchetti": "Copia dei pacchetti",
    "chiavi_tls": "Chiavi TLS", "registro_connessioni": "Registro delle connessioni",
}
EVIDENCE = ("screenshot", "html", "download", "rilievo_rete", "registro_rete", "cattura_pacchetti",
            "registro_connessioni", "chiavi_tls")
SURVEY_NAMES = {"dns": "Indirizzi IP del sito (DNS)", "whois": "Intestatario del dominio (whois)",
                "traceroute": "Strada fino al sito (traceroute)"}
MAX_SURVEY_LINES = 70

CSS = """
@page { size: A4; margin: 14mm 13mm 15mm 13mm; }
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
.box { border: 1px solid #c9d0d9; border-radius: 4px; padding: 7px 9px; margin: 6px 0; break-inside: avoid; }
.shot { break-inside: avoid; margin: 8px 0 12px 0; border: 1px solid #c9d0d9; border-radius: 4px; padding: 7px 9px; }
.shot img { max-width: 100%; max-height: 118mm; border: 1px solid #c9d0d9; display: block; margin: 5px auto 3px; }
pre { font-size: 7.2pt; background: #f3f5f8; border: 1px solid #dde2e8; border-radius: 4px; padding: 6px 8px;
      white-space: pre-wrap; word-break: break-all; margin: 4px 0 8px 0; }
.small { font-size: 8pt; color: #5b6673; }
.session { break-before: page; }
footer { margin-top: 18px; border-top: 1px solid #aab4c0; padding-top: 6px; font-size: 7.6pt; color: #5b6673; }
"""


def _e(v) -> str:
    return html.escape("" if v is None else str(v))


def _kv(rows) -> str:
    out = [f"<tr><td>{_e(k)}</td><td>{v}</td></tr>" for k, v in rows if v not in ("", None)]
    return f'<table class="kv">{"".join(out)}</table>' if out else '<p class="small">nessun dato indicato</p>'


def _local(entry: dict, seconds: bool = True) -> str:
    t = str(entry.get("local", ""))
    return (t[:10] + " " + t[11:19 if seconds else 16]) if len(t) >= 19 else t


def _size(n) -> str:
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    return f"{n:,} byte".replace(",", ".")


def describe(e: dict) -> str:
    """Una riga leggibile per un evento del registro (per i registri scritti prima del campo `descr`)."""
    if e.get("descr"):
        return str(e["descr"])
    ev = e.get("event", "")
    for key in ("note", "url", "file", "reason", "response", "server", "vpn", "manifest"):
        if e.get(key):
            return f"{EVENT_NAMES.get(ev, ev)}: {e[key]}"
    return EVENT_NAMES.get(ev, ev)


def _thumb(path: str) -> str:
    """L'istantanea ridotta per la stampa (JPEG incorporato). Le pagine lunghe mostrano solo la parte alta."""
    try:
        from PIL import Image

        Image.MAX_IMAGE_PIXELS = None
        with Image.open(path) as im:
            im = im.convert("RGB")
            cut = im.height > im.width * 1.5
            if cut:
                im = im.crop((0, 0, im.width, int(im.width * 1.5)))
            if im.width > 1100:
                im = im.resize((1100, round(im.height * 1100 / im.width)))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=72, optimize=True)
        note = '<div class="small">Pagina lunga: qui la parte alta. Il file originale è integro nella cartella ' \
               'della sessione.</div>' if cut else ""
        return f'<img src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}">{note}'
    except Exception:  # noqa: BLE001 - file mancante o non leggibile: il report lo dice
        return '<div class="bad">File dell\'istantanea non leggibile.</div>'


def _check_file(case_root: str, e: dict) -> str:
    """Ricalcola l'impronta del file e la confronta con quella nel registro."""
    path = e.get("external_path") or os.path.join(case_root, str(e.get("file", "")).replace("/", os.sep))
    want = (e.get("hashes") or {}).get("sha256")
    if not os.path.isfile(path):
        return '<span class="bad">file mancante</span>'
    if not want:
        return ""
    got = custody.file_hashes(path)["sha256"]
    return '<span class="ok">verificata</span>' if got == want else '<span class="bad">NON COINCIDE</span>'


def _hashes(e: dict) -> str:
    return "<br>".join(f"{_e(a.upper())} {_e(h)}" for a, h in (e.get("hashes") or {}).items())


def _capture_text(started: dict, failed: dict, closed: dict) -> str:
    if failed:
        return f'<span class="warn">non avviata: {_e(failed.get("error"))}</span>'
    if not started:
        return ""
    text = f"solo il traffico del browser forense · {started.get('engine')} · scheda {started.get('interface')}"
    if started.get("filter"):
        text += f" · filtro «{started.get('filter')}»"
    if started.get("wireshark_version"):
        text += f" · Wireshark {started.get('wireshark_version')} · Npcap {started.get('npcap_version')}"
    if closed.get("packets"):
        text += f" · {closed['packets']} pacchetti, dal {closed.get('first_packet')} al {closed.get('last_packet')}"
    if closed and closed.get("readable") is False:
        return _e(text) + ' · <span class="bad">file non leggibile da capinfos</span>'
    return _e(text)


def _connections_html(case_root: str, started: dict, log: dict, closed: dict) -> str:
    """Come e' stata fatta la copia dei pacchetti e l'elenco delle connessioni del browser (dal relay)."""
    if not started:
        return ""
    out = ["<h3>Copia dei pacchetti: metodo</h3>",
           '<p class="small">La copia contiene soltanto il traffico del browser forense. Il browser è stato '
           'configurato per uscire in rete unicamente attraverso un relay locale di WebSnex, che inoltra i byte '
           'senza aprirli né modificarli (la cifratura TLS resta tra browser e sito) e apre ogni connessione, '
           f'richieste DNS comprese, da una porta locale riservata ({_e(started.get("filter"))}), annotando porta '
           'locale, indirizzo e porta di destinazione. dumpcap, il motore di cattura di Wireshark, ha registrato '
           'solo quell\'intervallo di porte; alla chiusura sono stati tenuti soltanto i pacchetti delle '
           'connessioni annotate dal relay e il resto è stato scartato'
           + (f' ({_e(closed.get("foreign_packets_discarded"))} pacchetti estranei scartati, '
              f'{_e(closed.get("packets"))} tenuti)' if closed.get("packets") is not None else "")
           + '. Il registro delle connessioni qui sotto elenca ciò che il browser ha chiesto al relay ed è il '
           'riscontro della cattura.</p>']
    if not log.get("file"):
        return "".join(out)
    rows = []
    try:
        with open(os.path.join(case_root, log["file"].replace("/", os.sep)), encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError):
        out.append('<p class="bad">Registro delle connessioni non leggibile.</p>')
    rows.sort(key=lambda r: r.get("opened_utc", ""))
    if rows:
        out.append(f"<h3>Connessioni del browser ({len(rows)})</h3><table><tr><th>Aperta (UTC)</th><th>Nome chiesto"
                   "</th><th>Indirizzo</th><th>Porta locale</th><th>Inviati</th><th>Ricevuti</th></tr>")
        for r in rows[:300]:
            where = (f'{_e(r.get("remote_ip"))}:{_e(r.get("remote_port"))}' if r.get("remote_ip")
                     else f'<span class="warn">{_e(r.get("error"))}</span>')
            note = ' <span class="warn">(DNS fuori dalla cattura)</span>' if r.get("dns_fallback") else ""
            out.append(f'<tr><td class="t">{_e(str(r.get("opened_utc", ""))[11:23])}</td>'
                       f'<td>{_e(("DNS " + r["dns"]) if r.get("dns") else str(r.get("host")) + ":" + str(r.get("port")))}'
                       f'{note}</td><td class="mono">{where}</td>'
                       f'<td>{_e(r.get("local_port"))}</td><td>{_size(r.get("bytes_sent"))}</td>'
                       f'<td>{_size(r.get("bytes_received"))}</td></tr>')
        out.append("</table>")
        if len(rows) > 300:
            out.append(f'<p class="small">Altre {len(rows) - 300} connessioni nel file {_e(log["file"])}.</p>')
    return "".join(out)


def _session_html(case_root: str, sid: str, rows: list[dict]) -> str:
    first = lambda ev: next((r for r in rows if r.get("event") == ev), {})  # noqa: E731
    opened, closed, seal = first("sessione_aperta"), first("sessione_chiusa"), first("sigillo")
    env = opened.get("environment") or {}
    ff = env.get("firefox") or {}
    comp = ff.get("component") or {}
    sett = opened.get("settings") or {}
    ntp, ip, launched = first("ora_ntp"), first("ip_pubblico"), first("browser_avviato")
    out = [f'<section class="session"><h2>Sessione {_e(sid)}</h2>']
    out.append(_kv([
        ("Aperta", _e(_local(opened)) + f' <span class="small">(UTC {_e(opened.get("utc"))})</span>'),
        ("Chiusa", (_e(_local(closed)) + f' <span class="small">(UTC {_e(closed.get("utc"))})</span>') if closed
         else '<span class="warn">sessione non chiusa</span>'),
        ("Motivo della chiusura", _e(closed.get("reason"))),
        ("Durata", f"{closed.get('duration_s', 0):.0f} s" if closed else ""),
        ("Operatore", _e(opened.get("operator"))),
        ("Identificativo", f'<span class="mono">{_e(opened.get("session_uuid"))}</span>'),
        ("Prove fissate / richieste HTTP", f"{closed.get('evidence', '')} / {closed.get('requests', '')}" if closed
         else ""),
    ]))
    out.append("<h3>Ambiente</h3>")
    out.append(_kv([
        ("WebSnex", _e(env.get("websnex_version"))),
        ("PC / utente", _e(f"{env.get('host', '')} / {env.get('os_user', '')}")),
        ("Sistema", _e(env.get("os"))),
        ("Browser", _e(f"Firefox {ff.get('version', '')} · canale {ff.get('channel', '')} · build "
                       f"{ff.get('build_id', '')}" + (" · portable" if ff.get("portable") else ""))),
        ("Origine del browser", _e(comp.get("source"))),
        ("SHA-512 del pacchetto", f'<span class="mono" style="font-size:6.6pt">{_e(comp.get("installer_sha512"))}'
                                  '</span>' if comp.get("installer_sha512") else ""),
        ("Profilo", _e(sett.get("profile_mode")) + (" · senza cache su disco" if sett.get("disable_cache") else "")),
    ]))
    out.append("<h3>Rete e ora</h3>")
    if ntp:
        ntp_text = (f"scarto {ntp['offset_s']:+.3f} s rispetto a {_e(ntp.get('server'))}" if "offset_s" in ntp
                    else f'<span class="warn">non verificata: {_e(ntp.get("error"))}</span>')
    else:
        ntp_text = '<span class="warn">non verificata</span>'
    proxy = sett.get("proxy_mode") or launched.get("proxy") or "nessuno"
    if proxy != "nessuno" and sett.get("proxy_host"):
        proxy += f" {sett.get('proxy_host')}:{sett.get('proxy_port')}"
    out.append(_kv([
        ("Orologio del PC", ntp_text),
        ("Uscita in rete", _e("diretta" if proxy == "nessuno" else proxy)),
        ("VPN dichiarata", _e(sett.get("vpn_note"))),
        ("Copia dei pacchetti", _capture_text(first("cattura_avviata"), first("cattura_non_avviata"),
                                              first("cattura_pacchetti"))),
        ("IP pubblico di uscita", (f'<span class="mono">{_e(ip.get("response"))}</span> <span class="small">'
                                   f'({_e(ip.get("source"))})</span>') if ip.get("response")
         else (f'<span class="warn">non rilevato: {_e(ip.get("error"))}</span>' if ip else "")),
    ]))
    for r in rows:
        if r.get("event") == "rilievo_rete" and r.get("file"):
            path = os.path.join(case_root, r["file"].replace("/", os.sep))
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    lines = f.read().splitlines()
            except OSError:
                lines = ["file mancante"]
            more = len(lines) - MAX_SURVEY_LINES
            text = "\n".join(lines[:MAX_SURVEY_LINES]) + (f"\n[… altre {more} righe nel file]" if more > 0 else "")
            out.append(f"<h3>{_e(SURVEY_NAMES.get(r.get('survey'), 'Rilievo'))} · {_e(r.get('host'))}</h3>"
                       f'<div class="small">{_e(r["file"])} · SHA-256 <span class="mono">'
                       f'{_e((r.get("hashes") or {}).get("sha256"))}</span></div><pre>{_e(text)}</pre>')
        elif r.get("event") == "rilievo_rete" and r.get("skipped"):
            out.append(f'<p class="small">{_e(describe(r))}</p>')

    out.append(_connections_html(case_root, first("cattura_avviata"), first("registro_connessioni"),
                                 first("cattura_pacchetti")))
    ev = [r for r in rows if r.get("event") in EVIDENCE and (r.get("file") or r.get("external_path"))]
    out.append(f"<h3>Prove della sessione ({len(ev)})</h3>")
    if ev:
        out.append('<table><tr><th>#</th><th>Ora</th><th>Tipo</th><th>File e origine</th><th>Impronte</th>'
                   '<th>Oggi</th></tr>')
        for r in ev:
            origin = f'<br><span class="small">{_e(r.get("url"))}</span>' if r.get("url") else ""
            out.append(f'<tr><td class="n">{r.get("seq")}</td><td class="t">{_e(_local(r)[11:])}</td>'
                       f'<td>{_e(EVENT_NAMES.get(r["event"], r["event"]))}</td>'
                       f'<td>{_e(r.get("file") or r.get("external_path"))}<br><span class="small">{_size(r.get("size"))}</span>'
                       f'{origin}</td>'
                       f'<td class="h">{_hashes(r)}</td><td class="t">{_check_file(case_root, r)}</td></tr>')
        out.append("</table>")
    else:
        out.append('<p class="small">nessuna prova fissata in questa sessione</p>')
    notes = [r for r in rows if r.get("event") == "nota"]
    if notes:
        out.append("<h3>Annotazioni dell'operatore</h3><table><tr><th>#</th><th>Ora</th><th>Testo</th>"
                   "<th>Pagina</th></tr>")
        for r in notes:
            out.append(f'<tr><td class="n">{r.get("seq")}</td><td class="t">{_e(_local(r)[11:])}</td>'
                       f'<td>{_e(r.get("note"))}</td><td class="small">{_e(r.get("url"))}</td></tr>')
        out.append("</table>")
    if seal:
        out.append('<div class="box"><b>Sigillo della sessione</b><br>'
                   f'{_e(seal.get("manifest"))} · {seal.get("files")} file<br>'
                   f'<span class="mono" style="font-size:7.4pt">SHA-256 {_e(seal.get("manifest_sha256"))}</span></div>')
    shots = [r for r in rows if r.get("event") == "screenshot" and r.get("file")]
    if shots:
        out.append("<h3>Istantanee</h3>")
        for r in shots:
            kind = "pagina intera" if r.get("kind") == "full_page" else "area visibile"
            out.append(f'<div class="shot"><b>#{r.get("seq")} · {_e(_local(r))} · {kind}</b><br>'
                       f'<span class="small">{_e(r.get("title"))}<br>{_e(r.get("url"))}</span>'
                       f'{_thumb(os.path.join(case_root, r["file"].replace("/", os.sep)))}'
                       f'<span class="mono" style="font-size:6.8pt">{_e(r["file"])}<br>SHA-256 '
                       f'{_e((r.get("hashes") or {}).get("sha256"))}</span></div>')
    out.append("</section>")
    return "".join(out)


def build_html(case_root: str) -> str:
    """Il report del caso come pagina HTML autonoma (nessun file esterno)."""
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
        chain_ok, chain_text = False, f"non leggibile: {e}"
    chained = any("hash" in r for r in audit)
    sessions: dict[str, list[dict]] = {}
    for r in audit:
        sessions.setdefault(str(r.get("session", "")), []).append(r)
    sessions.pop("", None)
    evidence = [r for r in audit if r.get("event") in EVIDENCE and r.get("file")]
    now = datetime.now().astimezone()

    out = [f'<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>WebSnex · report del caso '
           f'{_e(case.get("case_number"))}</title><style>{CSS}</style></head><body>']
    out.append('<header><div><div class="brand">Web<span>Snex</span></div><div class="sub">report di acquisizione '
               f'forense web</div></div><div class="right">generato il {now.strftime("%d/%m/%Y %H:%M:%S %z")}<br>'
               f'WebSnex {__version__}</div></header>')
    out.append(f'<h1>Caso {_e(case.get("case_number"))}</h1><div class="small">{_e(case.get("case_title"))}</div>')
    out.append("<h2>Il caso</h2>" + _kv([(label, _e(case.get(k))) for k, label in CASE_LABELS]))
    out.append("<h2>Chi ha operato</h2>" + _kv([(label, _e(case.get(k))) for k, label in OPERATOR_LABELS]))

    out.append("<h2>Riepilogo</h2>")
    if not chained:
        chain = '<span class="warn">registro senza catena di hash (opzione disattivata)</span>'
    elif chain_ok:
        chain = f'<span class="ok">integro</span> · {_e(chain_text)}'
    else:
        chain = f'<span class="bad">ALTERATO</span> · {_e(chain_text)}'
    out.append(_kv([
        ("Sessioni", str(len(sessions))),
        ("Prove fissate", str(len(evidence))),
        ("Operazioni nel registro di audit", str(len(audit))),
        ("Primo / ultimo evento", _e(f"{_local(audit[0])}  /  {_local(audit[-1])}") if audit else ""),
        ("Registro di audit", chain),
        ("Ultima impronta del registro", f'<span class="mono" style="font-size:7pt">{_e(audit[-1].get("hash"))}'
                                         '</span>' if audit and audit[-1].get("hash") else ""),
    ]))
    out.append('<table><tr><th>Sessione</th><th>Aperta</th><th>Chiusa</th><th>Prove</th><th>Richieste</th>'
               '<th>Sigillo (SHA-256 del manifest)</th></tr>')
    for sid, rows in sessions.items():
        o = next((r for r in rows if r.get("event") == "sessione_aperta"), rows[0])
        c = next((r for r in rows if r.get("event") == "sessione_chiusa"), {})
        s = next((r for r in rows if r.get("event") == "sigillo"), {})
        out.append(f'<tr><td class="t mono">{_e(sid)}</td><td class="t">{_e(_local(o))}</td>'
                   f'<td class="t">{_e(_local(c)) if c else "—"}</td><td>{c.get("evidence", "—")}</td>'
                   f'<td>{c.get("requests", "—")}</td><td class="h">{_e(s.get("manifest_sha256")) or "—"}</td></tr>')
    out.append("</table>")
    out.append('<p class="small">Le impronte sono state ricalcolate sui file al momento del report: la colonna '
               '"Oggi" delle prove dice se coincidono ancora con quelle scritte nel registro quando il file è nato. '
               'Gli orari sono in ora locale del PC; il registro riporta anche l\'ora UTC di ogni evento.</p>')

    for sid, rows in sessions.items():
        out.append(_session_html(case_root, sid, rows))

    out.append('<section class="session"><h2>Catena di custodia · registro di audit completo</h2>'
               f'<p class="small">File audit.jsonl · {len(audit)} operazioni · {chain}. Ogni riga è legata alla '
               'precedente dalla sua impronta SHA-256: qui sono riportati i primi 16 caratteri, il file contiene '
               'l\'impronta intera e tutti i dettagli di ogni operazione.</p>'
               '<table class="audit"><tr><th>#</th><th>Data e ora</th><th>Sessione</th><th>Operatore</th>'
               '<th>Operazione</th><th>Descrizione</th><th>Impronta</th></tr>')
    for r in audit:
        out.append(f'<tr><td class="n">{r.get("seq")}</td><td class="t">{_e(_local(r))}</td>'
                   f'<td class="t mono">{_e(r.get("session"))}</td><td>{_e(r.get("operator"))}</td>'
                   f'<td>{_e(EVENT_NAMES.get(r.get("event"), r.get("event")))}</td><td>{_e(describe(r))}</td>'
                   f'<td class="h">{_e(str(r.get("hash", ""))[:16])}</td></tr>')
    out.append("</table></section>")
    out.append(f'<footer>Report generato da WebSnex {__version__} dalla cartella del caso. Il report non sostituisce '
               'le prove: fanno fede i file originali, il registro di audit (audit.jsonl) e i manifest delle '
               'sessioni. L\'impronta di questo report è annotata nel registro di audit dopo la sua creazione.'
               '</footer></body></html>')
    return "".join(out)


def html_to_pdf(html_path: str, pdf_path: str, settings: Settings) -> None:
    """Stampa in PDF con Firefox senza finestra (profilo usa e getta, WebDriver BiDi)."""
    ff = firefox.find(settings.firefox_path)
    if not ff:
        raise RuntimeError("Firefox non trovato: scaricalo dalla scheda Componenti per creare il PDF.")
    profile = os.path.join(WORK_DIR, f"report-profile-{int(time.time())}")
    firefox.write_profile(profile, Settings())                 # nessun proxy: la pagina e' un file locale
    port = firefox.free_port()
    proc = firefox.launch(ff, profile, port, settings, headless=True)
    bidi = BiDi(port, lambda _m, _p: None)
    try:
        bidi.connect()
        bidi.call("session.new", {"capabilities": {}})
        ctx = None
        for attempt in range(40):              # senza finestra, la prima scheda arriva un attimo dopo la sessione
            try:
                ctx = bidi.call("browsingContext.create", {"type": "tab"})["context"]
                if ctx:
                    break
            except BiDiError:
                if attempt == 39:
                    raise
            time.sleep(0.25)
        url = "file:///" + os.path.abspath(html_path).replace("\\", "/").replace(" ", "%20")
        bidi.call("browsingContext.navigate", {"context": ctx, "url": url, "wait": "complete"}, timeout=120)
        r = bidi.call("browsingContext.print", {
            "context": ctx, "background": True, "shrinkToFit": False,
            "page": {"width": 21.0, "height": 29.7},
            "margin": {"top": 1.4, "bottom": 1.5, "left": 1.3, "right": 1.3}}, timeout=300)
        with open(pdf_path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        try:
            bidi.call("browser.close", {}, timeout=8)
        except Exception:  # noqa: BLE001
            pass
    finally:
        bidi.close()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.terminate()
        for _ in range(20):
            shutil.rmtree(profile, ignore_errors=True)
            if not os.path.exists(profile):
                break
            time.sleep(0.5)


def build(case_root: str, settings: Settings, progress: Callable[[str], None] = lambda _t: None) -> tuple[str, str]:
    """Crea reports/report-<data>.html e .pdf nella cartella del caso e li annota nel registro di audit.
    Restituisce (pdf, html). Non va chiamata mentre una sessione del caso e' aperta."""
    if not os.path.isfile(os.path.join(case_root, "audit.jsonl")):
        raise RuntimeError("In questa cartella non c'è un registro di audit: apri prima una sessione del caso.")
    progress("preparo il report…")
    page = build_html(case_root)
    folder = os.path.join(case_root, "reports")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    html_path = os.path.join(folder, f"report-{stamp}.html")
    pdf_path = os.path.join(folder, f"report-{stamp}.pdf")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    progress("creo il PDF…")
    html_to_pdf(html_path, pdf_path, settings)
    log = custody.Custody(os.path.join(case_root, "audit.jsonl"), chained=settings.hash_chain)
    try:
        log.common = {"session": "", "operator": settings.operator_name}
        for path in (pdf_path, html_path):
            rel = os.path.relpath(path, case_root).replace(os.sep, "/")
            hashes = custody.file_hashes(path)
            log.add("report", descr=f"report del caso creato: {rel}", file=rel, size=os.path.getsize(path),
                    hashes=hashes)
    finally:
        log.close()
    with open(pdf_path + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{custody.file_hashes(pdf_path)['sha256']}  {os.path.basename(pdf_path)}\n")
    progress("report pronto")
    return pdf_path, html_path
