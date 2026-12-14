# WebSnex — archivio HAR 1.2.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Archivio HAR 1.2 della sessione, costruito alla chiusura da quello che WebSnex ha gia' registrato.

Fonti (tutte nella cartella network/ della sessione, ognuna con la sua impronta nel registro di audit):
    http-log.jsonl      eventi di rete di WebDriver BiDi (richieste, risposte, errori, orari, intestazioni)
    http-bodies.jsonl   contenuti delle risposte (e dei corpi delle richieste) raccolti dal browser durante
                        la sessione con network.addDataCollector, se la versione di Firefox lo consente

Ogni voce dice chi ha originato la richiesta (_websnex.origin): "page" la pagina visitata, "websnex" una scheda di
servizio di WebSnex (controllo dell'IP pubblico), "browser" Firefox stesso senza scheda. Con "initiated_by" la
navigazione chiesta tramite WebSnex (indirizzo dell'operatore, ricaricamento per il video) e con
"during_tool_action" le richieste partite mentre un'azione di WebSnex modificava la pagina (per esempio le immagini
caricate dallo scorrimento della pagina intera); azioni e orari sono in tool-actions.jsonl.

Il HAR e' quindi una vista derivata, ricostruibile in ogni momento dalle due fonti sigillate: non aggiunge
nulla che non sia gia' nel registro. Campi propri di WebSnex con il prefisso "_" come previsto dalla specifica.
Il file si apre negli strumenti per sviluppatori di Firefox e Chrome, in Fiddler, Charles, HAR Analyzer...
"""
from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlsplit

from .i18n import tr

TEXT_TYPES = ("text/", "application/json", "application/javascript", "application/x-javascript",
              "application/ecmascript", "application/xml", "application/xhtml+xml", "application/rss+xml",
              "application/atom+xml", "application/ld+json", "application/manifest+json", "image/svg+xml",
              "application/x-www-form-urlencoded", "+json", "+xml")
PROTOCOLS = {"http/0.9": "HTTP/0.9", "http/1.0": "HTTP/1.0", "http/1.1": "HTTP/1.1", "h2": "HTTP/2",
             "http/2": "HTTP/2", "http/2.0": "HTTP/2", "h3": "HTTP/3", "http/3": "HTTP/3"}


def _iso(ms) -> str:
    """Millisecondi dall'epoca -> ISO 8601 con fuso locale (come vuole HAR)."""
    try:
        return datetime.fromtimestamp(float(ms) / 1000, tz=timezone.utc).astimezone().isoformat(
            timespec="milliseconds")
    except (TypeError, ValueError, OSError, OverflowError):
        return ""


def _bytes_text(v) -> str:
    """BytesValue di BiDi ({type: string|base64, value}) -> testo."""
    if isinstance(v, dict):
        if v.get("type") == "base64":
            try:
                return base64.b64decode(v.get("value") or "").decode("latin-1")
            except (ValueError, TypeError):
                return ""
        return str(v.get("value", ""))
    return "" if v is None else str(v)


def _headers(items) -> list[dict]:
    return [{"name": str(h.get("name", "")), "value": _bytes_text(h.get("value"))} for h in items or []]


def _num(v, default=-1):
    return v if isinstance(v, (int, float)) and v >= 0 else default


def _is_text(mime: str) -> bool:
    m = (mime or "").lower().split(";")[0].strip()
    return any(m.startswith(t) if t.endswith("/") else (m.endswith(t) if t.startswith("+") else m == t)
               for t in TEXT_TYPES)


def _timings(t: dict, started_ms, ended_ms) -> tuple[float, dict]:
    t = t or {}

    def span(a, b):
        x, y = t.get(a) or 0, t.get(b) or 0
        return round(y - x, 3) if x > 0 and y > 0 and y >= x else -1

    first = next((t.get(k) for k in ("dnsStart", "connectStart", "requestStart") if (t.get(k) or 0) > 0), 0)
    out = {"blocked": round(first - t["fetchStart"], 3) if first and (t.get("fetchStart") or 0) > 0
           and first >= t["fetchStart"] else -1,
           "dns": span("dnsStart", "dnsEnd"), "connect": span("connectStart", "connectEnd"), "send": 0,
           "wait": span("requestStart", "responseStart"), "receive": span("responseStart", "responseEnd"),
           "ssl": span("tlsStart", "connectEnd")}
    total = sum(v for k, v in out.items() if k != "ssl" and v > 0)
    if total <= 0 and started_ms and ended_ms and ended_ms >= started_ms:
        total = round(ended_ms - started_ms, 3)
        out["wait"] = total
    return round(total, 3), out


def _cookies_req(items) -> list[dict]:
    return [{"name": str(c.get("name", "")), "value": _bytes_text(c.get("value"))} for c in items or []]


def _cookies_resp(headers: list[dict]) -> list[dict]:
    out = []
    for h in headers:
        if h["name"].lower() != "set-cookie":
            continue
        for line in h["value"].split("\n"):
            parts = [p.strip() for p in line.split(";")]
            if not parts or "=" not in parts[0]:
                continue
            name, value = parts[0].split("=", 1)
            c = {"name": name, "value": value}
            for attr in parts[1:]:
                k, _, v = attr.partition("=")
                k = k.strip().lower()
                if k == "path":
                    c["path"] = v
                elif k == "domain":
                    c["domain"] = v
                elif k == "expires":
                    c["expires"] = v
                elif k == "httponly":
                    c["httpOnly"] = True
                elif k == "secure":
                    c["secure"] = True
            out.append(c)
    return out


def _bodies_index(path: str) -> dict:
    """(id richiesta, tipo) -> posizione della riga in http-bodies.jsonl (l'ultima vince)."""
    idx = {}
    if not path or not os.path.isfile(path):
        return idx
    with open(path, "rb") as f:
        pos = f.tell()
        for line in iter(f.readline, b""):
            try:
                head = json.loads(line)
                idx[(head.get("request"), head.get("dataType"), head.get("redirectCount", 0))] = pos
            except ValueError:
                pass
            pos = f.tell()
    return idx


def _body(f, idx: dict, rid, kind: str, rc: int):
    pos = idx.get((rid, kind, rc))
    if pos is None:
        pos = next((p for (r, k, _c), p in idx.items() if r == rid and k == kind), None)
    if pos is None or f is None:
        return None
    f.seek(pos)
    try:
        return json.loads(f.readline()).get("bytes")
    except ValueError:
        return None


def build(http_log: str, bodies: str, out_path: str, meta: dict) -> dict:
    """Scrive out_path (HAR 1.2). meta: websnex_version, firefox_version, case_number, session,
    top_contexts, service_contexts (insiemi), loads ({navigazione: ms}), tool_intervals (azioni di WebSnex che
    possono provocare traffico: id, action, effect, t0, t1 in ms), tool_navigations ({navigazione: azione}).
    Ritorna i conteggi per il registro di audit."""
    reqs: dict[tuple, dict] = {}
    order: list[tuple] = []
    with open(http_log, encoding="utf-8") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            p = ev.get("params") or {}
            req = p.get("request") or {}
            rid = req.get("request")
            if not rid:
                continue
            key = (rid, int(p.get("redirectCount") or 0))
            slot = reqs.get(key)
            if slot is None:
                slot = reqs[key] = {"start": None, "end": None, "error": None, "utc": ev.get("utc")}
                order.append(key)
            method = ev.get("event")
            if method == "network.beforeRequestSent":
                slot["start"] = p
            elif method == "network.responseCompleted":
                slot["end"] = p
            elif method == "network.fetchError":
                slot["error"] = p
                slot.setdefault("end_ts", p.get("timestamp"))

    tops = set(meta.get("top_contexts") or ())
    loads = meta.get("loads") or {}
    skip = set(meta.get("service_contexts") or ())
    pages, page_of_nav = [], {}
    for key in order:
        p = reqs[key]["start"]
        if not p or key[1] or not p.get("navigation"):
            continue
        if (tops and p.get("context") not in tops) or p.get("context") in skip:
            continue
        pid = f"page_{len(pages) + 1}"
        ts = p.get("timestamp")
        load = loads.get(p.get("navigation"))
        pages.append({"startedDateTime": _iso(ts), "id": pid, "title": (p.get("request") or {}).get("url", ""),
                      "pageTimings": {"onContentLoad": -1,
                                      "onLoad": round(load - ts, 3) if load and ts and load >= ts else -1},
                      "_ts": ts or 0, "_context": p.get("context")})
        page_of_nav[p.get("navigation")] = pid

    def pageref(p: dict) -> str:
        if p.get("navigation") in page_of_nav:
            return page_of_nav[p["navigation"]]
        ts, ctx, best, any_best = p.get("timestamp") or 0, p.get("context"), "", ""
        for pg in pages:
            if pg["_ts"] <= ts:
                any_best = pg["id"]
                if pg["_context"] == ctx:
                    best = pg["id"]
        return best or any_best

    stats = {"entries": 0, "pages": len(pages), "responses": 0, "errors": 0, "incomplete": 0,
             "bodies": 0, "request_bodies": 0, "origin_page": 0, "origin_websnex": 0, "origin_browser": 0,
             "initiated_by_websnex": 0, "during_tool_action": 0}
    intervals = sorted(meta.get("tool_intervals") or [], key=lambda i: i["t0"])
    tool_navs = meta.get("tool_navigations") or {}

    def origin_of(p: dict, ts) -> dict:
        ctx = p.get("context")
        out = {"origin": "websnex" if ctx in skip else ("page" if ctx else "browser")}
        nav = p.get("navigation")
        if nav in tool_navs:
            out["initiated_by"] = {"action": tool_navs[nav].get("action"), "action_id": tool_navs[nav].get("id")}
        if out["origin"] == "page" and ts:
            for i in intervals:
                if i["effect"] != "websnex_tab" and i["t0"] <= ts <= i["t1"]:
                    out["during_tool_action"] = {"action": i["action"], "action_id": i["id"]}
                    break
        return out
    idx = _bodies_index(bodies)
    bf = open(bodies, "rb") if idx else None
    tmp = out_path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as out:
            head = {"version": "1.2",
                    "creator": {"name": "WebSnex", "version": meta.get("websnex_version", ""),
                                "comment": tr("acquisizione forense: derivato da network/http-log.jsonl e "
                                              "network/http-bodies.jsonl della stessa sessione")},
                    "browser": {"name": "Firefox", "version": meta.get("firefox_version", "")},
                    "pages": [{k: v for k, v in pg.items() if not k.startswith("_")} for pg in pages],
                    "comment": tr("caso {case} · sessione {session}", case=meta.get("case_number", ""),
                                  session=meta.get("session", ""))}
            # le voci si scrivono una alla volta: con i contenuti delle risposte il file puo' essere grande
            out.write('{\n "log": {\n')
            for k, v in head.items():
                out.write(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},\n")
            out.write('  "entries": [\n')
            first = True
            for key in sorted(order, key=lambda k: ((reqs[k]["start"] or reqs[k]["end"] or reqs[k]["error"] or {})
                                                    .get("timestamp") or 0, k[1])):
                slot = reqs[key]
                start, end, err = slot["start"], slot["end"], slot["error"]
                base = start or end or err
                rq = (end or start or err).get("request") or {}
                rq0 = (start or {}).get("request") or rq
                rs = (end or {}).get("response") or {}
                ts0 = base.get("timestamp")
                ts1 = (end or err or {}).get("timestamp")
                total, timings = _timings(rq.get("timings") or rq0.get("timings"), ts0, ts1)
                url = rq.get("url") or rq0.get("url", "")
                proto = PROTOCOLS.get(str(rs.get("protocol", "")).lower(), str(rs.get("protocol", "")).upper())
                req_headers = _headers(rq0.get("headers") or rq.get("headers"))
                resp_headers = _headers(rs.get("headers"))
                request = {"method": rq0.get("method") or rq.get("method", ""), "url": url, "httpVersion": proto,
                           "cookies": _cookies_req(rq0.get("cookies") or rq.get("cookies")), "headers": req_headers,
                           "queryString": [{"name": k, "value": v}
                                           for k, v in parse_qsl(urlsplit(url).query, keep_blank_values=True)],
                           "headersSize": _num(rq.get("headersSize", rq0.get("headersSize"))),
                           "bodySize": _num(rq.get("bodySize", rq0.get("bodySize")))}
                post = _body(bf, idx, key[0], "request", key[1]) if bf else None
                if post is not None:
                    ctype = next((h["value"] for h in req_headers if h["name"].lower() == "content-type"), "")
                    request["postData"] = {"mimeType": ctype, "text": _bytes_text(post) if post.get("type") != "base64"
                                           or _is_text(ctype) else post.get("value", ""), "params": []}
                    if post.get("type") == "base64" and not _is_text(ctype):
                        request["postData"]["_encoding"] = "base64"
                    stats["request_bodies"] += 1
                mime = rs.get("mimeType") or next((h["value"] for h in resp_headers
                                                   if h["name"].lower() == "content-type"), "") or "x-unknown"
                size = _num((rs.get("content") or {}).get("size"), 0) or _num(rs.get("bodySize"), 0)
                content = {"size": size, "mimeType": mime}
                body = _body(bf, idx, key[0], "response", key[1]) if bf and end else None
                if body is not None:
                    if body.get("type") == "base64":
                        raw = body.get("value", "")
                        decoded = None
                        if _is_text(mime):
                            try:
                                decoded = base64.b64decode(raw).decode("utf-8")
                            except (ValueError, UnicodeDecodeError):
                                decoded = None
                        if decoded is None:
                            content.update(text=raw, encoding="base64")
                        else:
                            content["text"] = decoded
                    else:
                        content["text"] = str(body.get("value", ""))
                    stats["bodies"] += 1
                status = int(rs.get("status") or 0) if end else 0
                redirect = next((h["value"] for h in resp_headers if h["name"].lower() == "location"), "")
                response = {"status": status, "statusText": rs.get("statusText", "") if end else "",
                            "httpVersion": proto, "cookies": _cookies_resp(resp_headers), "headers": resp_headers,
                            "content": content, "redirectURL": redirect,
                            "headersSize": _num(rs.get("headersSize")), "bodySize": _num(rs.get("bodySize"))}
                orig = origin_of(base, ts0)
                stats["origin_" + orig["origin"]] += 1
                stats["initiated_by_websnex"] += "initiated_by" in orig
                stats["during_tool_action"] += "during_tool_action" in orig
                entry = {"startedDateTime": _iso(ts0), "time": total, "request": request, "response": response,
                         "cache": {}, "timings": timings,
                         "_websnex": {**orig, "request_id": key[0], "redirect_count": key[1], "context": base.get("context"),
                                      "navigation": base.get("navigation"), "logged_utc": slot.get("utc"),
                                      **({"from_cache": True} if rs.get("fromCache") else {}),
                                      **({"bytes_received": rs["bytesReceived"]} if "bytesReceived" in rs else {})}}
                ref = pageref(base) if orig["origin"] == "page" else ""
                if ref:
                    entry["pageref"] = ref
                if err:
                    entry["_error"] = str(err.get("errorText", ""))
                    stats["errors"] += 1
                elif end:
                    stats["responses"] += 1
                else:
                    entry["_incomplete"] = True
                    stats["incomplete"] += 1
                out.write(("" if first else ",\n") + json.dumps(entry, ensure_ascii=False))
                first = False
                stats["entries"] += 1
            out.write("\n  ]\n }\n}\n")
    finally:
        if bf:
            bf.close()
    os.replace(tmp, out_path)
    return stats
