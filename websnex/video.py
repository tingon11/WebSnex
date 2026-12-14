# WebSnex — acquisizione dei video.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Acquisizione di un video (o di un audio) riprodotto nella pagina, in due livelli.

All'avvio la pagina viene RICARICATA, cosi' il video riparte dall'inizio; poi:

1. File originale. Se il lettore riproduce un file diretto (http/https, non un flusso "blob:"),
   il file viene scaricato com'e' dal server, con i cookie della sessione, lo stesso User-Agent, la
   pagina come Referer e la stessa uscita di rete del browser (relay della copia dei pacchetti,
   proxy o Tor). E' la prova migliore: identica all'originale, con la sua impronta.
2. Registrazione. Altrimenti (flussi a segmenti HLS/DASH, download rifiutato) si registra cio' che
   il lettore riproduce, video e audio, direttamente dall'elemento <video> della pagina
   (mozCaptureStream + MediaRecorder): fotogrammi e suono decodificati dal browser, senza passare
   dallo schermo, quindi anche con la finestra coperta. Il video viene avviato dall'inizio; se il
   sito non lo consente, parte quando l'operatore preme play.

Non si aggira nessuna protezione: un contenuto DRM viene segnalato e, se la registrazione esce nera,
il registro di audit lo dice. Ogni passaggio (ricaricamento, origine, orari, durata, impronte,
fotogramma della pagina all'inizio e alla fine) finisce nel registro di audit.
"""
from __future__ import annotations

import base64
import http.client
import json
import os
import socket
import ssl
import struct
import threading
import time
from urllib.parse import urljoin, urlsplit

from . import firefox
from .bidi import BiDiError
from .custody import file_hashes, now
from .i18n import tr

SANDBOX = "websnex-video"          # mondo JavaScript separato: la pagina non vede ne' tocca la registrazione
START_TIMEOUT_S = 300              # attesa massima perche' il video parta (anche premendo play)
MAX_RECORD_S = 4 * 3600            # limite di sicurezza di una registrazione
MAX_DOWNLOAD_BYTES = 8 << 30       # file originale oltre gli 8 GB: si passa alla registrazione
PULL_EVERY_S = 1.0
STREAM_EXT = (".m3u8", ".mpd", ".ism", ".f4m")
CT_EXT = {"video/mp4": ".mp4", "video/webm": ".webm", "video/ogg": ".ogv", "video/quicktime": ".mov",
          "video/x-matroska": ".mkv", "video/x-flv": ".flv", "video/3gpp": ".3gp", "audio/mpeg": ".mp3",
          "audio/mp4": ".m4a", "audio/ogg": ".ogg", "audio/webm": ".weba", "audio/wav": ".wav",
          "audio/x-wav": ".wav", "audio/aac": ".aac", "audio/flac": ".flac"}

# ---------------------------------------------------------------------------- JavaScript
_JS_FIND = """(() => {
  const out = [];
  document.querySelectorAll('video, audio').forEach((m, i) => {
    const r = m.getBoundingClientRect();
    const vis = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)) *
                Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
    const srcs = [m.currentSrc, m.src].concat(Array.from(m.querySelectorAll('source')).map(s => s.src));
    const d = m.duration;
    out.push({i: i, tag: m.tagName.toLowerCase(), src: m.currentSrc || m.src || '',
              sources: Array.from(new Set(srcs.filter(Boolean))), area: vis, bw: r.width, bh: r.height,
              w: m.videoWidth || 0, h: m.videoHeight || 0,
              duration: d === Infinity ? -1 : (isFinite(d) ? d : 0), paused: m.paused, ended: m.ended,
              t: m.currentTime, rs: m.readyState, muted: m.muted, drm: !!m.mediaKeys,
              url: location.href, title: document.title, ua: navigator.userAgent});
  });
  return JSON.stringify(out);
})()"""

# scelta del video quando la pagina ne ha piu' d'uno: un riquadro giallo su ognuno, l'operatore clicca quello giusto
_JS_PICK_SHOW = """((idxs) => {
  const all = document.querySelectorAll('video, audio');
  const st = window.__websnexPick = {picked: -1, boxes: []};
  for (const i of idxs) {
    const m = all[i];
    if (!m) continue;
    const b = document.createElement('div');
    b.setAttribute('style', 'position:fixed;z-index:2147483647;box-sizing:border-box;border:4px solid #f9c513;' +
      'background:rgba(249,197,19,.22);cursor:pointer;display:flex;align-items:flex-start;margin:0;padding:0;');
    const l = document.createElement('span');
    l.setAttribute('style', 'background:#f9c513;color:#000;font:bold 14px Segoe UI,Arial,sans-serif;padding:4px 8px;');
    l.textContent = 'WebSnex · clicca qui per acquisire questo video';
    b.appendChild(l);
    b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); st.picked = i; }, true);
    document.documentElement.appendChild(b);
    st.boxes.push([b, m]);
  }
  const place = () => {
    for (const [b, m] of st.boxes) {
      const r = m.getBoundingClientRect();
      b.style.left = r.left + 'px'; b.style.top = r.top + 'px';
      b.style.width = Math.max(r.width, 80) + 'px'; b.style.height = Math.max(r.height, 40) + 'px';
      b.style.display = (r.width || r.height) ? 'flex' : 'none';
    }
  };
  place();
  st.timer = setInterval(place, 300);
  return st.boxes.length;
})"""
_JS_PICK_GET = "(() => { const st = window.__websnexPick; return st ? st.picked : -2; })()"
_JS_PICK_CLEAR = """(() => {
  const st = window.__websnexPick;
  if (!st) return 0;
  clearInterval(st.timer);
  for (const [b] of st.boxes) b.remove();
  delete window.__websnexPick;
  return 1;
})()"""
PICK_TIMEOUT_S = 180

# avvio dall'inizio: posizione 0, audio attivo, play (con attivazione utente concessa dal controllo BiDi)
_JS_PLAY = """(async (i) => {
  const m = document.querySelectorAll('video, audio')[i];
  if (!m) return JSON.stringify({ok: false, error: 'elemento non trovato'});
  const res = {ok: true, was_muted: m.muted, was_t: m.currentTime, error: ''};
  try { if (m.currentTime > 0.2) m.currentTime = 0; } catch (e) {}
  try { m.muted = false; } catch (e) {}
  try { await Promise.race([m.play(), new Promise((_, no) => setTimeout(() => no(new Error('play: nessuna risposta')), 8000))]); }
  catch (e) { res.ok = false; res.error = String(e && e.message || e); }
  res.paused = m.paused;
  return JSON.stringify(res);
})"""

_JS_RECORD = """((i, chunkMs) => {
  const m = document.querySelectorAll('video, audio')[i];
  if (!m) return JSON.stringify({ok: false, error: 'elemento non trovato'});
  if (window.__websnexRec && window.__websnexRec.rec && window.__websnexRec.rec.state !== 'inactive')
    return JSON.stringify({ok: false, error: 'registrazione gia\\' in corso in questa pagina'});
  const st = window.__websnexRec = {chunks: [], bytes: 0, error: '', ended: false, stopped: false,
                                    thumbs: [], sampleErr: '', pauses: 0, drm: !!m.mediaKeys};
  let stream;
  try { stream = m.mozCaptureStream ? m.mozCaptureStream() : m.captureStream(); }
  catch (e) { return JSON.stringify({ok: false, error: 'cattura del flusso non riuscita: ' + e}); }
  const hasVideo = stream.getVideoTracks().length > 0, hasAudio = stream.getAudioTracks().length > 0;
  if (!hasVideo && !hasAudio) return JSON.stringify({ok: false, error: 'il lettore non fornisce tracce (ancora fermo?)', retry: true});
  const types = hasVideo ? ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm']
                         : ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/webm'];
  const mime = types.find(t => MediaRecorder.isTypeSupported(t)) || '';
  let rec;
  try { rec = new MediaRecorder(stream, mime ? {mimeType: mime, videoBitsPerSecond: 8000000, audioBitsPerSecond: 192000} : {}); }
  catch (e) { return JSON.stringify({ok: false, error: 'registratore non creato: ' + e}); }
  st.rec = rec; st.stream = stream;
  rec.ondataavailable = ev => { if (ev.data && ev.data.size) { st.chunks.push(ev.data); st.bytes += ev.data.size; } };
  rec.onerror = ev => { st.error = String(ev.error && (ev.error.name + ': ' + ev.error.message) || 'errore del registratore'); };
  rec.onstop = () => { st.stopped = true; };
  m.addEventListener('ended', () => { st.ended = true; });
  m.addEventListener('pause', () => { st.pauses++; });
  try { rec.start(chunkMs); }
  catch (e) { return JSON.stringify({ok: false, error: (e && e.name === 'SecurityError')
      ? 'il browser vieta la registrazione di questo lettore (contenuto di un altro sito o protetto)' : 'avvio non riuscito: ' + e}); }
  if (hasVideo) {                   // controllo del nero: miniatura del fotogramma ogni 3 s, la luminosita' la misura WebSnex
    const c = document.createElement('canvas'); c.width = 32; c.height = 18;
    const g = c.getContext('2d');
    st.timer = setInterval(() => {
      try {
        if (m.paused || !m.videoWidth) return;
        g.drawImage(m, 0, 0, 32, 18);
        st.thumbs.push(c.toDataURL('image/png'));
      } catch (e) { st.sampleErr = String(e); }
    }, 3000);
  }
  const t0 = m.currentTime;         // il lettore e' partito da poco: si torna a 0, cosi' la registrazione ha l'inizio
  if (t0 > 0 && t0 < 5) { try { m.currentTime = 0; } catch (e) {} }
  return JSON.stringify({ok: true, mime: rec.mimeType || mime, video: hasVideo, audio: hasAudio, t: m.currentTime, t_before: t0,
                         w: m.videoWidth, h: m.videoHeight, duration: m.duration === Infinity ? -1 : (m.duration || 0)});
})"""

# blocchi registrati dall'ultima chiamata, in base64, piu' lo stato del lettore
_JS_PULL = """(async (i) => {
  const st = window.__websnexRec;
  if (!st) return JSON.stringify({lost: true});
  const m = document.querySelectorAll('video, audio')[i];
  const parts = st.chunks.splice(0);
  let b64 = '';
  if (parts.length) {               // FileReader -> data URL: nel mondo separato non si leggono i TypedArray (Xray)
    const url = await new Promise((ok, no) => {
      const fr = new FileReader();
      fr.onload = () => ok(String(fr.result)); fr.onerror = () => no(fr.error);
      fr.readAsDataURL(new Blob(parts));
    });
    b64 = url.slice(url.indexOf(',') + 1);
  }
  return JSON.stringify({data: b64, state: st.rec ? st.rec.state : '', stopped: st.stopped, error: st.error,
                         ended: st.ended || !!(m && m.ended), t: m ? m.currentTime : null, paused: m ? m.paused : null,
                         thumbs: st.thumbs.splice(0), sampleErr: st.sampleErr, pauses: st.pauses,
                         drm: st.drm || !!(m && m.mediaKeys), bytes: st.bytes});
})"""

_JS_STOP = """(() => {
  const st = window.__websnexRec;
  if (!st) return 'lost';
  if (st.timer) clearInterval(st.timer);
  try { if (st.rec && st.rec.state !== 'inactive') { st.rec.requestData(); st.rec.stop(); } else st.stopped = true; }
  catch (e) { st.stopped = true; }
  return 'ok';
})()"""


# ---------------------------------------------------------------------------- download del file originale
def _read(sock: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise OSError(tr("connessione chiusa dal proxy"))
        buf += chunk
    return buf


def _tunnel(host: str, port: int, route: tuple[str, str, int] | None, timeout: float = 30) -> socket.socket:
    """Connessione TCP verso host:porta dalla stessa uscita del browser (relay, proxy HTTP/SOCKS5, diretta)."""
    if not route:
        return socket.create_connection((host, port), timeout)
    kind, phost, pport = route
    s = socket.create_connection((phost, pport), timeout)
    try:
        if kind == "HTTP":
            s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode("idna"))
            head = b""
            while b"\r\n\r\n" not in head:
                head += _read(s, 1)
            if b" 200" not in head.split(b"\r\n", 1)[0]:
                raise OSError(tr("il proxy HTTP ha rifiutato: ") + head.split(b"\r\n", 1)[0].decode("latin-1"))
        else:                                    # SOCKS5, nome risolto dal proxy (o dal relay)
            s.sendall(b"\x05\x01\x00")
            if _read(s, 2) != b"\x05\x00":
                raise OSError(tr("il proxy SOCKS5 chiede un'autenticazione"))
            name = host.encode("idna")
            s.sendall(b"\x05\x01\x00\x03" + bytes([len(name)]) + name + struct.pack("!H", port))
            rep = _read(s, 4)
            if rep[1] != 0:
                raise OSError(tr("il proxy SOCKS5 ha rifiutato (codice {x})", x=rep[1]))
            _read(s, {1: 4, 4: 16}.get(rep[3]) or _read(s, 1)[0])
            _read(s, 2)
    except Exception:
        s.close()
        raise
    return s


def _cookie_header(cookies: list[dict], url: str) -> tuple[str, list[str]]:
    p = urlsplit(url)
    host, path = (p.hostname or "").lower(), p.path or "/"
    pairs, names = [], []
    for c in cookies:
        dom = str(c.get("domain", "")).lower().lstrip(".")
        if not dom or not (host == dom or host.endswith("." + dom)):
            continue
        if not path.startswith(c.get("path") or "/"):
            continue
        if c.get("secure") and p.scheme != "https":
            continue
        v = c.get("value") or {}
        value = v.get("value", "")
        if v.get("type") == "base64":
            try:
                value = base64.b64decode(value).decode("latin-1")
            except ValueError:
                continue
        pairs.append(f"{c.get('name')}={value}")
        names.append(str(c.get("name")))
    return "; ".join(pairs), names


def download(url: str, dest: str, headers: dict, route, should_stop) -> dict:
    """GET del file con redirect; accetta 200 o 206 che copre il file intero. Restituisce i dati della risposta."""
    chain = []
    for _ in range(8):
        p = urlsplit(url)
        if p.scheme not in ("http", "https"):
            raise OSError(tr("schema non scaricabile: {scheme}", scheme=p.scheme))
        port = p.port or (443 if p.scheme == "https" else 80)
        raw = _tunnel(p.hostname, port, route)
        sock = ssl.create_default_context().wrap_socket(raw, server_hostname=p.hostname) \
            if p.scheme == "https" else raw
        sock.settimeout(60)
        conn = http.client.HTTPConnection(p.hostname, port, timeout=60)
        conn.sock = sock
        target = (p.path or "/") + (("?" + p.query) if p.query else "")
        host_hdr = p.hostname + ("" if port in (80, 443) else f":{port}")
        try:
            conn.request("GET", target, headers={"Host": host_hdr, **headers})
            resp = conn.getresponse()
            info = {"url": url, "status": resp.status, "reason": resp.reason,
                    "headers": {k.lower(): v for k, v in resp.getheaders()
                                if k.lower() in ("content-type", "content-length", "content-range", "last-modified",
                                                 "etag", "server", "date", "location", "accept-ranges", "age",
                                                 "cache-control", "x-cache")}}
            if resp.status in (301, 302, 303, 307, 308) and resp.getheader("Location"):
                chain.append(info)
                url = urljoin(url, resp.getheader("Location"))
                continue
            ctype = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
            if resp.status == 206:
                cr = resp.getheader("Content-Range") or ""        # bytes 0-N/TOTALE
                try:
                    span, total = cr.split(" ", 1)[1].split("/")
                    first, last = (int(x) for x in span.split("-"))
                    if first != 0 or last + 1 != int(total):
                        raise ValueError
                except (ValueError, IndexError):
                    raise OSError(tr("il server ha mandato solo una parte del file ({x})", x=cr or 'senza Content-Range'))
            elif resp.status != 200:
                raise OSError(tr("risposta HTTP {status} {reason}", status=resp.status, reason=resp.reason))
            if ctype.startswith("text/") or ctype in ("application/json", "application/xml") or "mpegurl" in ctype \
                    or "dash+xml" in ctype:
                raise OSError(tr("il server non ha mandato un file multimediale ({ctype})", ctype=ctype))
            expected = int(resp.getheader("Content-Length") or 0)
            size = 0
            with open(dest, "wb") as f:
                while True:
                    if should_stop():
                        raise OSError(tr("interrotto dall'operatore"))
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    size += len(chunk)
                    if size > MAX_DOWNLOAD_BYTES:
                        raise OSError(tr("file oltre il limite di 8 GB"))
            if expected and size != expected:
                raise OSError(tr("file incompleto: {size} byte su {expected}", size=size, expected=expected))
            if size == 0:
                raise OSError(tr("file vuoto"))
            info.update(final_url=url, redirects=chain, size=size, content_type=ctype)
            return info
        finally:
            conn.close()
    raise OSError(tr("troppi redirect"))


def _ext(url: str, ctype: str) -> str:
    e = os.path.splitext(urlsplit(url).path)[1].lower()
    if 1 < len(e) <= 6 and e.isascii() and e[1:].isalnum():
        return e
    return CT_EXT.get(ctype, ".bin")


def _is_dark(data_url: str) -> bool:
    """Miniatura PNG (data URL) quasi nera: luminosita' media sotto 10 su 255."""
    import io

    from PIL import Image, ImageStat

    try:
        with Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))) as im:
            return ImageStat.Stat(im.convert("L")).mean[0] < 10
    except Exception:  # noqa: BLE001 - miniatura illeggibile: non conta come nera
        return False


