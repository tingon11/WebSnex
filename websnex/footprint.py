# WebSnex — impronta dello strumento sulla pagina.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Registro di cio' che WebSnex stesso fa nel browser durante l'acquisizione: tool-actions.jsonl.

Davanti a un giudice la prima domanda e' spesso: quello che si vede nella prova c'era gia' sul sito, o
l'ha prodotto lo strumento? Per rispondere caso per caso, ogni comando che WebSnex manda al browser
(WebDriver BiDi) viene annotato qui con l'ora in millisecondi, la scheda, l'azione che l'ha chiesto e,
per gli script eseguiti nella pagina, l'impronta SHA-256 del codice. Ogni azione ha un effetto dichiarato:

    read          legge la pagina (DOM, indirizzo, titolo) senza cambiarla
    render        il browser rende un'immagine della pagina: nessuno script nella pagina
    modify        cambia temporaneamente la pagina (scorrimento, stili, lettore video) e la ripristina
    navigation    apre o ricarica un indirizzo
    websnex_tab   scheda di servizio di WebSnex, separata dalle pagine visitate
    browser       configurazione del browser, nessun effetto sulla pagina

Alla chiusura il file riceve la sua impronta, entra nel manifest della sessione (firmato e marcato) e le
finestre di tempo delle azioni servono a marcare nel HAR le richieste fatte mentre un'azione era in corso.
Il recupero dei contenuti delle risposte per il HAR (network.getData/disownData) non tocca la pagina: e'
contato, non annotato riga per riga.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import threading
import time

from .custody import now

FILE = "tool-actions.jsonl"

# nome dell'azione -> effetto sulla pagina
ACTIONS = {
    "session_setup": "browser",
    "find_active_tab": "read",
    "read_page_info": "read",
    "navigate": "navigation",
    "public_ip_check": "websnex_tab",
    "screenshot_viewport": "render",
    "screenshot_document": "render",
    "screenshot_full_scroll": "modify",
    "save_page_source": "read",
    "video_capture": "modify",
    "close_browser": "browser",
}
EFFECTS = ("read", "render", "modify", "navigation", "websnex_tab", "browser")
COUNTED_ONLY = ("network.getData", "network.disownData")     # contenuti per il HAR: lato browser, molto frequenti
# azioni le cui finestre di tempo marcano le richieste nel HAR (le altre non provocano traffico della pagina)
TAGGING_EFFECTS = ("modify", "navigation", "websnex_tab")


def _infer(method: str) -> str:
    """Azione di un comando mandato fuori da un'azione dichiarata."""
    if method.startswith(("session.", "network.addDataCollector", "browser.")):
        return "close_browser" if method == "browser.close" else "session_setup"
    return "unlabelled"


def script_sha256(expr: str) -> str:
    return hashlib.sha256(expr.encode("utf-8")).hexdigest()


