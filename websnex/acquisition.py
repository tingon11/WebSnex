# WebSnex — sessione di acquisizione.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Una sessione di acquisizione forense: fascicolo, browser isolato, prove, registro di audit.

Struttura (una cartella per caso, dentro una cartella per sessione):

    <caso>/
        case.json               dati del caso, dell'operatore e dell'ambiente (ultima sessione)
        audit.jsonl             registro di audit del caso: ogni operazione, a catena di hash
        <AAAAMMGG-HHMMSS>/      una sessione di acquisizione
            screenshots/        PNG (area visibile o pagina intera)
            html/               sorgente DOM delle pagine
            network/            registro HTTP (WebDriver BiDi) e rilievi di rete
            manifest.json       alla chiusura: hash di ogni file della sessione
            manifest.json.sha256

Tutti i metodi pubblici sono bloccanti: l'interfaccia li chiama da un thread.
"""
from __future__ import annotations

import getpass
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

from . import __version__, capture, firefox, netcheck, ntp, relay, tools
from .bidi import BiDi, BiDiError
from .custody import Custody, file_hashes, now
from .paths import DEFAULT_CASES_DIR, WORK_DIR
from .settings import CASE_FIELDS, Settings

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
        self._service: set[str] = set()        # schede di servizio (rilievo dell'IP): non sono pagine visitate
        self.downloads_dir = ""

    # ------------------------------------------------------------------ helpers
    def log(self, text: str, kind: str = "") -> None:
        self.emit("log", (time.strftime("%H:%M:%S") + "  " + text, kind))

    def record(self, event: str, text: str, **details) -> dict:
        entry = self.custody.add(event, descr=text, **details) if self.custody else {}
        self.log(text)
        return entry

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
            raise RuntimeError("Firefox non trovato: installa Firefox ESR o indica il percorso nella scheda Browser.")
        base = os.path.normpath(s.output_dir or DEFAULT_CASES_DIR)
        self.session_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.case_root = os.path.join(base, _safe(s.case_number))
        self.case_dir = os.path.join(self.case_root, self.session_id)
        for sub in ("screenshots", "html", "network", "downloads"):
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
        with open(os.path.join(self.case_root, "case.json"), "w", encoding="utf-8") as f:
            json.dump({"updated_utc": utc, "updated_local": local, "case": case, "environment": env,
                       "last_session": self.session_id, "settings": s.as_dict()}, f, indent=1, ensure_ascii=False)
        self.record("sessione_aperta", f"sessione {self.session_id} aperta nel caso {s.case_number}"
                    + (" (registro di audit ripreso)" if resumed else " (nuovo registro di audit)"),
                    session_uuid=str(uuid.uuid4()), folder=self.session_id, case=case, environment=env,
                    settings={k: v for k, v in s.as_dict().items() if k not in CASE_FIELDS})
        if not self.ff.is_esr:
            self.log(f"attenzione: {self.ff.label()}, non ESR. Per acquisizioni ripetibili è consigliato Firefox ESR.",
                     "warn")

        if s.ntp_check and s.ntp_server:
            try:
                r = ntp.query(s.ntp_server)
                self.record("ora_ntp", f"ora verificata con {r['server']}: scarto {r['offset']:+.3f} s",
                            server=r["server"], offset_s=round(r["offset"], 4), delay_s=round(r["delay"], 4))
            except OSError as e:
                self.record("ora_ntp", f"verifica NTP non riuscita ({s.ntp_server}): {e}", server=s.ntp_server,
                            error=str(e))
        if s.vpn_note:
            self.record("rete", f"VPN dichiarata dall'operatore: {s.vpn_note}", vpn=s.vpn_note)

        # profilo isolato: temporaneo (fuori dal fascicolo, cancellato alla fine) o conservato nel fascicolo
        if s.profile_mode.startswith("conserva"):
            self.profile_dir = os.path.join(self.case_dir, "profile")
        else:
            self.profile_dir = os.path.join(WORK_DIR, "profile-" + self.session_id)   # dentro il programma: portable
        self.downloads_dir = os.path.join(self.case_dir, "downloads")
        prefs = firefox.write_profile(self.profile_dir, s, self.downloads_dir if s.hash_downloads else "")
        relay_port = 0
        if s.pcap:
            # copia dei pacchetti del solo browser: relay locale con porte riservate + cattura filtrata su quelle porte
            net_dir = os.path.join(self.case_dir, "network")
            try:
                ok, why = capture.available()
                if not ok:
                    raise RuntimeError(why)
                facts = relay.network_facts()
                self.relay = relay.Relay(os.path.join(net_dir, "relay-log.jsonl"), facts["dns"],
                                         firefox.upstream(s))
                self.cap = capture.Capture(net_dir, facts["device"], self.relay.capture_filter, facts["interface"])
                relay_port = self.relay.port
                self.record("cattura_avviata",
                            f"copia dei pacchetti del solo browser avviata: scheda {facts['interface'] or '?'}, "
                            f"porte riservate {relay.PORT_FIRST}-{relay.PORT_LAST}",
                            method="relay locale con porte riservate + filtro di cattura", relay_port=relay_port,
                            local_ip=facts["local_ip"], dns_servers=facts["dns"],
                            upstream=" ".join(map(str, firefox.upstream(s))) if firefox.upstream(s) else "",
                            **self.cap.info)
                if s.tls_keys:
                    self.tls_keys = os.path.join(net_dir, "tls-keys.log")
            except Exception as e:  # noqa: BLE001 - senza cattura la sessione prosegue, ma il registro lo dice
                if self.relay:
                    self.relay.close()
                    self.relay = None
                self.cap = None
                self.record("cattura_non_avviata", f"copia dei pacchetti NON avviata: {e}", error=str(e))
                self.log("la sessione prosegue senza copia dei pacchetti", "warn")
        if relay_port:
            prefs = firefox.write_profile(self.profile_dir, s, self.downloads_dir if s.hash_downloads else "",
                                          relay_port=relay_port)
        port = firefox.free_port()
        self.proc = firefox.launch(self.ff, self.profile_dir, port, s, tls_keys=self.tls_keys)
        self.record("browser_avviato", f"{self.ff.label()} avviato (pid {self.proc.pid}), profilo isolato",
                    pid=self.proc.pid, profile=self.profile_dir, bidi_port=port,
                    proxy=s.proxy_mode, prefs=prefs)

        if s.network_log:
            self._net = open(os.path.join(self.case_dir, "network", "http-log.jsonl"), "a", encoding="utf-8")
        self.bidi = BiDi(port, self._on_event, self._on_closed)
        try:
            self.bidi.connect()
            sess = self.bidi.call("session.new", {"capabilities": {"alwaysMatch": {"acceptInsecureCerts": False}}})
            caps = sess.get("capabilities", {})
            self.record("bidi", f"WebDriver BiDi collegato ({caps.get('browserName', '')} "
                                f"{caps.get('browserVersion', '')})", capabilities=caps)
            self.bidi.call("session.subscribe", {"events": (NET_EVENTS if s.network_log else []) + PAGE_EVENTS})
            try:                               # la fine dei download e' un evento recente: se manca, si rimedia alla chiusura
                self.bidi.call("session.subscribe", {"events": ["browsingContext.downloadEnd"]})
            except BiDiError:
                pass
            for _ in range(40):                # la prima scheda puo' arrivare un attimo dopo la sessione
                tree = self.bidi.call("browsingContext.getTree", {"maxDepth": 0})
                self._top = [c["context"] for c in tree.get("contexts", []) if c.get("context")]
                if self._top:
                    break
                time.sleep(0.25)
        except BiDiError:
            self._kill()
            raise
        self.running = True
        self.emit("state", "running")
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
        if not direct and (self.s.pre_dns or self.s.pre_trace):
            # DNS e traceroute partirebbero dal PC, fuori dal proxy: rivelerebbero l'IP reale al sito e al suo DNS
            self.record("rilievo_rete", f"DNS e traceroute di {host} saltati: con {self.s.proxy_mode} attivo "
                                        "uscirebbero dal PC senza passare dal proxy", skipped=True, host=host)
        if self.s.pre_dns and direct:
            jobs.append(("dns", "risoluzione DNS", lambda: netcheck.dns(host)[1]))
        if self.s.pre_whois:
            jobs.append(("whois", "whois del dominio", lambda: netcheck.whois(host)))
        if self.s.pre_trace and direct:
            jobs.append(("traceroute", "traceroute", lambda: netcheck.traceroute(host)))
        for key, label, fn in jobs:
            if self.stopping:
                return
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
                self.log(f"{label} non riuscito: {e}", "err")

    def _public_ip(self) -> None:
        """IP pubblico di uscita visto dal browser stesso (stesso proxy/VPN), in una scheda di servizio."""
        ctx = None
        try:
            ctx = self.bidi.call("browsingContext.create", {"type": "tab", "background": True})["context"]
            self._service.add(ctx)
            self.bidi.call("browsingContext.navigate", {"context": ctx, "url": self.s.ip_check_url, "wait": "complete"},
                           timeout=25)
            r = self.bidi.call("script.evaluate", {"expression": "document.body ? document.body.innerText : ''",
                                                   "target": {"context": ctx}, "awaitPromise": False})
            text = str(r.get("result", {}).get("value", "")).strip()[:300]
            self.record("ip_pubblico", f"IP pubblico di uscita: {text}", source=self.s.ip_check_url, response=text)
        except BiDiError as e:
            self.record("ip_pubblico", f"IP pubblico non rilevato: {e}", source=self.s.ip_check_url, error=str(e))
        finally:
            if ctx:
                try:
                    self.bidi.call("browsingContext.close", {"context": ctx})
                except BiDiError:
                    pass

    # ------------------------------------------------------------------ eventi BiDi
    def _on_event(self, method: str, params: dict) -> None:
        if method.startswith("network."):
            utc, _ = now()
            with self._net_lock:
                if self._net and not self._net.closed:
                    self._net.write(json.dumps({"utc": utc, "event": method, "params": params},
                                               ensure_ascii=False) + "\n")
            if method == "network.beforeRequestSent" and not params.get("redirectCount"):
                self.requests += 1
                if self.requests % 10 == 0:
                    self._stats()
            elif method == "network.fetchError":
                req = params.get("request", {})
                self.log(f"errore di rete: {req.get('url', '')[:120]}  {params.get('errorText', '')}", "warn")
            return
        if method == "browsingContext.contextCreated" and not params.get("parent"):
            if params.get("context") and params["context"] not in self._top:
                self._top.append(params["context"])
        elif method == "browsingContext.contextDestroyed":
            if params.get("context") in self._top:
                self._top.remove(params["context"])
        elif method == "browsingContext.load":
            if params.get("context") in self._top and params.get("context") not in self._service \
                    and params.get("url") not in ("about:blank", ""):
                self.record("pagina_caricata", f"pagina caricata: {params.get('url')}", url=params.get("url"),
                            context=params.get("context"))
                self._stats()
                if (self.s.shot_on_load and self.s.shot_visible) or self.s.html_on_load:
                    threading.Thread(target=self._on_load, args=(params.get("context"),), daemon=True).start()
        elif method == "browsingContext.downloadWillBegin":
            self.record("download_avviato", f"download avviato: {params.get('url')}", url=params.get("url"),
                        filename=params.get("suggestedFilename"))
        elif method == "browsingContext.downloadEnd":
            path = params.get("filepath") or ""
            if params.get("status") == "complete" and path:
                threading.Thread(target=self._download_done, args=(path, params.get("url", "")), daemon=True).start()
            else:
                self.record("download_annullato", f"download non completato: {params.get('url')}",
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
                self.log(f"acquisizione automatica della pagina non riuscita: {e}", "err")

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
            self._hash_and_record("download", path, "file scaricato", url=url)
        except ValueError:                     # salvato fuori dalla sessione: impronta si', percorso assoluto
            hashes = file_hashes(path, self.algos)
            self.record("download", f"file scaricato fuori dalla sessione: {path}  sha256 {hashes['sha256'][:16]}…",
                        external_path=path, size=os.path.getsize(path), hashes=hashes, url=url)

    def _on_closed(self) -> None:
        if self.running and not self.stopping:
            threading.Thread(target=self.stop, args=("browser chiuso dall'operatore",), daemon=True).start()

    # ------------------------------------------------------------------ azioni
    def active_context(self) -> str:
        """La scheda in primo piano (la prima con documento visibile e fuoco)."""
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
        raise BiDiError("nessuna scheda aperta")

    def _page_info(self, ctx: str) -> tuple[str, str]:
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
        self.record("navigazione", f"apertura richiesta: {url}", url=url)
        self.bidi.call("browsingContext.navigate", {"context": ctx, "url": url, "wait": "none"})

    def screenshot(self, full: bool, context: str | None = None) -> str:
        import base64

        ctx = context or self.active_context()
        url, title = self._page_info(ctx)
        r = self.bidi.call("browsingContext.captureScreenshot",
                           {"context": ctx, "origin": "document" if full else "viewport"}, timeout=120)
        path = os.path.join(self.case_dir, "screenshots", self._next_name("pagina.png" if full else "visibile.png"))
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        self._hash_and_record("screenshot", path, "screenshot " + ("pagina intera" if full else "area visibile"),
                              kind="full_page" if full else "viewport", url=url, title=title)
        return path

    def save_html(self, context: str | None = None, auto: bool = False) -> str:
        ctx = context or self.active_context()
        url, title = self._page_info(ctx)
        r = self.bidi.call("script.evaluate", {
            "expression": "(document.doctype ? new XMLSerializer().serializeToString(document.doctype) + '\\n' : '')"
                          " + document.documentElement.outerHTML",
            "target": {"context": ctx}, "awaitPromise": False}, timeout=60)
        path = os.path.join(self.case_dir, "html", self._next_name("dom.html"))
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(str(r.get("result", {}).get("value", "")))
        self._hash_and_record("html", path, "sorgente della pagina" + (" (automatico)" if auto else ""), url=url,
                              title=title, auto=auto)
        return path

    def note(self, text: str) -> None:
        ctx = None
        try:
            ctx = self.active_context()
        except BiDiError:
            pass
        url, _ = self._page_info(ctx) if ctx else ("", "")
        self.record("nota", f"nota: {text}", note=text, url=url)

    # ------------------------------------------------------------------ chiusura
    def _kill(self) -> None:
        if self.bidi:
            self.bidi.close()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def stop(self, reason: str = "terminata dall'operatore") -> None:
        if self.stopping or not self.custody:
            return
        self.stopping = True
        self.emit("state", "stopping")
        if self.bidi and not self.bidi.closed:
            try:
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
                info = {k: v for k, v in self.cap.info.items() if k != "device"}
                if path:
                    self._hash_and_record("cattura_pacchetti", path, f"copia dei pacchetti chiusa: "
                                          f"{info.get('packets', '?')} pacchetti del browser, "
                                          f"{info.get('foreign_packets_discarded', 0)} estranei scartati", **info)
                else:
                    self.record("cattura_pacchetti", "copia dei pacchetti: nessun file prodotto", **info)
            except Exception as e:  # noqa: BLE001
                self.record("cattura_pacchetti", f"chiusura della copia dei pacchetti non riuscita: {e}", error=str(e))
        if self.relay:
            log = os.path.join(self.case_dir, "network", "relay-log.jsonl")
            if os.path.isfile(log):
                r = self.relay
                self._hash_and_record("registro_connessioni", log,
                                      f"registro delle connessioni del browser chiuso ({r.connections} connessioni)",
                                      connections=r.connections, failed=r.errors, dns_outside_capture=r.dns_fallbacks)
        if self.tls_keys and os.path.isfile(self.tls_keys):
            self._hash_and_record("chiavi_tls", self.tls_keys, "chiavi TLS della sessione")
        if self.downloads_dir and os.path.isdir(self.downloads_dir):      # download sfuggiti all'evento di fine
            for root, _dirs, names in os.walk(self.downloads_dir):
                for n in sorted(names):
                    if not n.endswith(".part"):
                        self._download_done(os.path.join(root, n))
        net = os.path.join(self.case_dir, "network", "http-log.jsonl")
        if os.path.isfile(net):
            self._hash_and_record("registro_rete", net, f"registro di rete chiuso ({self.requests} richieste)",
                                  requests=self.requests)
        if self.profile_dir and not self.profile_dir.startswith(self.case_dir):
            for _ in range(20):                 # i processi di Firefox lasciano i file qualche istante dopo l'uscita
                shutil.rmtree(self.profile_dir, ignore_errors=True)
                if not os.path.exists(self.profile_dir):
                    break
                time.sleep(0.5)
            gone = not os.path.exists(self.profile_dir)
            self.record("profilo", "profilo temporaneo del browser eliminato" if gone else
                        f"profilo temporaneo NON eliminato (file ancora in uso): {self.profile_dir}",
                        profile=self.profile_dir, deleted=gone)
        duration = round(time.time() - self.started_at, 1)
        self.record("sessione_chiusa", f"sessione chiusa: {reason} (durata {duration:.0f} s)", reason=reason,
                    duration_s=duration, evidence=self.evidence, requests=self.requests)
        if self.s.write_manifest:
            try:
                self._manifest()
            except OSError as e:
                self.log(f"manifest non scritto: {e}", "err")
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
                       "files": files},
                      f, indent=1, ensure_ascii=False)
        digest = file_hashes(path)["sha256"]
        with open(path + ".sha256", "w", encoding="utf-8") as f:
            f.write(f"{digest}  manifest.json\n")
        self.record("sigillo", f"sessione sigillata: manifest di {len(files)} file, sha256 {digest[:16]}…",
                    manifest=f"{self.session_id}/manifest.json", manifest_sha256=digest, files=len(files))
