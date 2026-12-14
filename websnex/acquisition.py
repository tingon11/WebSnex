# WebSnex — sessione di acquisizione.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Una sessione di acquisizione forense: fascicolo, browser isolato, prove, registro di audit.

Struttura (una cartella per caso, dentro una cartella per sessione):

    <caso>/
        case.json               dati del caso, dell'operatore e dell'ambiente (ultima sessione)
        audit.jsonl             registro di audit del caso: ogni operazione, a catena di hash
        <AAAAMMGG-HHMMSS>/      una sessione di acquisizione
            screenshots/        PNG (area visibile o pagina intera)
            video/              video della pagina (file originale o registrazione del lettore) e
                                filmato della sessione (filmato-sessione-NN.avi + fotogrammi CSV)
            html/               sorgente DOM delle pagine
            network/            registro HTTP (WebDriver BiDi), contenuti delle risposte, session.har, rilievi
                                di rete
            manifest.json       alla chiusura: hash di ogni file della sessione
            manifest.json.sha256
            manifest.json.p7s   firma CMS staccata del manifest (certificato .p12/.pfx dell'operatore), se attiva
            manifest.json.tsr   marca temporale RFC 3161 del manifest (risposta della TSA), se attiva

Tutti i metodi pubblici sono bloccanti: l'interfaccia li chiama da un thread.
"""
from __future__ import annotations

import getpass
import queue
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import uuid
import threading
import time
from datetime import datetime
from typing import Callable

import contextlib

from . import __version__, capture, cases, dnsconf, firefox, footprint, tor, har, netcheck, ntp, pki, relay, screenrec, tools, video
from .bidi import BiDi, BiDiError
from .custody import Custody, file_hashes, now
from .paths import DEFAULT_CASES_DIR, WORK_DIR
from .settings import CASE_FIELDS, Settings
from .i18n import tr

NET_EVENTS = ["network.beforeRequestSent", "network.responseCompleted", "network.fetchError"]
PAGE_EVENTS = ["browsingContext.load", "browsingContext.contextCreated", "browsingContext.contextDestroyed",
               "browsingContext.downloadWillBegin"]


def _safe(text: str) -> str:
    return re.sub(r"[^\w.-]+", "-", text.strip(), flags=re.UNICODE).strip("-") or "caso"


class Acquisition:
    """emit(kind, payload) viene chiamata dai thread di lavoro: log, state, stats, error."""

    def __init__(self, settings: Settings, emit: Callable[[str, object], None]) -> None:
        self.s = settings
        self.emit = emit
        self.algos = ("sha256",) + (("sha1",) if settings.hash_sha1 else ()) + (("md5",) if settings.hash_md5 else ())
        self.case_root = ""          # cartella del caso (audit.jsonl, case.json)
        self.case_dir = ""           # cartella di questa sessione
        self.session_id = ""
        self.custody: Custody | None = None
        self.proc: subprocess.Popen | None = None
        self.bidi: BiDi | None = None
        self.profile_dir = ""
        self.ff: firefox.FirefoxInfo | None = None
        self.running = False
        self.stopping = False
        self.started_at = 0.0
        self.requests = 0
        self.evidence = 0
        self._n = 0
        self._net = None
        self._net_lock = threading.Lock()
        self._top: list[str] = []
        self._pre: threading.Thread | None = None
        self._dl_lock = threading.Lock()
        self._dl_seen: set[str] = set()
        self.cap: capture.Capture | None = None
        self.relay: relay.Relay | None = None
        self.tls_keys = ""
        self.tor: tor.TorProcess | None = None   # Tor avviato da WebSnex per questa sessione
        self._tor_stopped = False
        self.dns: dict = {"mode": "sistema", "label": "del PC", "servers": [], "doh": ""}
        self._service: set[str] = set()        # schede di servizio (rilievo dell'IP): non sono pagine visitate
        self.downloads_dir = ""
        self.capturing = False               # istantanea della pagina intera in corso
        self.video: video.VideoJob | None = None   # acquisizione video in corso
        self.signer: pki.Signer | None = None      # certificato dell'operatore, aperto dall'interfaccia con la password
        self.sign_skipped = False                  # firma attiva ma l'operatore ha scelto di acquisire senza firmare
        self.screenrec: screenrec.SessionRecorder | None = None   # filmato della sessione
        self._collector = ""                       # raccolta dei contenuti delle risposte (HAR), id BiDi
        self._collect_types: list[str] = []
        self._bodies = None                        # network/http-bodies.jsonl
        self._bodyq: queue.Queue | None = None
        self._body_worker: threading.Thread | None = None
        self._bodies_lock = threading.Lock()
        self._bodies_abort = False
        self.bodies_saved = self.bodies_missing = 0
        self._top_all: set[str] = set()            # ogni scheda principale vista nella sessione (pagine del HAR)
        self._loads: dict[str, float] = {}         # navigazione -> ora del caricamento completo (ms), per il HAR
        self.tools: footprint.ToolLog | None = None  # tool-actions.jsonl: cio' che WebSnex fa nel browser
        self._tool_summary: dict = {}

    # ------------------------------------------------------------------ helpers
    def log(self, text: str, kind: str = "") -> None:
        self.emit("log", (time.strftime("%H:%M:%S") + "  " + text, kind))

    def record(self, event: str, text: str, **details) -> dict:
        entry = self.custody.add(event, descr=text, **details) if self.custody else {}
        self.log(text)
        return entry

    def _act(self, name: str, context: str = "", **details):
        """Azione di WebSnex nel browser, annotata in tool-actions.jsonl (vedi footprint.py)."""
        if self.tools is None or self.tools.closed:
            return contextlib.nullcontext({})
        return self.tools.action(name, context, **details)

    def _external(self, kind: str, target: str, **details) -> None:
        """Operazione di rete di WebSnex fuori dal browser (non nel HAR): annotata in tool-actions.jsonl."""
        if self.tools is not None and not self.tools.closed:
            self.tools.external(kind, target, **details)

    def _stats(self) -> None:
        self.emit("stats", {"requests": self.requests, "evidence": self.evidence})

    def _next_name(self, suffix: str) -> str:
        self._n += 1
        return f"{self._n:03d}_{datetime.now().strftime('%Y%m%d-%H%M%S')}_{suffix}"

    def _hash_and_record(self, event: str, path: str, text: str, **details) -> dict:
        hashes = file_hashes(path, self.algos)
        rel = os.path.relpath(path, self.case_root).replace(os.sep, "/")
        self.evidence += 1
        self._stats()
        return self.record(event, f"{text}  {rel}  sha256 {hashes['sha256'][:16]}…", file=rel,
                           size=os.path.getsize(path), hashes=hashes, **details)

    # ------------------------------------------------------------------ avvio
    def start(self) -> None:
        s = self.s
        self.ff = firefox.find(s.firefox_path)
        if not self.ff:
            raise RuntimeError(tr("Firefox non trovato: installa Firefox ESR o indica il percorso nella scheda Browser."))
        base = os.path.normpath(s.output_dir or DEFAULT_CASES_DIR)
        self.session_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.case_root = os.path.join(base, _safe(s.case_number))
        cases.ensure_open(self.case_root)          # caso sigillato: nessuna nuova sessione
        self.case_dir = os.path.join(self.case_root, self.session_id)
        for sub in ("screenshots", "html", "network", "downloads", "video"):
            os.makedirs(os.path.join(self.case_dir, sub), exist_ok=True)
        audit_path = os.path.join(self.case_root, "audit.jsonl")
        resumed = os.path.isfile(audit_path)
        self.custody = Custody(audit_path, chained=s.hash_chain)
        self.custody.common = {"session": self.session_id, "operator": s.operator_name}
        self.started_at = time.time()

        env = {
            "websnex_version": __version__,
            "host": socket.gethostname(),
            "os_user": getpass.getuser(),
            "os": platform.platform(),
            "firefox": {"path": self.ff.path, "version": self.ff.version, "channel": self.ff.channel,
                        "build_id": self.ff.build_id, "portable": self.ff.portable,
                        "component": tools.installed_firefox() if self.ff.portable else None},
        }
        case = {k: getattr(s, k) for k in CASE_FIELDS}
        utc, local = now()
        meta = {}
        try:                                       # la data di apertura del caso resta quella della prima volta
            with open(os.path.join(self.case_root, "case.json"), encoding="utf-8") as f:
                meta = {k: v for k, v in json.load(f).items() if k in ("created_utc", "created_local")}
        except (OSError, ValueError, AttributeError):
            pass
        with open(os.path.join(self.case_root, "case.json"), "w", encoding="utf-8") as f:
            json.dump({**meta, "updated_utc": utc, "updated_local": local, "case": case, "environment": env,
                       "last_session": self.session_id, "settings": s.as_dict()}, f, indent=1, ensure_ascii=False)
        self.record("sessione_aperta", tr("sessione {session_id} aperta nel caso {case_number}", session_id=self.session_id, case_number=s.case_number)
                    + (tr(" (registro di audit ripreso)") if resumed else tr(" (nuovo registro di audit)")),
                    session_uuid=str(uuid.uuid4()), folder=self.session_id, case=case,
                    place=s.place, attendees=s.attendees, start_url=s.start_url, environment=env,
                    settings={k: v for k, v in s.as_dict().items() if k not in CASE_FIELDS})
        self.tools = footprint.ToolLog(os.path.join(self.case_dir, footprint.FILE))
        self.record("registro_azioni_avviato", tr("registro delle azioni di WebSnex nel browser avviato ({file})",
                                                  file=footprint.FILE), file=f"{self.session_id}/{footprint.FILE}")
        if not self.ff.is_esr:
            self.log(tr("attenzione: {x}, non ESR. Per acquisizioni ripetibili è consigliato Firefox ESR.", x=self.ff.label()),
                     "warn")

        if s.ntp_check and s.ntp_server:
            self._external("ntp", s.ntp_server, protocol="NTP (UDP 123)", purpose="clock check")
            try:
                r = ntp.query(s.ntp_server)
                self.record("ora_ntp", tr("ora verificata con {server}: scarto {offset:+.3f} s", server=r['server'], offset=r['offset']),
                            server=r["server"], offset_s=round(r["offset"], 4), delay_s=round(r["delay"], 4))
            except OSError as e:
                self.record("ora_ntp", tr("verifica NTP non riuscita ({ntp_server}): {e}", ntp_server=s.ntp_server, e=e), server=s.ntp_server,
                            error=str(e))
        if s.vpn_note:
            self.record("rete", tr("VPN dichiarata dall'operatore: {vpn_note}", vpn_note=s.vpn_note), vpn=s.vpn_note)
        if s.write_manifest and s.sign_enabled:
            if self.signer:
                i = self.signer.info
                self.record("certificato_firma", tr("il manifest sarà firmato con il certificato di {subject_cn} (emesso da {issuer_cn}, "
                                                    "valido fino al {not_after_utc})", subject_cn=i['subject_cn'], issuer_cn=i['issuer_cn'], not_after_utc=i['not_after_utc']),
                            certificate=i)
            elif self.sign_skipped:
                self.record("certificato_firma", tr("l'operatore ha scelto di acquisire SENZA firmare: il manifest di "
                            "questa sessione NON sarà firmato con il certificato"), skipped=True,
                            reason=tr("scelta dell'operatore all'avvio della sessione"), sign_cert=s.sign_cert)
                self.log(tr("attenzione: sessione senza firma del manifest (scelta dell'operatore)"), "warn")
            else:
                self.record("certificato_firma", tr("firma del manifest attiva ma certificato non aperto: il manifest "
                            "NON sarà firmato"), error=tr("certificato non aperto"))
        if s.write_manifest and s.tsa_enabled:
            ok, why = pki.available()
            self.record("marca_temporale_prevista", tr("alla chiusura il manifest riceverà la marca temporale di {tsa_url}", tsa_url=s.tsa_url) + (tr(" (di riserva: {tsa_fallback})", tsa_fallback=s.tsa_fallback) if s.tsa_fallback.strip() else "")
                        if ok else tr("marca temporale attiva ma non disponibile: {why}", why=why),
                        tsa_url=s.tsa_url, tsa_fallback=s.tsa_fallback, **({} if ok else {"error": why}))

        # profilo isolato: temporaneo (fuori dal fascicolo, cancellato alla fine) o conservato nel fascicolo
        if s.profile_mode.startswith("conserva"):
            self.profile_dir = os.path.join(self.case_dir, "profile")
        else:
            self.profile_dir = os.path.join(WORK_DIR, "profile-" + self.session_id)   # dentro il programma: portable
        self.downloads_dir = os.path.join(self.case_dir, "downloads")
        if s.proxy_mode == "Tor":
            s = self._start_tor(s)
        facts = relay.network_facts() if s.pcap else {}
        self.dns = dnsconf.choice(s, facts.get("dns"))
        direct = firefox.upstream(s) is None
        doh = self.dns["doh"] if direct and not s.pcap else ""
        if s.pcap:
            dns_where = tr("relay della copia dei pacchetti (richieste in chiaro, dentro la cattura) e rilievo DNS")
        elif doh:
            dns_where = tr("browser forense (DNS-over-HTTPS {doh}) e rilievo DNS", doh=doh)
        elif self.dns["servers"]:
            dns_where = tr("rilievo DNS; il browser forense usa il DNS del PC (nessun DNS-over-HTTPS per un IP personalizzato)")
        else:
            dns_where = tr("browser forense e rilievo DNS")
        if not direct and (s.proxy_remote_dns or s.proxy_mode == "Tor" or (s.proxy_mode or "").upper() == "HTTP"):
            dns_where += tr("; i nomi visitati li risolve il proxy")
        self.record("dns", f"server DNS: {self.dns['label']} · {dns_where}", dns_mode=self.dns["mode"],
                    dns_servers=self.dns["servers"] or facts.get("dns", []), doh=doh, applies_to=dns_where)
        prefs = firefox.write_profile(self.profile_dir, s, self.downloads_dir if s.hash_downloads else "",
                                      doh=doh, doh_bootstrap=self.dns["servers"][0] if doh else "")
        relay_port = 0
        if s.pcap:
            # copia dei pacchetti del solo browser: relay locale con porte riservate + pktmon sulla scheda di uscita,
            # ripulito alla chiusura sulle connessioni annotate dal relay
            net_dir = os.path.join(self.case_dir, "network")
            try:
                ok, why = capture.available()
                if not ok:
                    raise RuntimeError(why)
                self.relay = relay.Relay(os.path.join(net_dir, "relay-log.jsonl"), self.dns["servers"] or facts["dns"],
                                         firefox.upstream(s))
                self.cap = capture.Capture(net_dir, facts)
                relay_port = self.relay.port
                self.record("cattura_avviata",
                            tr("copia dei pacchetti del solo browser avviata: scheda {x}, porte riservate {PORT_FIRST}-{PORT_LAST}", x=facts['interface'] or '?', PORT_FIRST=relay.PORT_FIRST, PORT_LAST=relay.PORT_LAST),
                            method=tr("relay locale con porte riservate + pktmon sulla scheda di uscita, ripulito "
                                   "sulle connessioni del relay"), relay_port=relay_port,
                            reserved_ports=f"{relay.PORT_FIRST}-{relay.PORT_LAST}",
                            local_ip=facts["local_ip"], dns_servers=self.dns["servers"] or facts["dns"],
                            upstream=" ".join(map(str, firefox.upstream(s))) if firefox.upstream(s) else "",
                            **self.cap.info)
                if s.tls_keys:
                    self.tls_keys = os.path.join(net_dir, "tls-keys.log")
            except Exception as e:  # noqa: BLE001 - senza cattura la sessione prosegue, ma il registro lo dice
                if self.relay:
                    self.relay.close()
                    self.relay = None
                self.cap = None
                self.record("cattura_non_avviata", tr("copia dei pacchetti NON avviata: {e}", e=e), error=str(e))
                self.log(tr("la sessione prosegue senza copia dei pacchetti"), "warn")
        if relay_port:
            prefs = firefox.write_profile(self.profile_dir, s, self.downloads_dir if s.hash_downloads else "",
                                          relay_port=relay_port)
        port = firefox.free_port()
        self.proc = firefox.launch(self.ff, self.profile_dir, port, s, tls_keys=self.tls_keys)
        self.record("browser_avviato", tr("{x} avviato (pid {pid}), profilo isolato", x=self.ff.label(), pid=self.proc.pid),
                    pid=self.proc.pid, profile=self.profile_dir, bidi_port=port,
                    proxy=s.proxy_mode, prefs=prefs)

        want_net = s.network_log or s.har_export          # il HAR si costruisce dal registro HTTP
        if want_net:
            self._net = open(os.path.join(self.case_dir, "network", "http-log.jsonl"), "a", encoding="utf-8")
        self.bidi = BiDi(port, self._on_event, self._on_closed)
        self.bidi.call = self.tools.wrap(self.bidi.call)      # ogni comando al browser finisce nel registro azioni
        try:
            self.bidi.connect()
            with self._act("session_setup"):
                sess = self.bidi.call("session.new", {"capabilities": {"alwaysMatch": {"acceptInsecureCerts": False}}})
                caps = sess.get("capabilities", {})
                self.record("bidi", tr("WebDriver BiDi collegato ({browserName} {browserVersion})", browserName=caps.get('browserName', ''), browserVersion=caps.get('browserVersion', '')), capabilities=caps)
                self.bidi.call("session.subscribe", {"events": (NET_EVENTS if want_net else []) + PAGE_EVENTS})
                if s.har_export:
                    self._start_collector()
                try:                           # la fine dei download e' un evento recente: se manca, si rimedia alla chiusura
                    self.bidi.call("session.subscribe", {"events": ["browsingContext.downloadEnd"]})
                except BiDiError:
                    pass
                for _ in range(40):            # la prima scheda puo' arrivare un attimo dopo la sessione
                    tree = self.bidi.call("browsingContext.getTree", {"maxDepth": 0})
                    self._top = [c["context"] for c in tree.get("contexts", []) if c.get("context")]
                    if self._top:
                        break
                    time.sleep(0.25)
        except BiDiError:
            self._kill()
            raise
        self._top_all.update(self._top)
        self.running = True
        self.emit("state", "running")
        if s.video:
            self._start_screenrec()
        if s.record_public_ip and s.ip_check_url:
            self._public_ip()
        if s.start_url:
            if s.pre_dns or s.pre_whois or s.pre_trace:
                self._pre = threading.Thread(target=self._site_survey, args=(s.start_url,), daemon=True)
                self._pre.start()
            self.navigate(s.start_url)

    def _site_survey(self, url: str) -> None:
        """Rilievi sul sito di partenza (DNS, whois, traceroute), salvati in network/ con il loro hash."""
        host = netcheck.host_of(url)
        if not host:
            return
        jobs = []
        direct = self.s.proxy_mode == "nessuno"
        via_tor = self.s.proxy_mode == "Tor"
        if netcheck.is_onion(host):
            # servizio onion: non ha DNS, intestatario ne' percorso pubblici, e ogni tentativo uscirebbe da Tor
            if self.s.pre_dns or self.s.pre_whois or self.s.pre_trace:
                self.record("rilievo_rete", tr("DNS, whois e traceroute di {host}: non applicabile, servizio onion "
                                               "della rete Tor", host=host), skipped=True, host=host,
                            reason=tr("non applicabile: servizio onion"))
            return
        if not direct and (self.s.pre_dns or self.s.pre_trace):
            # DNS e traceroute partirebbero dal PC, fuori dal proxy: rivelerebbero l'IP reale al sito e al suo DNS
            self.record("rilievo_rete", tr("DNS e traceroute di {host} saltati: con {proxy_mode} attivo uscirebbero dal PC senza "
                                           "passare dal proxy", host=host, proxy_mode=self.s.proxy_mode), skipped=True, host=host)
        if self.s.pre_dns and direct:
            jobs.append(("dns", tr("risoluzione DNS"), lambda: netcheck.dns(host, self.dns["servers"])[1]))
        if self.s.pre_whois and via_tor:          # con Tor il whois passa da Tor: il PC non contatta i registri
            socks = (self.s.proxy_host or "127.0.0.1", int(self.s.proxy_port) if str(self.s.proxy_port).isdigit()
                     else 9050)
            jobs.append(("whois", tr("whois del dominio (attraverso Tor)"), lambda: netcheck.whois(host, socks)))
        elif self.s.pre_whois:
            jobs.append(("whois", tr("whois del dominio"), lambda: netcheck.whois(host)))
        if self.s.pre_trace and direct:
            jobs.append(("traceroute", "traceroute", lambda: netcheck.traceroute(host)))
        for key, label, fn in jobs:
            if self.stopping:
                return
            self._external(key, host, protocol={"dns": "DNS", "whois": "whois (TCP 43)" + (" via Tor" if via_tor else ""),
                                                "traceroute": "ICMP"}.get(key, key), purpose="site survey")
            try:
                text = fn()
                if not self.custody or self.custody.closed:    # registro gia' chiuso: niente file senza riga di audit
                    return
                utc, _ = now()
                path = os.path.join(self.case_dir, "network", f"{key}_{_safe(host)}.txt")
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"# WebSnex {__version__} · {label} · {host} · {utc}\n{text}")
                if self.custody and not self.custody.closed:
                    self._hash_and_record("rilievo_rete", path, f"{label} di {host}", survey=key, host=host)
            except Exception as e:  # noqa: BLE001
                self.log(tr("{label} non riuscito: {e}", label=label, e=e), "err")

    def _public_ip(self) -> None:
        """IP pubblico di uscita visto dal browser stesso (stesso proxy/VPN), in una scheda di servizio."""
        ctx = None
        act = self._act("public_ip_check", url=self.s.ip_check_url)
        act.__enter__()
        try:
            ctx = self.bidi.call("browsingContext.create", {"type": "tab", "background": True})["context"]
            self._service.add(ctx)
            self.bidi.call("browsingContext.navigate", {"context": ctx, "url": self.s.ip_check_url, "wait": "complete"},
                           timeout=25)
            r = self.bidi.call("script.evaluate", {"expression": "document.body ? document.body.innerText : ''",
                                                   "target": {"context": ctx}, "awaitPromise": False})
            text = str(r.get("result", {}).get("value", "")).strip()[:300]
            self.record("ip_pubblico", tr("IP pubblico di uscita: {t}", t=text), source=self.s.ip_check_url, response=text)
        except BiDiError as e:
            self.record("ip_pubblico", tr("IP pubblico non rilevato: {e}", e=e), source=self.s.ip_check_url, error=str(e))
        finally:
            if ctx:
                try:
                    self.bidi.call("browsingContext.close", {"context": ctx})
                except BiDiError:
                    pass
            act.__exit__(None, None, None)

    # ------------------------------------------------------------------ eventi BiDi
    def _on_event(self, method: str, params: dict) -> None:
        if method.startswith("network."):
            utc, _ = now()
            with self._net_lock:
                if self._net and not self._net.closed:
                    self._net.write(json.dumps({"utc": utc, "event": method, "params": params},
                                               ensure_ascii=False) + "\n")
            if method == "network.responseCompleted" and self._bodyq is not None:
                self._queue_body(params)
            if method == "network.beforeRequestSent" and not params.get("redirectCount"):
                self.requests += 1
                if self.requests % 10 == 0:
                    self._stats()
            elif method == "network.fetchError":
                req = params.get("request", {})
                self.log(tr("errore di rete: {x}  {errorText}", x=req.get('url', '')[:120], errorText=params.get('errorText', '')), "warn")
            return
        if method == "browsingContext.contextCreated" and not params.get("parent"):
            if params.get("context") and params["context"] not in self._top:
                self._top.append(params["context"])
                self._top_all.add(params["context"])
        elif method == "browsingContext.contextDestroyed":
            if params.get("context") in self._top:
                self._top.remove(params["context"])
        elif method == "browsingContext.load":
            if params.get("navigation") and params.get("timestamp"):
                self._loads[params["navigation"]] = params["timestamp"]
            if params.get("context") in self._top and params.get("context") not in self._service \
                    and params.get("url") not in ("about:blank", ""):
                self.record("pagina_caricata", tr("pagina caricata: {url}", url=params.get('url')), url=params.get("url"),
                            context=params.get("context"))
                self._stats()
                if (self.s.shot_on_load and self.s.shot_visible) or self.s.html_on_load:
                    threading.Thread(target=self._on_load, args=(params.get("context"),), daemon=True).start()
        elif method == "browsingContext.downloadWillBegin":
            self.record("download_avviato", tr("download avviato: {url}", url=params.get('url')), url=params.get("url"),
                        filename=params.get("suggestedFilename"))
        elif method == "browsingContext.downloadEnd":
            path = params.get("filepath") or ""
            if params.get("status") == "complete" and path:
                threading.Thread(target=self._download_done, args=(path, params.get("url", "")), daemon=True).start()
            else:
                self.record("download_annullato", tr("download non completato: {url}", url=params.get('url')),
                            url=params.get("url"), status=params.get("status"))

    def _on_load(self, ctx) -> None:
        """A ogni pagina caricata: sorgente con impronta e, se chiesto, istantanea."""
        try:
            if self.s.html_on_load:
                self.save_html(context=ctx, auto=True)
            if self.s.shot_on_load and self.s.shot_visible:
                self.screenshot(full=False, context=ctx)
        except Exception as e:  # noqa: BLE001
            if not self.stopping:
                self.log(tr("acquisizione automatica della pagina non riuscita: {e}", e=e), "err")

    def _download_done(self, path: str, url: str = "") -> None:
        """Impronta di un file scaricato (una volta sola per file)."""
        with self._dl_lock:
            key = os.path.normcase(os.path.abspath(path))
            if key in self._dl_seen or not os.path.isfile(path):
                return
            self._dl_seen.add(key)
        try:
            if os.path.commonpath([key, os.path.normcase(self.case_dir)]) != os.path.normcase(self.case_dir):
                raise ValueError
            self._hash_and_record("download", path, tr("file scaricato"), url=url)
        except ValueError:                     # salvato fuori dalla sessione: impronta si', percorso assoluto
            hashes = file_hashes(path, self.algos)
            self.record("download", tr("file scaricato fuori dalla sessione: {path}  sha256 {x}…", path=path, x=hashes['sha256'][:16]),
                        external_path=path, size=os.path.getsize(path), hashes=hashes, url=url)

    def _on_closed(self) -> None:
        if self.running and not self.stopping:
            threading.Thread(target=self.stop, args=(tr("browser chiuso dall'operatore"),), daemon=True).start()

    # ------------------------------------------------------------------ azioni
    def active_context(self) -> str:
        """La scheda in primo piano (la prima con documento visibile e fuoco)."""
        with self._act("find_active_tab"):
            return self._active_context()

    def _active_context(self) -> str:
        best = None
        for ctx in list(self._top):
            if ctx in self._service:
                continue
            try:
                r = self.bidi.call("script.evaluate", {
                    "expression": "document.visibilityState + '|' + document.hasFocus()",
                    "target": {"context": ctx}, "awaitPromise": False}, timeout=5)
                state = str(r.get("result", {}).get("value", ""))
            except BiDiError:
                continue
            if state == "visible|true":
                return ctx
            if state.startswith("visible") and best is None:
                best = ctx
        if best or self._top:
            return best or self._top[0]
        raise BiDiError(tr("nessuna scheda aperta"))

    def _page_info(self, ctx: str) -> tuple[str, str]:
        with self._act("read_page_info", ctx):
            return self._page_info_raw(ctx)

    def _page_info_raw(self, ctx: str) -> tuple[str, str]:
        try:
            r = self.bidi.call("script.evaluate", {"expression": "JSON.stringify([location.href, document.title])",
                                                   "target": {"context": ctx}, "awaitPromise": False}, timeout=10)
            url, title = json.loads(r["result"]["value"])
            return url, title
        except (BiDiError, KeyError, ValueError):
            return "", ""

    def navigate(self, url: str) -> None:
        if "://" not in url and not url.startswith("about:"):
            url = "https://" + url
        ctx = self.active_context()
        self.record("navigazione", tr("apertura richiesta: {url}", url=url), url=url)
        with self._act("navigate", ctx, url=url, requested_by="operator"):
            self.bidi.call("browsingContext.navigate", {"context": ctx, "url": url, "wait": "none"})

    def screenshot(self, full: bool, context: str | None = None) -> str:
        import base64

        ctx = context or self.active_context()
        url, title = self._page_info(ctx)
        if full:
            self.capturing = True
            try:
                with self._act("screenshot_full_scroll", ctx, url=url) as res:
                    paths = self._full_page_scroll(ctx, url, title, res)
            finally:
                self.capturing = False
            if paths:
                return paths[0]
            # pagina che non scorre nella finestra (contenuto in un riquadro interno): resa del documento intero
        with self._act("screenshot_document" if full else "screenshot_viewport", ctx, url=url):
            r = self.bidi.call("browsingContext.captureScreenshot",
                               {"context": ctx, "origin": "document" if full else "viewport"}, timeout=120)
        path = os.path.join(self.case_dir, "screenshots", self._next_name("pagina.png" if full else "visibile.png"))
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        self._hash_and_record("screenshot", path, "screenshot " + (tr("pagina intera") if full else tr("area visibile")),
                              kind="full_page" if full else "viewport", url=url, title=title,
                              page_modified=False, **({"method": "document"} if full else {}))
        return path

    # ------------------------------------------------------------------ pagina intera per scorrimento
    # Le pagine a scorrimento infinito (Facebook, Instagram, X...) svuotano i contenuti fuori dallo schermo
    # e lasciano solo lo spazio: la resa del documento in un colpo solo esce quasi tutta vuota, con la barra
    # in alto e le colonne "sticky" ridisegnate nel punto in cui si trovava l'operatore. Qui la pagina viene
    # fatta scorrere dall'alto fino in fondo al contenuto gia' caricato al momento del clic, una schermata
    # alla volta: ogni schermata e' resa mentre e' visibile (quindi piena) e le schermate vengono unite.
    FULL_STEP_DELAY_MS = 600           # attesa dopo ogni scorrimento: il sito ridisegna i contenuti
    FULL_MAX_CSS_HEIGHT = 200_000      # oltre, la pagina viene acquisita fino a qui (e lo si annota)
    FULL_PART_PX = 30_000              # altezza massima di un PNG (pixel reali); oltre, piu' file in sequenza

    _JS_PREPARE = """(() => {
      const se = document.scrollingElement || document.documentElement;
      const st = {x: window.scrollX, y: window.scrollY, touched: []};
      window.__websnexShot = st;
      const h = Math.max(se.scrollHeight, document.body ? document.body.scrollHeight : 0);
      return JSON.stringify({x: st.x, y: st.y, h: h, cw: se.clientWidth, ch: se.clientHeight,
                             vh: window.innerHeight, dpr: window.devicePixelRatio});
    })()"""

    # sticky -> static: l'elemento torna al suo posto naturale (come a pagina non scorsa) e non si ripete
    # in ogni schermata; fixed (barre, chat, banner) visibile solo nella prima schermata.
    _JS_STEP = """(async (y, first, delay) => {
      const st = window.__websnexShot;
      const sleep = ms => new Promise(r => setTimeout(r, ms));
      const area = innerWidth * innerHeight;
      for (const el of document.querySelectorAll('body *')) {
        if (el.__websnexShot) continue;
        const cs = getComputedStyle(el);
        if (cs.position === 'sticky' || cs.position === '-webkit-sticky') {
          st.touched.push([el, 'position', el.style.getPropertyValue('position'), el.style.getPropertyPriority('position')]);
          el.style.setProperty('position', 'static', 'important');
          el.__websnexShot = true;
        } else if (!first && cs.position === 'fixed' && cs.visibility !== 'hidden') {
          const r = el.getBoundingClientRect();
          if (r.width * r.height < 0.8 * area) {
            st.touched.push([el, 'visibility', el.style.getPropertyValue('visibility'), el.style.getPropertyPriority('visibility')]);
            el.style.setProperty('visibility', 'hidden', 'important');
            el.__websnexShot = true;
          }
        }
      }
      window.scrollTo({top: y, left: 0, behavior: 'instant'});
      await sleep(delay);
      const pending = Array.from(document.images).filter(i => {
        if (i.complete) return false;
        const r = i.getBoundingClientRect();
        return r.bottom > 0 && r.top < innerHeight;
      });
      await Promise.race([
        Promise.all(pending.map(i => new Promise(r => {
          i.addEventListener('load', r, {once: true}); i.addEventListener('error', r, {once: true}); }))),
        sleep(2500)]);
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      return window.scrollY;
    })"""

    _JS_RESTORE = """(() => {
      const st = window.__websnexShot;
      if (!st) return JSON.stringify({restored: 0, sticky: 0, fixed: 0});
      const out = {restored: st.touched.length, sticky: st.touched.filter(t => t[1] === 'position').length,
                   fixed: st.touched.filter(t => t[1] === 'visibility').length, x: st.x, y: st.y};
      for (const [el, prop, value, prio] of st.touched.reverse()) {
        if (value) el.style.setProperty(prop, value, prio); else el.style.removeProperty(prop);
        delete el.__websnexShot;
      }
      window.scrollTo({top: st.y, left: st.x, behavior: 'instant'});
      delete window.__websnexShot;
      return JSON.stringify(out);
    })()"""

    def _eval(self, ctx: str, expression: str, timeout: float = 20, await_promise: bool = False, args: list | None = None):
        if args is None:
            r = self.bidi.call("script.evaluate", {"expression": expression, "target": {"context": ctx},
                                                   "awaitPromise": await_promise}, timeout=timeout)
        else:                              # funzione costante + argomenti: stessa impronta del codice a ogni passo
            r = self.bidi.call("script.callFunction", {
                "functionDeclaration": expression, "target": {"context": ctx}, "awaitPromise": await_promise,
                "arguments": [{"type": "boolean", "value": a} if isinstance(a, bool) else {"type": "number", "value": a}
                              for a in args]}, timeout=timeout)
        if r.get("type") == "exception":
            raise BiDiError(str(r.get("exceptionDetails", {}).get("text", "errore JavaScript")))
        return r.get("result", {}).get("value")

    def _full_page_scroll(self, ctx: str, url: str, title: str, act: dict | None = None) -> list[str]:
        """Pagina intera per scorrimento e unione. [] se la pagina non scorre nella finestra."""
        import base64
        import io

        from PIL import Image

        info = json.loads(self._eval(ctx, self._JS_PREPARE))
        cw, ch = int(info["cw"]), int(info["ch"])
        total = int(info["h"])
        if cw <= 0 or ch <= 0 or total <= ch + 2:
            self._eval(ctx, self._JS_RESTORE)
            return []
        truncated = total > self.FULL_MAX_CSS_HEIGHT
        total = min(total, self.FULL_MAX_CSS_HEIGHT)
        self.log(tr("pagina intera per scorrimento: {total} px di contenuto già caricato (circa {x} "
                    "schermate); non usare il browser fino al termine", total=total, x=-(-total // ch)), "warn")

        frames: list[tuple[int, bytes]] = []           # (posizione in px CSS, PNG della schermata)
        restored: dict = {}
        try:
            want, last = 0, -1
            while True:
                got = int(self._eval(ctx, self._JS_STEP, timeout=30, await_promise=True,
                                     args=[want, not frames, self.FULL_STEP_DELAY_MS]) or 0)
                if got <= last:                        # la pagina non scende piu'
                    break
                r = self.bidi.call("browsingContext.captureScreenshot", {
                    "context": ctx, "origin": "viewport",
                    "clip": {"type": "box", "x": 0, "y": 0, "width": cw, "height": ch}}, timeout=60)
                frames.append((got, base64.b64decode(r["data"])))
                last = got
                if got + ch >= total:
                    break
                want = got + ch
        finally:
            try:
                restored = json.loads(self._eval(ctx, self._JS_RESTORE) or "{}")
            except (BiDiError, ValueError) as e:
                restored = {"error": str(e)}
                self.log(tr("ripristino della pagina dopo l'istantanea non riuscito: {e}", e=e), "err")
        footprint_info = {"scroll_steps": len(frames), "step_delay_ms": self.FULL_STEP_DELAY_MS,
                          "sticky_made_static": restored.get("sticky", 0),
                          "fixed_hidden_after_first_screen": restored.get("fixed", 0),
                          "restored": "error" not in restored, "scroll_restored_to": int(info["y"])}
        if act is not None:
            act.update(footprint_info)
        if not frames:
            return []

        with Image.open(io.BytesIO(frames[0][1])) as im0:
            width = im0.width
        scale = width / cw                                     # pixel reali per pixel CSS (devicePixelRatio)
        css_h = min(total, frames[-1][0] + ch)
        height = int(round(css_h * scale))
        n_parts = -(-height // self.FULL_PART_PX)
        base = self._next_name("pagina.png")
        paths = []
        for part in range(n_parts):
            top = part * self.FULL_PART_PX
            bottom = min(height, top + self.FULL_PART_PX)
            canvas = Image.new("RGB", (width, bottom - top), (255, 255, 255))
            for pos, data in frames:                       # in ordine: le sovrapposizioni le copre la successiva
                y0 = int(round(pos * scale))
                with Image.open(io.BytesIO(data)) as im:
                    if y0 >= bottom or y0 + im.height <= top:
                        continue
                    canvas.paste(im.convert("RGB"), (0, y0 - top))
            name = base if n_parts == 1 else base.replace("pagina.png", f"pagina-parte{part + 1:02d}.png")
            path = os.path.join(self.case_dir, "screenshots", name)
            canvas.save(path, "PNG", optimize=False)
            canvas.close()
            descr = tr("screenshot pagina intera (per scorrimento")
            descr += tr(", parte {x} di {n_parts})", x=part + 1, n_parts=n_parts) if n_parts > 1 else ")"
            self._hash_and_record("screenshot", path, descr, kind="full_page", method="scroll_stitch",
                                  url=url, title=title, frames=len(frames), css_height=css_h,
                                  device_pixel_ratio=round(scale, 3), part=part + 1, parts=n_parts,
                                  loaded_content_only=True, truncated=truncated,
                                  user_scroll_position=int(info["y"]), page_modified=True,
                                  page_changes=footprint_info)
            paths.append(path)
        if truncated:
            self.log(tr("pagina più lunga di {FULL_MAX_CSS_HEIGHT} px: acquisita fino a quel punto", FULL_MAX_CSS_HEIGHT=self.FULL_MAX_CSS_HEIGHT), "warn")
        return paths

    def save_html(self, context: str | None = None, auto: bool = False) -> str:
        ctx = context or self.active_context()
        url, title = self._page_info(ctx)
        with self._act("save_page_source", ctx, url=url):
            r = self.bidi.call("script.evaluate", {
                "expression": "(document.doctype ? new XMLSerializer().serializeToString(document.doctype) + '\\n' : '')"
                              " + document.documentElement.outerHTML",
                "target": {"context": ctx}, "awaitPromise": False}, timeout=60)
        path = os.path.join(self.case_dir, "html", self._next_name("dom.html"))
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(str(r.get("result", {}).get("value", "")))
        self._hash_and_record("html", path, tr("sorgente della pagina") + (" (automatico)" if auto else ""), url=url,
                              title=title, auto=auto)
        return path

    # ------------------------------------------------------------------ contenuti delle risposte (HAR)
    BODY_MAX_BYTES = 10 << 20          # oltre, il browser non conserva il contenuto (resta solo nel pcapng)
    BODY_SKIP = ("video/", "audio/")   # flussi multimediali: pesanti e gia' acquisibili con «Acquisisci video»

    def _start_collector(self) -> None:
        """Chiede a Firefox di conservare i contenuti delle risposte (e i corpi delle richieste) per il HAR."""
        for types in (["request", "response"], ["response"]):
            try:
                r = self.bidi.call("network.addDataCollector", {"dataTypes": types,
                                                                "maxEncodedDataSize": self.BODY_MAX_BYTES})
                self._collector, self._collect_types = r.get("collector", ""), types
                break
            except BiDiError as e:
                err = str(e)
        if not self._collector:
            self.record("har_contenuti", tr("archivio HAR senza contenuti delle risposte: questa versione di Firefox non li raccoglie "
                                            "via WebDriver BiDi ({err})", err=err), error=err)
            return
        self._bodies = open(os.path.join(self.case_dir, "network", "http-bodies.jsonl"), "a", encoding="utf-8")
        self._bodyq = queue.Queue()
        self._body_worker = threading.Thread(target=self._bodies_loop, daemon=True, name="har-contenuti")
        self._body_worker.start()
        self.record("har_contenuti", tr("contenuti delle risposte raccolti dal browser per l'archivio HAR (fino a {x} MB ciascuno; "
                                        "audio e video esclusi)", x=self.BODY_MAX_BYTES >> 20),
                    data_types=types, max_bytes=self.BODY_MAX_BYTES, method="WebDriver BiDi network.addDataCollector")

    def _queue_body(self, params: dict) -> None:
        req, resp = params.get("request") or {}, params.get("response") or {}
        rid = req.get("request")
        if not rid:
            return
        status = int(resp.get("status") or 0)
        skip = 300 <= status < 400 or str(resp.get("mimeType", "")).lower().startswith(self.BODY_SKIP)
        kinds = ["response"]
        if "request" in self._collect_types and (req.get("bodySize") or 0) > 0:
            kinds.insert(0, "request")
        self._bodyq.put((rid, int(params.get("redirectCount") or 0), kinds, skip))

    def _bodies_loop(self) -> None:
        while True:
            item = self._bodyq.get()
            if item is None or self._bodies_abort:
                return
            rid, rc, kinds, skip = item
            for kind in kinds:
                if self.bidi is None or self.bidi.closed:
                    self.bodies_missing += 1
                    continue
                try:
                    if skip and kind == "response":
                        self.bidi.call("network.disownData", {"dataType": kind, "collector": self._collector,
                                                              "request": rid}, timeout=10)
                        continue
                    r = self.bidi.call("network.getData", {"dataType": kind, "collector": self._collector,
                                                           "request": rid, "disown": True}, timeout=30)
                except BiDiError:
                    if not skip:
                        self.bodies_missing += 1   # contenuto non disponibile (troppo grande, annullato, cache...)
                    continue
                utc, _ = now()
                line = json.dumps({"utc": utc, "request": rid, "redirectCount": rc, "dataType": kind,
                                   "bytes": r.get("bytes")}, ensure_ascii=False) + "\n"
                with self._bodies_lock:
                    if self._bodies_abort or self._bodies.closed:
                        return
                    self._bodies.write(line)
                self.bodies_saved += 1

    BODY_DRAIN_S = 20                  # alla chiusura: attesa massima per gli ultimi contenuti in coda

    def _finish_bodies(self) -> None:
        """Prima di chiudere il browser: scarica gli ultimi contenuti in coda (al massimo BODY_DRAIN_S)."""
        if not self._body_worker:
            return
        pending = self._bodyq.qsize()
        if pending:
            self.log(tr("chiusura: recupero gli ultimi {n} contenuti delle risposte per il HAR…", n=pending))
        self._bodyq.put(None)
        self._body_worker.join(self.BODY_DRAIN_S)
        if self._body_worker.is_alive():
            self._bodies_abort = True
            self.log(tr("contenuti delle risposte: tempo scaduto, gli ultimi restano solo nel registro HTTP"), "warn")
            self._body_worker.join(5)

    def _write_har(self) -> None:
        """Alla chiusura: contenuti con impronta, poi session.har costruito dalle fonti sigillate."""
        net_dir = os.path.join(self.case_dir, "network")
        bodies = os.path.join(net_dir, "http-bodies.jsonl")
        if self._bodies:
            self._bodies_abort = True
            with self._bodies_lock:
                self._bodies.close()
            if os.path.isfile(bodies):
                self._hash_and_record("registro_contenuti", bodies, tr("contenuti delle risposte HTTP ({bodies_saved} salvati, {bodies_missing} non disponibili)", bodies_saved=self.bodies_saved, bodies_missing=self.bodies_missing),
                                      saved=self.bodies_saved, missing=self.bodies_missing)
        log = os.path.join(net_dir, "http-log.jsonl")
        if not os.path.isfile(log):
            self.record("har_non_creato", tr("archivio HAR non creato: manca il registro HTTP"), error="http-log.jsonl")
            return
        path = os.path.join(net_dir, "session.har")
        self.log(tr("chiusura: costruisco l'archivio HAR…"))
        try:
            st = har.build(log, bodies if os.path.isfile(bodies) else "", path, {
                "websnex_version": __version__, "firefox_version": self.ff.version if self.ff else "",
                "case_number": self.s.case_number, "session": self.session_id, "top_contexts": self._top_all,
                "service_contexts": self._service, "loads": self._loads,
                "tool_intervals": self.tools.tagging_intervals() if self.tools else [],
                "tool_navigations": self.tools.navigations if self.tools else {}})
        except Exception as e:  # noqa: BLE001 - le fonti restano sigillate: il HAR si potra' rigenerare
            self.record("har_non_creato", tr("archivio HAR non creato: {e}", e=e), error=str(e))
            return
        self._hash_and_record("har", path, tr("archivio HAR 1.2: {entries} richieste, {pages} pagine, {bodies} contenuti", entries=st['entries'], pages=st['pages'], bodies=st['bodies']), format="HAR 1.2",
                              derived_from=["network/http-log.jsonl"]
                              + (["network/http-bodies.jsonl"] if os.path.isfile(bodies) else []), **st)

    # ------------------------------------------------------------------ filmato della sessione
    def _start_screenrec(self) -> None:
        ok, why = screenrec.available()
        fps = screenrec.parse_fps(self.s.video_fps)
        if not ok:
            self.record("filmato_non_avviato", tr("filmato della sessione NON avviato: {why}", why=why), error=why)
            return
        rec = screenrec.SessionRecorder(os.path.join(self.case_dir, "video"), self.proc.pid, fps,
                                        tr("caso {case} · sessione {session}", case=self.s.case_number,
                                           session=self.session_id), log=self.log)
        try:
            rec.start()
        except Exception as e:  # noqa: BLE001 - senza filmato la sessione prosegue, il registro lo dice
            rec.stop()
            self.record("filmato_non_avviato", tr("filmato della sessione NON avviato: {e}", e=e), error=str(e), fps=fps)
            self.log(tr("la sessione prosegue senza filmato"), "warn")
            return
        self.screenrec = rec
        i = rec.info
        self.record("filmato_avviato", tr("filmato della sessione avviato: {fps} fotogrammi/s, {frame_size}, {capture_method}", fps=fps, frame_size=i['frame_size'], capture_method=i['capture_method']), fps=fps, frame_size=i["frame_size"], capture_method=i["capture_method"],
                    encoder=i["encoder"], start_utc=i["start_utc"])

    def _stop_screenrec(self) -> None:
        rec, self.screenrec = self.screenrec, None
        if not rec:
            return
        self.log(tr("chiusura: chiudo il filmato della sessione…"))
        parts = rec.stop()
        info = rec.info
        info.pop("parts", None)
        for n, part in enumerate(parts, 1):
            if os.path.isfile(part["path"]):
                self._hash_and_record("filmato_sessione", part["path"],
                                      tr("filmato della sessione") + (tr(", parte {n} di {n_parts}", n=n, n_parts=len(parts)) if len(parts) > 1
                                                                   else "") + f" ({part['frames'] / rec.fps:.0f} s)",
                                      part=n, parts=len(parts), part_frames=part["frames"],
                                      part_new_frames=part["new_frames"], part_start_utc=part["start_utc"],
                                      part_end_utc=part["end_utc"], **info)
        if os.path.isfile(rec.timeline):
            self._hash_and_record("filmato_fotogrammi", rec.timeline, tr("orari dei fotogrammi del filmato ({new_frames} immagini nuove su {frames})", new_frames=rec.new_frames, frames=rec.frames),
                                  new_frames=rec.new_frames, frames=rec.frames)
        if not parts:
            self.record("filmato_non_avviato", tr("filmato della sessione: nessun file prodotto")
                        + (f" ({rec.error})" if rec.error else ""), **info)

    # ------------------------------------------------------------------ video
    @property
    def video_active(self) -> bool:
        return bool(self.video and not self.video.done.is_set())

    def video_start(self) -> None:
        """Acquisizione del video della scheda attiva: la pagina viene ricaricata, poi file originale o
        registrazione del lettore (vedi video.py). Bloccante fino alla fine del video o a video_stop()."""
        if self.video_active:
            raise RuntimeError(tr("un'acquisizione video è già in corso"))
        ctx = self.active_context()
        self.video = video.VideoJob(self, ctx)
        with self._act("video_capture", ctx):
            self.video.run()

    def video_stop(self) -> None:
        if self.video_active:
            self.video.request_stop()

    def note(self, text: str) -> None:
        ctx = None
        try:
            ctx = self.active_context()
        except BiDiError:
            pass
        url, _ = self._page_info(ctx) if ctx else ("", "")
        self.record("nota", tr("nota: {t}", t=text), note=text, url=url)

    # ------------------------------------------------------------------ chiusura
    def _kill(self) -> None:
        if self.tor:                           # il Tor avviato da WebSnex non sopravvive alla sessione
            self.tor.stop()
            self.tor, self._tor_stopped = None, True
        if self.bidi:
            self.bidi.close()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def _close_tools(self) -> None:
        """Chiude tool-actions.jsonl e ne annota l'impronta con il riepilogo delle azioni."""
        if self.tools is None or self.tools.closed:
            return
        self._tool_summary = s = self.tools.close()
        eff = s.get("actions_by_effect", {})
        self._hash_and_record(
            "registro_azioni", self.tools.path,
            tr("registro delle azioni di WebSnex nel browser: {n} azioni ({modify} che modificano temporaneamente "
               "la pagina, {nav} navigazioni), {cmd} comandi", n=sum(s.get("actions", {}).values()),
               modify=eff.get("modify", 0), nav=eff.get("navigation", 0), cmd=s.get("commands", 0)), **s)

    def _start_tor(self, s: Settings) -> Settings:
        """Uscita Tor: usa il Tor gia' attivo sull'indirizzo indicato oppure avvia quello di tools/tor.
        Ritorna le impostazioni della sessione con host e porta del SOCKS di Tor."""
        import dataclasses

        host = (s.proxy_host or "127.0.0.1").strip()
        port = int(s.proxy_port) if str(s.proxy_port).isdigit() else 9050
        card = tor.installed() or {}
        if tor.socks_alive(host, port):
            origin = tr("Tor già attivo sul PC ({host}:{port})", host=host, port=port)
            details = {"started_by_websnex": False}
        else:
            self.log(tr("Tor non è attivo su {host}:{port}: avvio il Tor di tools/tor", host=host, port=port))
            self.tor = tor.TorProcess(self.log)
            host, port = "127.0.0.1", self.tor.port
            origin = tr("Tor avviato da WebSnex (tools/tor, porta SOCKS privata {port})", port=port)
            details = {"started_by_websnex": True, "tor_version": tor.tor_version(),
                       "tor_exe_sha256": file_hashes(tor.TOR_EXE)["sha256"],
                       "bundle_version": card.get("version", ""), "bundle_sha256": card.get("package_sha256", ""),
                       "bundle_source": card.get("source", "")}
        self._external("tor_check", "https://check.torproject.org/api/ip", protocol="HTTPS via Tor",
                       purpose="Tor exit check")
        try:
            r = tor.check_exit(port, host)
            exit_text = tr("uscita verificata da check.torproject.org: IP {ip}", ip=r.get("IP", "?")) if                 r.get("IsTor") else tr("ATTENZIONE: check.torproject.org dice che il traffico NON esce da Tor "
                                       "(IP {ip})", ip=r.get("IP", "?"))
            details.update(exit_ip=r.get("IP", ""), is_tor=bool(r.get("IsTor")), check="https://check.torproject.org/api/ip")
        except (OSError, ValueError) as e:
            exit_text = tr("uscita non verificata: {e}", e=e)
            details.update(check_error=str(e))
        self.record("tor", f"{origin} · {exit_text}", socks=f"{host}:{port}", **details)
        s = dataclasses.replace(s, proxy_host=host, proxy_port=str(port))
        self.s = s
        return s

    def stop(self, reason: str | None = None) -> None:
        reason = reason or tr("terminata dall'operatore")
        if self.stopping or not self.custody:
            return
        self.stopping = True
        self.emit("state", "stopping")
        if self.video_active:                  # la registrazione in corso si chiude e riceve la sua impronta
            self.video.request_stop()
            self.video.done.wait(40)
        self._finish_bodies()                  # contenuti per il HAR: servono il browser ancora aperto
        self._stop_screenrec()                 # il filmato arriva fino a un attimo prima della chiusura del browser
        if self.bidi and not self.bidi.closed:
            try:
                with self._act("close_browser"):
                    self.bidi.call("browser.close", {}, timeout=8)      # chiusura ordinata di tutte le finestre
            except BiDiError:
                pass
            if self.proc:
                try:
                    self.proc.wait(10)
                except subprocess.TimeoutExpired:
                    pass
        self._kill()
        self.running = False
        if self._tor_stopped:
            self._tor_stopped = False
            self.record("tor", tr("Tor avviato da WebSnex fermato"), stopped=True)
        if self._pre and self._pre.is_alive():
            self._pre.join(20)                 # un rilievo a meta' (whois) fa in tempo a finire nel registro
        with self._net_lock:
            if self._net:
                self._net.close()
        if self.relay:
            self.relay.close()
        if self.cap:
            try:
                path = self.cap.stop(self.relay.flows if self.relay else [])
                info = dict(self.cap.info)
                if path:
                    self._hash_and_record("cattura_pacchetti", path, tr("copia dei pacchetti chiusa: {packets} pacchetti del browser, {foreign_packets_discarded} "
                                                                        "estranei scartati", packets=info.get('packets', '?'), foreign_packets_discarded=info.get('foreign_packets_discarded', 0)), **info)
                else:
                    self.record("cattura_pacchetti", tr("copia dei pacchetti: nessun file prodotto"), **info)
            except Exception as e:  # noqa: BLE001
                self.record("cattura_pacchetti", tr("chiusura della copia dei pacchetti non riuscita: {e}", e=e), error=str(e))
        if self.relay:
            log = os.path.join(self.case_dir, "network", "relay-log.jsonl")
            if os.path.isfile(log):
                r = self.relay
                self._hash_and_record("registro_connessioni", log,
                                      tr("registro delle connessioni del browser chiuso ({connections} connessioni)", connections=r.connections),
                                      connections=r.connections, failed=r.errors, dns_outside_capture=r.dns_fallbacks)
        if self.tls_keys and os.path.isfile(self.tls_keys):
            self._hash_and_record("chiavi_tls", self.tls_keys, tr("chiavi TLS della sessione"))
        if self.downloads_dir and os.path.isdir(self.downloads_dir):      # download sfuggiti all'evento di fine
            for root, _dirs, names in os.walk(self.downloads_dir):
                for n in sorted(names):
                    if not n.endswith(".part"):
                        self._download_done(os.path.join(root, n))
        self._close_tools()
        net = os.path.join(self.case_dir, "network", "http-log.jsonl")
        if os.path.isfile(net):
            self._hash_and_record("registro_rete", net, tr("registro di rete chiuso ({requests} richieste)", requests=self.requests),
                                  requests=self.requests)
        if self.s.har_export:
            self._write_har()
        if self.profile_dir and not self.profile_dir.startswith(self.case_dir):
            for _ in range(20):                 # i processi di Firefox lasciano i file qualche istante dopo l'uscita
                shutil.rmtree(self.profile_dir, ignore_errors=True)
                if not os.path.exists(self.profile_dir):
                    break
                time.sleep(0.5)
            gone = not os.path.exists(self.profile_dir)
            self.record("profilo", tr("profilo temporaneo del browser eliminato") if gone else
                        tr("profilo temporaneo NON eliminato (file ancora in uso): {profile_dir}", profile_dir=self.profile_dir),
                        profile=self.profile_dir, deleted=gone)
        duration = round(time.time() - self.started_at, 1)
        self.record("sessione_chiusa", tr("sessione chiusa: {reason} (durata {duration:.0f} s)", reason=reason, duration=duration), reason=reason,
                    duration_s=duration, evidence=self.evidence, requests=self.requests)
        if self.s.write_manifest:
            try:
                self._manifest()
            except OSError as e:
                self.log(tr("manifest non scritto: {e}", e=e), "err")
        self.signer = None
        self.custody.close()
        self.emit("state", "stopped")

    def _manifest(self) -> None:
        files = []
        for root, dirs, names in os.walk(self.case_dir):
            dirs[:] = [d for d in dirs if os.path.join(root, d) != os.path.join(self.case_dir, "profile")]
            for n in sorted(names):
                p = os.path.join(root, n)
                rel = os.path.relpath(p, self.case_dir).replace(os.sep, "/")
                if rel.startswith("manifest.json"):
                    continue
                files.append({"file": rel, "size": os.path.getsize(p), **file_hashes(p, self.algos)})
        utc, local = now()
        path = os.path.join(self.case_dir, "manifest.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"generated_utc": utc, "generated_local": local, "case_number": self.s.case_number,
                       "note": "audit_head = hash dell'ultima riga di ../audit.jsonl prima del sigillo",
                       "operator": self.s.operator_name, "algorithms": list(self.algos),
                       "session": self.session_id, "audit_head": self.custody.prev if self.custody else "",
                       "place": self.s.place, "attendees": self.s.attendees, "start_url": self.s.start_url,
                       "files": files},
                      f, indent=1, ensure_ascii=False)
        digest = file_hashes(path)["sha256"]
        with open(path + ".sha256", "w", encoding="utf-8") as f:
            f.write(f"{digest}  manifest.json\n")
        self.record("sigillo", tr("sessione sigillata: manifest di {n_files} file, sha256 {x}…", n_files=len(files), x=digest[:16]),
                    manifest=f"{self.session_id}/manifest.json", manifest_sha256=digest, files=len(files))
        self._sign_manifest(path)
        self._timestamp_manifest(path)

    def _sign_manifest(self, path: str) -> None:
        """Firma CMS staccata del manifest (manifest.json.p7s), verificata e annotata nel registro."""
        if not self.s.sign_enabled:
            return
        rel = f"{self.session_id}/manifest.json{pki.P7S_SUFFIX}"
        if not self.signer and self.sign_skipped:
            self.record("firma_manifest", tr("manifest NON firmato per scelta dell'operatore (acquisizione senza "
                        "firma decisa all'avvio della sessione)"), skipped=True,
                        reason=tr("scelta dell'operatore all'avvio della sessione"))
            self.log(tr("manifest non firmato: scelta dell'operatore"), "warn")
            return
        if not self.signer:
            self.record("firma_manifest", tr("manifest NON firmato: certificato non aperto"), error=tr("certificato non aperto"))
            self.log(tr("manifest non firmato: certificato non aperto"), "err")
            return
        try:
            r = self.signer.sign(path)
        except Exception as e:  # noqa: BLE001 - la sessione si chiude comunque, il registro dice perche'
            self.record("firma_manifest", tr("firma del manifest non riuscita: {e}", e=e), error=str(e))
            self.log(tr("firma del manifest non riuscita: {e}", e=e), "err")
            return
        finally:
            self.signer = None                 # la chiave privata non resta in memoria oltre la firma
        sig = r.get("signer") or {}
        self.record("firma_manifest", tr("manifest firmato da {subject_cn} (CMS staccata, {signature_algorithm}), firma verificata  "
                                         "{rel}  sha256 {x}…", subject_cn=sig.get('subject_cn', ''), signature_algorithm=r.get('signature_algorithm', ''), rel=rel, x=r['p7s_sha256'][:16]),
                    file=rel, signature_sha256=r["p7s_sha256"], signature_format="CMS/PKCS#7 SignedData staccata (DER)",
                    signature_algorithm=r.get("signature_algorithm", ""), signing_time_utc=r.get("signing_time_utc", ""),
                    signer=sig, chain=r.get("chain", []), verified=True)

    def _timestamp_manifest(self, path: str) -> None:
        """Marca temporale RFC 3161 del manifest (manifest.json.tsr), verificata e annotata nel registro."""
        if not self.s.tsa_enabled:
            return
        urls = pki.tsa_list(self.s.tsa_url, self.s.tsa_fallback)
        rel = f"{self.session_id}/manifest.json{pki.TSR_SUFFIX}"
        self.log(tr("chiedo la marca temporale a {x}…", x=urls[0] if urls else '(nessuna TSA)'))
        try:
            r, attempts = pki.timestamp_any(path, urls, log=lambda t: self.log(tr("marca temporale: {t}", t=t), "warn"))
        except Exception as e:  # noqa: BLE001
            self.record("marca_temporale", tr("marca temporale non ottenuta: {e}. Si può chiedere più tardi dalla scheda Casi (o in "
                                              "automatico alla chiusura del caso)", e=e), tsa_url=" ".join(urls), error=str(e),
                        attempts=getattr(e, "attempts", []))
            self.log(tr("marca temporale non ottenuta: {e}", e=e), "err")
            return
        descr, fields = pki.timestamp_audit(r, rel, attempts)
        self.record("marca_temporale", descr, **fields)