# ---------------------------------------------------------------------------- il lavoro
class VideoJob:
    """Una acquisizione video sulla scheda indicata. run() e' bloccante (thread di lavoro)."""

    def __init__(self, acq, context: str) -> None:
        self.acq = acq
        self.top = context
        self.sandbox: str | None = SANDBOX
        self.status = "avvio"           # avvio | attesa | download | registrazione | chiusura | finito
        self._stop = threading.Event()
        self.done = threading.Event()
        self.result: tuple[str, str] | None = None     # (ok|warn|err, testo) per l'avviso nella finestra
        self.target: dict | None = None                # video scelto prima del ricaricamento

    # -------------------------------------------------------------- helpers
    def _fail(self, text: str, **details) -> None:
        self.result = ("err", tr("VIDEO NON ACQUISITO: ") + text)
        self.acq.record("video_non_acquisito", text, **details)
        self.acq.log("✖ " + self.result[1], "err")

    def _success(self, path: str, what: str, level: str = "ok") -> None:
        rel = os.path.relpath(path, self.acq.case_root).replace(os.sep, "/")
        mb = os.path.getsize(path) / (1 << 20)
        self.result = (level, tr("VIDEO ACQUISITO: {what}, {mb:.1f} MB, con impronta nel registro.\n{rel}", what=what, mb=mb, rel=rel))
        self.acq.log("✔ " + self.result[1].replace("\n", "  "), "ok" if level == "ok" else "warn")

    def request_stop(self) -> None:
        self._stop.set()

    @property
    def stopping(self) -> bool:
        return self._stop.is_set() or self.acq.stopping

    def _js(self, ctx: str, expr: str, timeout: float = 20, await_promise: bool = False, activation: bool = False):
        target = {"context": ctx}
        if self.sandbox:
            target["sandbox"] = self.sandbox
        params = {"expression": expr, "target": target, "awaitPromise": await_promise}
        if activation:
            params["userActivation"] = True
        try:
            r = self.acq.bidi.call("script.evaluate", params, timeout=timeout)
        except BiDiError as e:
            if activation and "userActivation" in str(e):        # Firefox senza attivazione utente da BiDi
                params.pop("userActivation")
                r = self.acq.bidi.call("script.evaluate", params, timeout=timeout)
            else:
                raise
        if r.get("type") == "exception":
            raise BiDiError(str(r.get("exceptionDetails", {}).get("text", "errore JavaScript")))
        v = r.get("result", {}).get("value")
        return json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v

    def _contexts(self) -> list[str]:
        """La scheda e le sue cornici (un lettore incorporato, es. YouTube, vive in una cornice)."""
        out = []
        try:
            tree = self.acq.bidi.call("browsingContext.getTree", {"root": self.top}, timeout=10)
        except BiDiError:
            return [self.top]

        def walk(nodes):
            for n in nodes:
                out.append(n["context"])
                walk(n.get("children") or [])
        walk(tree.get("contexts", []))
        return out or [self.top]

    def _find(self) -> list[dict]:
        found = []
        for pos, ctx in enumerate(self._contexts()):
            try:
                for m in self._js(ctx, _JS_FIND, timeout=8) or []:
                    m["context"] = ctx
                    m["cpos"] = pos
                    m["frame"] = ctx != self.top
                    found.append(m)
            except BiDiError:
                continue
        return found

    @staticmethod
    def _best(media: list[dict]) -> dict:
        def score(m):
            return ((not m["paused"]) * 4 + (m["tag"] == "video") * 2 + (m["rs"] >= 2), m["area"], m["w"] * m["h"])
        return max(media, key=score)

    def _pick(self) -> dict | None:
        """Con piu' video nella pagina l'operatore sceglie quello da acquisire cliccandolo nel browser."""
        a = self.acq
        media = [m for m in self._find() if m["bw"] >= 40 and m["bh"] >= 30 or m["tag"] == "audio" and m["src"]]
        if len(media) <= 1:
            return media[0] if media else None
        self.status = "scelta"
        a.log(tr("la pagina contiene {n_media} video: clicca nel browser sul riquadro giallo del video da acquisire", n_media=len(media)),
              "warn")
        by_ctx: dict[str, list[int]] = {}
        for m in media:
            by_ctx.setdefault(m["context"], []).append(m["i"])
        shown = []
        try:
            for ctx, idxs in by_ctx.items():
                try:
                    if self._js(ctx, f"{_JS_PICK_SHOW}({json.dumps(idxs)})", timeout=10):
                        shown.append(ctx)
                except BiDiError:
                    pass
            deadline = time.time() + PICK_TIMEOUT_S
            while not self.stopping and time.time() < deadline:
                for ctx in shown:
                    try:
                        i = self._js(ctx, _JS_PICK_GET, timeout=5)
                    except BiDiError:
                        continue
                    if isinstance(i, int) and i >= 0:
                        m = next((x for x in media if x["context"] == ctx and x["i"] == i), None)
                        if m:
                            a.log(tr("video scelto dall'operatore: {x}", x=(m['src'] or m['url'])[:120]))
                            m["picked"] = "operatore"
                            return m
                time.sleep(0.4)
            if self.stopping:
                return None
            m = self._best(media)
            a.log(tr("nessun video cliccato entro 3 minuti: si acquisisce il video principale (il più grande/in riproduzione)"),
                  "warn")
            m["picked"] = tr("automatico (nessuna scelta)")
            return m
        finally:
            for ctx in shown:
                try:
                    self._js(ctx, _JS_PICK_CLEAR, timeout=5)
                except BiDiError:
                    pass
            self.status = "avvio"

    def _match(self, media: list[dict]) -> dict | None:
        """Dopo il ricaricamento: lo stesso video scelto prima (per indirizzo del file, poi per posizione)."""
        t = self.target
        if not t:
            return self._best(media)
        srcs = set(t["sources"])
        if srcs:
            for m in media:
                if srcs & set([m["src"]] + m["sources"]):
                    return m
        for m in media:
            if m["cpos"] == t["cpos"] and m["i"] == t["i"]:
                return m
        for m in media:
            if m["url"] == t["url"] and m["i"] == t["i"]:
                return m
        return None

    def _frame(self, which: str) -> str:
        """Fotogramma della pagina (area visibile) con la sua impronta; il percorso relativo va nel registro."""
        try:
            path = self.acq.screenshot(False, context=self.top)
            return os.path.relpath(path, self.acq.case_root).replace(os.sep, "/")
        except Exception as e:  # noqa: BLE001
            self.acq.log(tr("fotogramma della pagina ({which}) non riuscito: {e}", which=which, e=e), "warn")
            return ""

    # -------------------------------------------------------------- flusso
    def run(self) -> None:
        a = self.acq
        try:
            url, title = a._page_info(self.top)
            chosen = self._pick()
            if self.stopping:
                self._fail(tr("acquisizione video annullata durante la scelta del video"), url=url)
                return
            if chosen:
                self.target = {"cpos": chosen["cpos"], "i": chosen["i"], "url": chosen["url"],
                               "sources": [u for u in [chosen["src"]] + chosen["sources"]
                                           if u.startswith(("http://", "https://"))]}
            a.record("video_avviato", tr("acquisizione video avviata: la pagina viene ricaricata ({url})", url=url),
                     url=url, title=title, context=self.top,
                     chosen_media={"src": chosen["src"][:2000], "frame_url": chosen["url"], "index": chosen["i"],
                                   "in_frame": chosen["frame"], "size_css": f"{int(chosen['bw'])}x{int(chosen['bh'])}",
                                   "selection": chosen.get("picked", "unico video nella pagina")} if chosen else None)
            a.log(tr("la pagina si ricarica: il video riparte dall'inizio. Se non parte da solo, premi play nel browser."),
                  "warn")
            try:
                a.bidi.call("browsingContext.reload", {"context": self.top, "wait": "complete"}, timeout=60)
            except BiDiError as e:
                a.log(tr("ricaricamento lento o non completato ({e}): si prosegue", e=e), "warn")
            self._acquire(url, title)
        except Exception as e:  # noqa: BLE001
            if a.custody and not a.custody.closed:
                self._fail(tr("acquisizione video non riuscita: {e}", e=e), error=str(e))
        finally:
            if self.result is None:
                self.result = ("err", tr("VIDEO NON ACQUISITO: vedi il registro di audit"))
            self.status = "finito"
            self.done.set()

    def _acquire(self, page_url: str, page_title: str) -> None:
        a = self.acq
        self.status = "attesa"
        deadline = time.time() + START_TIMEOUT_S
        tried_download = played = said_wait = said_drm = False
        last_err = ""
        while not self.stopping:
            if time.time() > deadline:
                why = tr("il video non è partito entro {} minuti").format(START_TIMEOUT_S // 60)
                if said_drm:
                    why += tr(" (contenuto protetto DRM: il browser forense non lo riproduce e WebSnex non aggira la protezione)")
                self._fail(tr("acquisizione video non riuscita: {why}", why=why), url=page_url, error=why)
                return
            media = self._find()
            if not media:
                if not said_wait and time.time() > deadline - START_TIMEOUT_S + 6:
                    a.log(tr("nessun video ancora presente nella pagina: avvialo nel browser (play)"), "warn")
                    said_wait = True
                time.sleep(0.8)
                continue
            m = self._match(media)
            if m is None:                          # il video scelto non e' ancora ricomparso dopo il ricaricamento
                if time.time() > deadline - START_TIMEOUT_S + 20:
                    a.log(tr("il video scelto non si ritrova dopo il ricaricamento: si usa il video principale"), "warn")
                    self.target = None
                time.sleep(0.6)
                continue
            if m["drm"] and not said_drm:
                said_drm = True
                a.record("video_protetto", tr("il video è protetto da DRM: la protezione non viene aggirata; "
                         "la registrazione potrebbe uscire nera o non partire"), url=m["url"], drm=True)

            # livello 1: file diretto, scaricato com'e'
            if not tried_download:
                tried_download = True
                direct = [u for u in ([m["src"]] + m["sources"]) if u.startswith(("http://", "https://"))
                          and not urlsplit(u).path.lower().endswith(STREAM_EXT)]
                if direct and not m["drm"]:
                    if self._original(dict.fromkeys(direct), m, page_url, page_title):
                        return
                elif m["src"].startswith("blob:"):
                    a.log(tr("il video arriva a segmenti (flusso, non un file unico): si passa alla registrazione"))

            # livello 2: avvio dall'inizio e registrazione
            if not played:
                played = True
                try:
                    r = self._js(m["context"], f"{_JS_PLAY}({m['i']})", timeout=15, await_promise=True,
                                 activation=True) or {}
                    if r.get("ok"):
                        a.log(tr("video avviato dall'inizio") + (tr(" (audio riattivato)") if r.get("was_muted") else ""))
                    else:
                        a.log(tr("il sito non fa partire il video da solo ({error}): premi play nel browser", error=r.get('error', '')),
                              "warn")
                except BiDiError as e:
                    a.log(tr("avvio automatico non riuscito ({e}): premi play nel browser", e=e), "warn")
                time.sleep(0.5)
                continue
            if m["paused"] or m["rs"] < 2:
                time.sleep(0.5)
                continue
            r = self._start_recorder(m)
            if r.get("ok"):
                self._record(m, r, page_url, page_title)
                return
            if r.get("retry"):
                time.sleep(0.5)
                continue
            last_err = r.get("error", "errore sconosciuto")
            self._fail(tr("registrazione del video non riuscita: {last_err}", last_err=last_err), url=m["url"],
                     media_src=m["src"][:500], error=last_err)
            return
        self._fail(tr("acquisizione video annullata prima della registrazione"), url=page_url)

    def _start_recorder(self, m: dict) -> dict:
        expr = f"{_JS_RECORD}({m['i']}, 1000)"
        try:
            return self._js(m["context"], expr, timeout=15) or {}
        except BiDiError as e:
            if self.sandbox:                       # mondo separato non disponibile: si registra nel contesto della pagina
                self.acq.log(tr("registrazione nel mondo separato non riuscita ({e}): si usa il contesto della pagina", e=e),
                             "warn")
                self.sandbox = None
                return self._js(m["context"], expr, timeout=15) or {}
            raise

    # -------------------------------------------------------------- livello 1
    def _original(self, urls, m: dict, page_url: str, page_title: str) -> bool:
        a = self.acq
        self.status = "download"
        try:
            ua = m.get("ua") or ""
            cookies = a.bidi.call("storage.getCookies", {"partition": {"type": "context", "context": m["context"]}},
                                  timeout=15).get("cookies", [])
        except BiDiError:
            cookies = []
        route = ("SOCKS5", "127.0.0.1", a.relay.port) if a.relay else firefox.upstream(a.s)
        route_txt = tr("relay della copia dei pacchetti") if a.relay else (f"{route[0]} {route[1]}:{route[2]}"
                                                                       if route else tr("uscita diretta"))
        for src in urls:
            cookie, names = _cookie_header(cookies, src)
            headers = {"User-Agent": ua, "Accept": "*/*", "Accept-Language": a.s.accept_language or "",
                       "Referer": m["url"], "Range": "bytes=0-", "Accept-Encoding": "identity", "Connection": "close"}
            if cookie:
                headers["Cookie"] = cookie
            headers = {k: v for k, v in headers.items() if v}
            tmp = os.path.join(a.case_dir, "video", a._next_name("video-originale.part"))
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            a.log(tr("livello 1: download del file originale {x} ({route_txt})", x=src[:120], route_txt=route_txt))
            a._external("video_original_download", src[:2000], protocol="HTTP(S)", route=route_txt,
                        purpose="original video file, outside the browser")
            t0, utc0 = time.time(), now()[0]
            try:
                info = download(src, tmp, headers, route, lambda: self.stopping)
            except Exception as e:  # noqa: BLE001
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                a.record("video_originale_non_scaricato", tr("file originale non scaricato ({e}): si passa alla registrazione", e=e), source_url=src[:2000], error=str(e), route=route_txt)
                if self.stopping:
                    return True                    # interrotto: niente registrazione
                continue
            final = tmp[:-len(".part")] + _ext(info["final_url"], info["content_type"])
            os.replace(tmp, final)
            a._hash_and_record(
                "video_originale", final, tr("video: file originale scaricato"), url=page_url, title=page_title,
                source_url=src[:2000], final_url=info["final_url"][:2000], http_status=info["status"],
                response_headers=info["headers"], redirects=info["redirects"], content_type=info["content_type"],
                route=route_txt, cookies_sent=names, user_agent=ua, referer=m["url"], in_frame=m["frame"],
                media_duration_s=round(m["duration"], 3) if m["duration"] > 0 else None,
                video_size=f"{m['w']}x{m['h']}" if m["w"] else None,
                start_utc=utc0, end_utc=now()[0], download_s=round(time.time() - t0, 1),
                method=tr("file originale dal server (livello 1)"))
            self._frame(tr("dopo il download"))
            self._success(final, tr("file originale scaricato dal server"))
            return True
        self.status = "attesa"
        return False

    # -------------------------------------------------------------- livello 2
    def _record(self, m: dict, r: dict, page_url: str, page_title: str) -> None:
        a = self.acq
        self.status = "registrazione"
        ext = ".webm" if "webm" in (r.get("mime") or "webm") else ".ogg"
        path = os.path.join(a.case_dir, "video", a._next_name("video-registrato" + ext))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        utc0, t0 = now()[0], time.time()
        start_pos = float(r.get("t") or 0)
        a.record("video_registrazione", tr("registrazione avviata dal lettore della pagina (posizione {start_pos:.1f} s, {mime})", start_pos=start_pos, mime=r.get('mime')), url=m["url"], media_src=m["src"][:500],
                 start_position_s=round(start_pos, 3), position_when_started_s=r.get("t_before"),
                 mime=r.get("mime"))
        frame_start = self._frame("inizio")
        a.log(tr("registrazione in corso: lascia la pagina aperta; finisce a fine video o con «Ferma registrazione». "
              "L'audio potrebbe non sentirsi dalle casse: viene comunque registrato."), "warn")
        ended_by, last, size, partial = "", {}, 0, False
        samples = dark = 0
        with open(path, "wb") as f:
            stop_sent = False
            stop_deadline = 0.0
            while True:
                try:
                    st = self._js(m["context"], f"{_JS_PULL}({m['i']})", timeout=60, await_promise=True) or {}
                except BiDiError as e:
                    gone = any(w in str(e) for w in ("no such frame", "non collegato", "connessione chiusa",
                                                     "discarded", "destroyed"))
                    ended_by = ended_by or (tr("pagina chiusa o cambiata ({e})", e=e) if gone
                                            else tr("errore nella lettura della registrazione ({e})", e=e))
                    partial = True
                    break
                if st.get("lost"):
                    ended_by, partial = ended_by or tr("la pagina è stata cambiata durante la registrazione"), True
                    break
                last = st
                for thumb in st.get("thumbs") or []:
                    samples += 1
                    dark += _is_dark(thumb)
                if st.get("data"):
                    data = base64.b64decode(st["data"])
                    f.write(data)
                    size += len(data)
                if st.get("stopped") or (stop_sent and time.time() > stop_deadline):
                    break
                if not stop_sent:
                    if st.get("error"):
                        ended_by, partial = tr("errore del registratore: {error}", error=st['error']), True
                    elif st.get("ended"):
                        ended_by = tr("fine del video")
                    elif self.stopping:
                        ended_by = tr("fermata dall'operatore") if not a.stopping else tr("chiusura della sessione")
                    elif time.time() - t0 > MAX_RECORD_S:
                        ended_by = tr("limite di {x} ore", x=MAX_RECORD_S // 3600)
                    if ended_by:
                        self.status = "chiusura"
                        try:
                            self._js(m["context"], _JS_STOP, timeout=10)
                        except BiDiError:
                            pass
                        stop_sent, stop_deadline = True, time.time() + 10
                        continue
                time.sleep(PULL_EVERY_S)
        utc1, wall = now()[0], round(time.time() - t0, 1)
        if size == 0:
            os.remove(path)
            self._fail(tr("registrazione vuota ({ended_by})", ended_by=ended_by), url=m["url"], error=ended_by)
            return
        frame_end = self._frame("fine")
        black = samples >= 2 and dark >= 0.9 * samples
        end_pos = last.get("t")
        dur = r.get("duration") or m["duration"]
        a._hash_and_record(
            "video_registrato", path, tr("video: registrazione del lettore") + (" (parziale)" if partial else ""),
            url=page_url, title=page_title, media_url=m["url"], media_src=m["src"][:500], in_frame=m["frame"],
            method=tr("registrazione dell'elemento multimediale (mozCaptureStream + MediaRecorder, livello 2)"),
            realm=tr("mondo separato") if self.sandbox else tr("contesto della pagina"), mime=r.get("mime"),
            tracks={"video": r.get("video"), "audio": r.get("audio")},
            video_size=f"{r.get('w')}x{r.get('h')}" if r.get("w") else None,
            start_utc=utc0, end_utc=utc1, duration_s=wall,
            media_start_s=round(start_pos, 3), media_end_s=round(float(end_pos), 3) if end_pos is not None else None,
            media_duration_s=round(dur, 3) if dur and dur > 0 else ("diretta" if dur == -1 else None),
            ended_by=ended_by, partial=partial, pauses=last.get("pauses", 0),
            black_check={"samples": samples, "dark": dark, "error": last.get("sampleErr") or ""},
            drm=bool(last.get("drm") or m["drm"]), frame_start=frame_start, frame_end=frame_end)
        black_soon = samples >= 2 and dark >= 0.9 * samples
        what = tr("registrazione video e audio") + (" (parziale: " + ended_by + ")" if partial else f" ({ended_by})")
        if black_soon:
            what += tr(" — ATTENZIONE: quasi tutta nera, verificala")
        self._success(path, what, "warn" if partial or black_soon else "ok")
        if start_pos > 1.0:
            a.log(tr("la registrazione è iniziata a {start_pos:.1f} s dall'inizio del video", start_pos=start_pos), "warn")
        if black:
            a.record("video_nero", tr("attenzione: la registrazione è nera o quasi (contenuto protetto o video scuro): "
                     "verificala"), file=os.path.relpath(path, a.case_root).replace(os.sep, "/"),
                     samples=samples, dark=dark)