class ToolLog:
    """tool-actions.jsonl della sessione. Thread-safe: le azioni si annidano per thread."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._f = open(path, "a", encoding="utf-8")
        self._lock = threading.Lock()
        self._local = threading.local()
        self._ids = 0
        self.intervals: list[dict] = []          # azioni concluse: id, action, effect, context, t0, t1
        self.navigations: dict[str, dict] = {}    # id navigazione BiDi -> azione che l'ha chiesta
        self.counts: dict[str, int] = {}          # azioni per nome
        self.commands = 0
        self.counted_only: dict[str, int] = {}
        self.scripts: dict[str, str] = {}         # sha256 -> azione (script eseguiti nella pagina)

    # -------------------------------------------------------------- scrittura
    def _write(self, row: dict) -> None:
        line = json.dumps(row, ensure_ascii=False, default=str) + "\n"
        with self._lock:
            if not self._f.closed:
                self._f.write(line)
                self._f.flush()

    def _stack(self) -> list:
        if not hasattr(self._local, "stack"):
            self._local.stack = []
        return self._local.stack

    @property
    def closed(self) -> bool:
        return self._f.closed

    # -------------------------------------------------------------- azioni
    @contextlib.contextmanager
    def action(self, name: str, context: str = "", **details):
        """Un'azione di WebSnex: riga di inizio, comandi annidati, riga di fine con l'esito.
        Il dizionario restituito accoglie i risultati da annotare alla fine (es. elementi modificati)."""
        with self._lock:
            self._ids += 1
            aid = self._ids
            self.counts[name] = self.counts.get(name, 0) + 1
        effect = ACTIONS.get(name, "read")
        t0 = time.time() * 1000
        utc, _ = now()
        self._write({"type": "action_start", "id": aid, "utc": utc, "ms": round(t0, 1), "action": name,
                     "effect": effect, "context": context, **details})
        result: dict = {}
        stack = self._stack()
        stack.append((aid, name))
        error = ""
        try:
            yield result
        except BaseException as e:
            error = str(e)[:500]
            raise
        finally:
            stack.pop()
            t1 = time.time() * 1000
            utc, _ = now()
            self._write({"type": "action_end", "id": aid, "utc": utc, "ms": round(t1, 1), "action": name,
                         "effect": effect, "context": context, "duration_ms": round(t1 - t0, 1),
                         "ok": not error, **({"error": error} if error else {}), **result})
            with self._lock:
                self.intervals.append({"id": aid, "action": name, "effect": effect, "context": context,
                                       "t0": t0, "t1": t1})

    def command(self, method: str, params: dict, t0: float, t1: float, result: dict | None, error: str) -> None:
        """Un comando WebDriver BiDi mandato al browser (chiamato dal wrapper di BiDi.call)."""
        if method in COUNTED_ONLY:
            with self._lock:
                self.counted_only[method] = self.counted_only.get(method, 0) + 1
            return
        stack = self._stack()
        aid, name = stack[-1] if stack else (None, _infer(method))
        params = params or {}
        target = params.get("target") or {}
        row = {"type": "command", "action_id": aid, "action": name, "ms": round(t0, 1),
               "duration_ms": round(t1 - t0, 1), "method": method,
               "context": params.get("context") or target.get("context") or ""}
        if target.get("sandbox"):
            row["sandbox"] = target["sandbox"]
        expr = params.get("expression") or params.get("functionDeclaration")
        first_time = False
        if expr:
            digest = script_sha256(expr)
            row["script_sha256"] = digest
            row["script"] = " ".join(expr.split())[:160]
            if params.get("arguments"):
                row["arguments"] = [a.get("value") for a in params["arguments"]]
            with self._lock:
                first_time = digest not in self.scripts
                self.scripts.setdefault(digest, name)
            if first_time:                       # il codice completo, una volta per impronta
                self._write({"type": "script", "script_sha256": digest, "action": name, "source": expr})
        if params.get("userActivation"):
            row["user_activation"] = True
        for k in ("url", "origin", "events", "dataTypes"):
            if k in params:
                row[k] = params[k]
        if "type" in params:
            row["param_type"] = params["type"]
        if error:
            row["error"] = error[:300]
        nav = (result or {}).get("navigation") if method in ("browsingContext.navigate", "browsingContext.reload") \
            else None
        if nav:
            row["navigation"] = nav
            with self._lock:
                self.navigations[nav] = {"id": aid, "action": name}
        with self._lock:
            self.commands += 1
        self._write(row)

    def wrap(self, call):
        """Avvolge BiDi.call: ogni comando passa da command()."""
        def logged(method: str, params: dict | None = None, timeout: float = 60.0) -> dict:
            t0 = time.time() * 1000
            try:
                res = call(method, params, timeout)
            except Exception as e:
                self.command(method, params or {}, t0, time.time() * 1000, None, str(e))
                raise
            self.command(method, params or {}, t0, time.time() * 1000, res, "")
            return res
        return logged

    def external(self, kind: str, target: str, **details) -> None:
        """Richiesta di rete fatta da WebSnex fuori dal browser (NTP, DNS, whois, traceroute, controllo di Tor,
        download del file video originale): non passa dal registro HTTP del browser, quindi non e' nel HAR."""
        with self._lock:
            self.counted_only["outside_browser:" + kind] = self.counted_only.get("outside_browser:" + kind, 0) + 1
        self._write({"type": "network_outside_browser", "utc": now()[0], "ms": round(time.time() * 1000, 1),
                     "kind": kind, "target": target, **details})

    # -------------------------------------------------------------- chiusura
    def summary(self) -> dict:
        by_effect: dict[str, int] = {}
        for name, n in self.counts.items():
            eff = ACTIONS.get(name, "read")
            by_effect[eff] = by_effect.get(eff, 0) + n
        return {"actions": dict(sorted(self.counts.items())), "actions_by_effect": by_effect,
                "commands": self.commands, "counted_only": dict(self.counted_only),
                "page_scripts": sum(1 for n in self.scripts.values() if ACTIONS.get(n) != "websnex_tab"), "navigations_by_websnex": len(self.navigations)}

    def close(self) -> dict:
        s = self.summary()
        self._write({"type": "summary", "utc": now()[0], **s})
        with self._lock:
            self._f.close()
        return s

    def tagging_intervals(self) -> list[dict]:
        return [i for i in self.intervals if i["effect"] in TAGGING_EFFECTS]


def exists(session_dir: str) -> bool:
    return os.path.isfile(os.path.join(session_dir, FILE))
