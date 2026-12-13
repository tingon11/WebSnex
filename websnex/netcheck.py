# WebSnex — rilievi di rete.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Rilievi sul sito prima dell'acquisizione: risoluzione DNS, whois del dominio, traceroute.

Solo libreria standard e il traceroute del sistema. Ogni funzione restituisce testo
da salvare nel fascicolo; gli errori diventano testo, non eccezioni.
"""
from __future__ import annotations

import socket
import subprocess
import sys
from urllib.parse import urlsplit
from .i18n import tr

from . import dnsconf, tor


def host_of(url: str) -> str:
    if "://" not in url:
        url = "https://" + url
    return urlsplit(url).hostname or ""


def dns(host: str, servers: list[str] | None = None) -> tuple[list[str], str]:
    """(indirizzi, testo). servers: interroga quei server DNS (A e AAAA) invece del risolutore del PC."""
    if servers:
        addrs, used, errors = [], "", []
        for server in servers:
            try:
                addrs = dnsconf.query(host, server, 1) + dnsconf.query(host, server, 28)
                used = server
                break
            except OSError as e:
                errors.append(f"{server}: {e}")
        if not used:
            return [], tr("{host}: risoluzione non riuscita ({x})\n", host=host, x='; '.join(errors))
        addrs = list(dict.fromkeys(addrs))
        lines = [tr("{host}  (server DNS {used})", host=host, used=used)] + [f"  {a}" for a in addrs]
    else:
        try:
            infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
        except OSError as e:
            return [], tr("{host}: risoluzione non riuscita: {e}\n", host=host, e=e)
        addrs = list(dict.fromkeys(i[4][0] for i in infos))
        lines = [tr("{host}  (risolutore del PC)", host=host)] + [f"  {a}" for a in addrs]
    for a in addrs[:4]:
        try:
            lines.append(f"  PTR {a} -> {socket.gethostbyaddr(a)[0]}")
        except OSError:
            pass
    return addrs, "\n".join(lines) + "\n"


def is_onion(host: str) -> bool:
    """Indirizzo di un servizio onion della rete Tor (.onion): niente DNS, whois o traceroute."""
    return host.rstrip(".").lower().endswith(".onion")


def _whois_query(server: str, query: str, timeout: float = 8.0, socks: tuple[str, int] | None = None) -> str:
    conn = tor.socks_connect(socks, server, 43, timeout + 22) if socks else \
        socket.create_connection((server, 43), timeout=timeout)
    with conn as s:
        s.sendall(query.encode("idna") + b"\r\n")
        data = b""
        while chunk := s.recv(4096):
            data += chunk
            if len(data) > 200_000:
                break
    return data.decode("utf-8", "replace").replace("\r\n", "\n")


def whois(host: str, socks: tuple[str, int] | None = None) -> str:
    """Whois del dominio registrato: IANA indica il server del TLD, che viene poi interrogato.
    socks: (host, porta) di un SOCKS5 (Tor) da cui far passare le richieste, senza uscire dal PC."""
    parts = host.rstrip(".").split(".")
    if len(parts) < 2:
        return tr("{host}: non è un nome di dominio\n", host=host)
    out = []
    try:
        iana = _whois_query("whois.iana.org", parts[-1], socks=socks)
        server = next((l.split(":", 1)[1].strip() for l in iana.splitlines() if l.lower().startswith("whois:")), "")
        if not server:
            return tr("{host}: nessun server whois per .{x}\n", host=host, x=parts[-1])
        # dal nome piu' corto (dominio.tld) al piu' lungo, finche' il registro risponde con un record
        for n in (2, 3):
            if len(parts) < n:
                break
            domain = ".".join(parts[-n:])
            text = _whois_query(server, domain, socks=socks)
            via = tr(" (attraverso Tor)") if socks else ""
            out.append(f"# whois {domain} @ {server}{via}\n{text.strip()}\n")
            low = text.lower()
            if not any(k in low for k in ("no match", "not found", "no entries", "no data found")):
                break
    except OSError as e:
        out.append(tr("{host}: whois non riuscito: {e}\n", host=host, e=e))
    return "\n".join(out)


def traceroute(target: str, max_hops: int = 20, timeout: float = 90.0) -> str:
    if sys.platform == "win32":
        cmd = ["tracert", "-d", "-h", str(max_hops), "-w", "1000", target]
        flags = {"creationflags": 0x08000000}          # CREATE_NO_WINDOW
    else:
        cmd, flags = ["traceroute", "-n", "-m", str(max_hops), "-w", "1", target], {}
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, **flags)
        enc = "oem" if sys.platform == "win32" else "utf-8"
        return "$ " + " ".join(cmd) + "\n" + r.stdout.decode(enc, "replace").replace("\r\n", "\n")
    except subprocess.TimeoutExpired as e:
        partial = (e.stdout or b"").decode("oem" if sys.platform == "win32" else "utf-8", "replace")
        return "$ " + " ".join(cmd) + "\n" + partial.replace("\r\n", "\n") + tr("\n[interrotto dopo {timeout:.0f} s]\n", timeout=timeout)
    except OSError as e:
        return tr("traceroute non disponibile: {e}\n", e=e)
